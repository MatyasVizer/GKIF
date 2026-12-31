"""Which service a statement is about, so that only statements about one thing are compared.

A company wiki has a page from one template for every service, and every repository has a
README and a runbook of the same layout. Two such passages look like copies of one text and
share every label, yet "Port 8080" on one and "Port 9090" on the other do not disagree. A
common layout or label is therefore never evidence that two passages state the same thing.

The subject of a value is read from what stands nearest to it: the row of its table, its
sentence or line, the headings above, the title and name of the page, and the folder,
manifest or repository that the system map gives to one service. ``relation`` compares two
subjects:

``same``       both sides are about one service, and it is the same one
``different``  both sides name services, and have none in common
``overlap``    a side names several services, one of which the other side names too
``one_sided``  only one side names a service
``unnamed``    neither side names a service; other evidence has to decide

Names are found generously (``conformance._Names``), so that "one service" is meant. A name
that may be an ordinary word ("search") does not outweigh the service that the page itself is
about.
"""

from __future__ import annotations

import re
import sqlite3
from collections import defaultdict
from dataclasses import dataclass

from kblayer import compare, conformance, store, sysmap, verdicts

SAME, OVERLAP, DIFFERENT = "same", "overlap", "different"
ONE_SIDED, UNNAMED = "one_sided", "unnamed"

NOTHING: frozenset[int] = frozenset()
#: Detectors whose edge says that the folder of the cited file is the service's own folder.
_FOLDER_DETECTORS = ("folder_name", "named_folder", "catalog", "package.json", "pyproject.toml",
                     "go.mod", "pom.xml")


@dataclass(frozen=True)
class Subject:
    """The services a statement may be about."""

    #: What the nearest text that names a service names.
    nearest: frozenset[int] = NOTHING
    #: The same with the services of the page, file and folder.
    all: frozenset[int] = NOTHING

    @property
    def is_clear(self) -> bool:
        """One service, and the page is not about another one ("a calls b with 5 s")."""
        return len(self.all) == 1


def _relation(left: Subject, right: Subject) -> str:
    """How two subjects relate by their services alone (see the module text)."""
    if not left.all and not right.all:
        return UNNAMED
    if not left.all or not right.all:
        return ONE_SIDED
    if not left.all & right.all:
        return DIFFERENT
    return SAME if left.is_clear and right.is_clear else OVERLAP


class Subjects:
    """Answers for one scan what a value, a passage or a file is about."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        sysmap.ensure_schema(conn)
        self._conn = conn
        self._known = conformance._Map(conn)
        self._files: dict[tuple[int, str], set[int]] = defaultdict(set)
        self._folders: dict[tuple[int, str], set[int]] = defaultdict(set)
        self._roots: dict[int, set[int]] = defaultdict(set)
        self._lines: dict[tuple[int, str, int], set[int]] = defaultdict(set)
        self._titles: dict[str, str] = {}
        self._pages: dict[tuple[int, str, str], frozenset[int]] = {}
        self._read_map()

    def relation(self, left: Subject, right: Subject) -> str:
        """How two subjects relate (see the module text).

        "basket" and "basket-api" may be one service that a manifest and a page name
        differently, or two. They overlap: that is no proof of a difference or of sameness.
        """
        related = _relation(left, right)
        if related == DIFFERENT and any(
                self._may_be_one(a, b) for a in left.all for b in right.all):
            return OVERLAP
        return related

    def _may_be_one(self, one: int, two: int) -> bool:
        a, b = (sysmap.canonical(self._known.nodes[node]["name"]) for node in (one, two))
        return f"-{a}-" in f"-{b}-" or f"-{b}-" in f"-{a}-"

    def _read_map(self) -> None:
        for edge in self._conn.execute("SELECT src, root_id, path, detector FROM map_edge"):
            service = self._known.group.get(edge["src"])
            if service is None:
                continue
            self._files[(edge["root_id"], edge["path"])].add(service)
            folder = edge["path"].rpartition("/")[0]
            if edge["detector"] == "root_name":
                self._roots[edge["root_id"]].add(service)
            elif folder and edge["detector"] in _FOLDER_DETECTORS:
                self._folders[(edge["root_id"], folder)].add(service)
        for facts in (self._known.values, self._known.settings, self._known.ports):
            for service, entries in facts.items():
                for fact in entries:
                    self._lines[(fact.root_id, fact.path, fact.line)].add(service)

    # ---- files

    def of_file(self, root_id: int, path: str) -> frozenset[int]:
        """The services of a file: those the map read from it, else of its name or folder."""
        if self._files.get((root_id, path)):
            return frozenset(self._files[(root_id, path)])
        parts = path.split("/")
        names = [parts[-1].split(".", 1)[0], *reversed(parts[:-1])]
        for depth, name in enumerate(names):
            named = self._known.names.exactly(name)
            if named is not None:
                return frozenset((named,))
            folder = "/".join(parts[:len(parts) - depth]) if depth else ""
            in_folder = self._folders.get((root_id, folder), ()) if folder else ()
            if len(in_folder) == 1:
                return frozenset(in_folder)
        in_root = self._roots.get(root_id, ())
        return frozenset(in_root) if len(in_root) == 1 else NOTHING

    def of_page(self, place: verdicts.Place) -> frozenset[int]:
        """The services of a page's file, title and headings above a passage."""
        key = (place.root_id, place.path, place.heading_path)
        if key not in self._pages:
            about = self._names(self._title(place.sha256)) | self.of_file(place.root_id, place.path)
            # On a page about a service, the heading "Search" is a topic, not the search service.
            self._pages[key] = about | self._names(place.heading_path, strong_only=bool(about))
        return self._pages[key]

    def _title(self, sha256: str) -> str:
        if sha256 not in self._titles:
            from kblayer import revisions  # imported late: revisions uses this module

            self._titles[sha256] = revisions.metadata_of(self._conn, sha256)["title"]
        return self._titles[sha256]

    def _names(self, text: str, strong_only: bool = False) -> frozenset[int]:
        return frozenset(name.service for name in self._known.names.find(conformance._plain(text))
                         if name.is_strong or not strong_only)

    # ---- passages and values

    def of_value(self, place: verdicts.Place, text: str, start: int, end: int) -> Subject:
        """The subject of the value at ``text[start:end]``."""
        if place.item_kind != "doc":
            line = place.start_line + text.count("\n", 0, start)
            own = frozenset(self._lines.get((place.root_id, place.path, line), ())) \
                or self.of_file(place.root_id, place.path)
            return Subject(own, own)
        page = self.of_page(place)
        near = self._row(text, start, end) if place.passage_kind == "table" else \
            self._names(compare._statement(text, start, end, place.passage_kind))
        near = near or (NOTHING if page else self._of_passage(text))
        return Subject(near or page, near | page)

    def of_passage(self, place: verdicts.Place, text: str) -> Subject:
        """The subject of a whole passage."""
        page = self.of_page(place)
        near = self._names(text)
        return Subject(near or page, page or near)

    def _of_passage(self, text: str) -> frozenset[int]:
        """The services a passage names or mentions, where neither line nor page names any."""
        rows = self._conn.execute("SELECT node_id FROM map_mention WHERE body_hash = ?",
                                  (store.body_hash(text),))
        mentioned = {self._known.group[row["node_id"]] for row in rows
                     if row["node_id"] in self._known.group}
        return self._names(text) | mentioned

    def _row(self, text: str, start: int, end: int) -> frozenset[int]:
        """The services of a table row: of its first cell, else its column's head, else any cell."""
        line_start = text.rfind("\n", 0, start) + 1
        line_end = text.find("\n", end)
        line = text[line_start: len(text) if line_end < 0 else line_end]
        cells = conformance._cells(line_start, line)
        if not cells:
            return NOTHING
        first = self._names(text[slice(*cells[0])])
        if first:
            return first
        column = next((i for i, (a, b) in enumerate(cells) if a <= start < b), 0)
        head_line = text.split("\n", 1)[0]
        heads = conformance._cells(0, head_line)
        if line_start and column < len(heads):
            head = self._names(text[slice(*heads[column])])
            if head:
                return head
        return self._names(line)


def one_path_in_other(left: str, right: str) -> bool:
    """Whether one file path is a part of the other: ``schema/`` and ``shop/schema/order.xsd``.

    Both then name one place, once from the repository and once from outside, or once the
    folder and once the file in it.
    """
    if "/" not in left or "/" not in right or re.search(r"\s|://", left + right):
        return False
    a, b = ([part for part in path.split("/") if part not in ("", ".")] for path in (left, right))
    longer, shorter = (a, b) if len(a) >= len(b) else (b, a)
    size = len(shorter)
    return bool(size) and any(longer[i:i + size] == shorter for i in range(len(longer) - size + 1))
