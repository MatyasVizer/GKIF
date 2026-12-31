"""Findings: what the recorded values say about linked and related passages.

``run`` compares typed values only. It reads links, atoms, map mentions and
declarations, and writes ``finding`` rows. A false alarm costs more than a missed
finding, so every doubtful case is still recorded, but with ``display = 0``.

How a value in a derived passage is judged against its source passage:

1. An equal value anywhere in the source passage: matched. If the source uses the same
   label for a different value, the match is doubtful and is recorded hidden.
2. Otherwise, a different value that is aligned with it: ``value_differs``. Three rules
   align values, tried in this order and recorded as ``aligned_by``:
   ``label`` (equal after light normalisation), ``label_overlap`` (half or more of all their
   words shared) and ``only_value_of_type`` (each passage has one value of this type; needs
   a declared source or similar text).
   The difference is hidden when the two state different scopes, when the label describes
   the document itself (a "last updated" date), or when that source value is already
   matched by another value here, or when several different values here have the label.
   Names (endpoints, identifiers, URLs) are aligned by the ``label`` rule only.
3. Otherwise: ``value_missing``, shown only for endpoints, identifiers, ports and versions,
   and only when the link is declared, or rests on similar text and every other value
   matches; over an inferred link it is one to check, since nothing contradicts the value.
   Without that rule, all 24 findings shown for this repository's own documents
   were false alarms: a related passage simply mentioned other things.

A value that another passage of the same source file, or another source of equal
standing, states under a similar label is never reported as different.

A rate is compared per minute, whatever time unit it is written in; a rate and a number without
a known time unit are not compared. A number that a bracket explains ("0 means none") describes
the notation and is not a value.

Passages are paired by the ``link`` table. Where a declared source has no linked passage,
the passage of that source with the most equal value labels is used.

A declared original is not judged against an inferred source. If it disagrees with a
machine-readable file, both are originals, and the difference is ``contested``.

What is shown (``show_inferred="strict"``, the default). Inferred links are often wrong, so
a finding that rests on one is recorded but hidden unless all of this holds:

* the source side is a specification or manifest that the system map recognised, or a
  document declared original. Other JSON and YAML files are data, not truth;
* at least two pairing methods agree on the link;
* for a difference: the value is a quantity, not a name, and the labels are equal;
* for a difference: the evidence says that both sides are about the same thing (below).

What a statement is about (``kblayer.subjects``). Pages from one template share their layout and
labels, so neither says that two passages state the same thing. A difference between statements
about two different services is never shown, whatever links the files. Over an inferred link a
service that only one side names needs similar text or an equal title besides. Two documents
contradict each other only when both statements are about the same one service, or when neither
names a service and both documents have the same subject by title or name.

A file path and a part of it ("schema/" and "shop/schema/order.xsd") are not a difference.

``value_missing`` needs a declared link. Program code is never a value source, declared or
not. ``show_inferred="all"`` applies none of these rules; it exists for measurement.
"""

from __future__ import annotations

import json
import re
import sqlite3
from collections import defaultdict
from dataclasses import dataclass, replace
from fractions import Fraction
from functools import lru_cache
from itertools import combinations, islice
from typing import Iterator

from kblayer import account, revisions, store, verdicts
from kblayer.model import Atom

#: Test hook: replaces the ``kblayer.atoms`` module when set.
_atoms = None

DETECTOR = "compare.values"
MARKER_DETECTOR = "compare.markers"
CONTESTED_DETECTOR = "compare.contested"
LINEAGE_DETECTOR = "compare.lineage"
DETECTORS = (DETECTOR, MARKER_DETECTOR, CONTESTED_DETECTOR, LINEAGE_DETECTOR)

#: Types whose absence from the source is worth showing.
SHOWN_WHEN_MISSING = ("endpoint", "identifier", "port", "version")

#: Types that name things. Two documents may name different things under one label without
#: disagreeing, so these never raise a conflict between unrelated passages.
NAMING_TYPES = ("endpoint", "identifier", "url")

#: Types a difference may be shown for when the link is only inferred.
QUANTITY_TYPES = (
    "duration", "size", "number", "percent", "port", "version", "date", "http_status",
)

SHOW_MODES = ("strict", "all")
#: ``run`` stores the display mode it used under this meta key.
MODE_KEY = "compare_show_inferred"

#: Score from which a pairing method supports a link. Copied from ``kblayer.pairing``, whose
#: links carry the score of each method in their evidence.
METHOD_SUPPORT = {"sketch": 60, "fts": 150, "shared_values": 600, "map": 900}

#: Words such as "not" and "must". They are atoms, but not values that can be aligned.
MARKER_TYPES = ("negation", "modal")

#: Labels that describe the document itself, not the system it is about.
DOCUMENT_LABEL_WORDS = frozenset(
    "updated modified created reviewed revised published generated author page revision".split()
)

#: A label that this many passages of one map node share is too general to compare on.
MAX_LABEL_GROUP = 40


def _atoms_module():
    if _atoms is not None:
        return _atoms
    from kblayer import atoms  # imported late: owned by another team

    return atoms


# --------------------------------------------------------------------------- labels

#: Words that qualify a label. Sharing only these says nothing ("max timeout", "max retries").
LABEL_QUALIFIERS = frozenset(("max", "min", "default"))


def _stem(word: str) -> str:
    """A word without its plural ending, so that 'requests' and 'request' agree."""
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        word = word[:-1]
    if len(word) > 3 and word.endswith("ie"):
        return word[:-2] + "y"      # retries -> retry
    return word[:-1] if len(word) > 3 and word.endswith("e") else word    # caches, boxes


#: Words that say where a value applies, not what it is. A label made only of these
#: ("production", "staging") cannot align two values: on the test estate it paired a
#: 2500 ms deadline with four unrelated production timeouts. Added by the lead at integration.
LABEL_SCOPE_WORDS = frozenset(_stem(word) for word in (
    "production", "prod", "preprod", "staging", "stage", "development", "dev", "test",
    "testing", "qa", "sandbox", "live", "environment", "env",
))


@lru_cache(maxsize=65536)
def label_words(label: str) -> frozenset[str]:
    """The words of a label in a form that ignores plurals, hyphens and 'time out'."""
    joined = re.sub(r"\btime[ -]?outs?\b", "timeout", label.lower()).replace("-", "")
    return frozenset(_stem(word) for word in joined.split())


def label_overlap(left: str, right: str) -> int:
    """Shared words as a percentage of all words of both labels; 0 when it means nothing.

    Counting against all words keeps "connect timeout" and "read timeout" apart.
    """
    return _words_overlap(label_words(left), label_words(right))


def _words_overlap(a: frozenset[str], b: frozenset[str]) -> int:
    """``label_overlap`` for two labels that are already split into words."""
    if not _can_align(a) or not _can_align(b):
        return 0
    if a == b:
        return 100
    qualifiers = a & LABEL_QUALIFIERS, b & LABEL_QUALIFIERS
    if all(qualifiers) and qualifiers[0] != qualifiers[1]:
        return 0
    if not (a & b) - LABEL_QUALIFIERS:
        return 0
    return 100 * len(a & b) // len(a | b)


def _can_align(words: frozenset[str]) -> bool:
    """True when a label says more than where a value applies. Only then can labels be equal."""
    return not words <= LABEL_SCOPE_WORDS


# --------------------------------------------------------------------------- values

@dataclass(frozen=True)
class Value:
    """An atom together with the label that says what it describes."""

    atom: Atom
    label: str

    def record(self) -> dict:
        """The form stored in a finding's detail."""
        return {"type": self.atom.type, "raw": self.atom.raw, "norm": self.atom.norm,
                "unit": self.atom.unit, "label": self.label,
                "start": self.atom.start, "end": self.atom.end}

    def identity(self) -> list[str]:
        return [self.atom.type, self.atom.norm, self.atom.unit, self.label]


class _Group:
    """The values of one type and unit in a passage or file.

    Whether two values are comparable, are the same or have similar labels depends only on
    their type, unit, norm and label words. So the first value of each norm and label stands
    for all its repetitions, and a long log or table costs little more than its distinct values.
    """

    def __init__(self) -> None:
        #: norm -> the first value with it.
        self.norms: dict[str, Value] = {}
        #: label words -> norm -> (position in the text order, the first value with both).
        self.labels: dict[frozenset[str], dict[str, tuple[int, Value]]] = {}
        self._by_word: dict[str, list[frozenset[str]]] = defaultdict(list)
        self._labelled: dict[frozenset[str], list[Value]] = {}

    def add(self, position: int, value: Value) -> None:
        words = label_words(value.label)
        self.norms.setdefault(value.atom.norm, value)
        if words not in self.labels:
            self.labels[words] = {}
            for word in words:
                self._by_word[word].append(words)
        self.labels[words].setdefault(value.atom.norm, (position, value))

    def labelled(self, words: frozenset[str]) -> list[Value]:
        """The first value of each norm under exactly this label, in text order."""
        if words not in self._labelled:
            self._labelled[words] = [value for _, value in self.labels.get(words, {}).values()]
        return self._labelled[words]

    def similar_labels(self, words: frozenset[str]) -> list[tuple[int, frozenset[str]]]:
        """The labels here that share at least half of all words with ``words``, with the share."""
        sharing = {other for word in words for other in self._by_word.get(word, ())}
        scored = ((_words_overlap(words, other), other) for other in sharing)
        return [(score, other) for score, other in scored if score >= 50]


class _Index:
    """The values of a passage or file, found by what they state instead of by reading them all.

    Relies on two rules of ``kblayer.atoms``: values of different type or unit are never
    comparable, and comparable values are the same exactly when their norms are equal.
    """

    def __init__(self, values: list[Value]) -> None:
        self._groups: dict[tuple[str, str], _Group] = defaultdict(_Group)
        for position, value in enumerate(values):
            self._groups[(value.atom.type, value.atom.unit)].add(position, value)

    def group(self, value: Value) -> _Group | None:
        """The values that have the type and unit of ``value``."""
        return self._groups.get((value.atom.type, value.atom.unit))

    def states(self, value: Value) -> bool:
        """True when the same value stands here under any label."""
        group = self.group(value)
        return group is not None and value.atom.norm in group.norms

    def states_labelled(self, value: Value) -> bool:
        """True when the same value stands here under an equal or similar label."""
        if not self.states(value):
            return False
        group, words = self.group(value), label_words(value.label)
        if _can_align(words) and value.atom.norm in group.labels.get(words, ()):
            return True
        return any(value.atom.norm in group.labels[other]
                   for _, other in group.similar_labels(words))


_TIMES_PER_MINUTE = {"second": Fraction(60), "minute": Fraction(1), "hour": Fraction(1, 60)}
_PERIODS = {"s": "second", "m": "minute", "h": "hour"}
_PERIOD_AFTER = re.compile(
    r"[`*]*\s*(?:(?:requests?|reqs?|calls?)\s*)?(?:/\s*|(?:per|an?|each|every)\s+)"
    r"(s|sec|second|m|min|minute|h|hr|hour)\b", re.IGNORECASE)
_PERIOD_IN_KEY = re.compile(
    r"(?:requests?|calls?|limit|rate)s?[ _-](?:per|an?)[ _-](second|minute|hour)(?![a-z])", re.IGNORECASE)
_KEY_BEFORE = re.compile(r"[^\w]*[\w. -]{1,60}[\"'`*]*\s*[:=][\s\"'`*]*")
_ROW_BEGINS = re.compile(r"\s*\|")
_EXPLAINED = re.compile(r"[`\"']?\s+(?:means?|disables|stands for|turns off)\b", re.IGNORECASE)


def _row_cells(line: str) -> list[str]:
    return re.split(r"(?<!\\)\|", line.strip().removeprefix("|"))


def _stated_period(text: str, atom: Atom) -> str:
    """The time unit of a rate: after the number, or in the key, row label or column head."""
    if atom.unit.startswith("request/"):
        return atom.unit.partition("/")[2]
    after = _PERIOD_AFTER.match(text, atom.end)
    if after:
        return _PERIODS[after[1][0].lower()]
    from kblayer.atoms import line_start_of

    line_start = line_start_of(text, atom.start)
    if not _ROW_BEGINS.match(text, line_start, atom.start):
        # Matched in place: the line before the value may be a million characters long.
        key = _PERIOD_IN_KEY.search(text, line_start, atom.start) \
            if _KEY_BEFORE.fullmatch(text, line_start, atom.start) else None
        return key[1].lower() if key else ""
    cells = _row_cells(text[line_start:atom.start])
    if re.search(r"\d", cells[-1]):
        return ""                       # a second number in the cell may be anything
    heads = [cells[0]] if len(cells) > 1 else []
    above = text[:line_start].split("\n\n")[-1].split("\n")
    if len(above) > 2:
        head = _row_cells(above[0])
        heads += head[len(cells) - 1:len(cells)]
    return next((match[1].lower() for match in map(_PERIOD_IN_KEY.search, heads) if match), "")


def in_common_unit(text: str, atom: Atom) -> Atom:
    """A rate as requests per minute; any other atom unchanged."""
    if atom.type != "number" or atom.unit not in ("", "request", "request/second", "request/minute",
                                                  "request/hour"):
        return atom
    period = _stated_period(text, atom)
    if not period:
        return atom
    norm = str(Fraction(atom.norm) * _TIMES_PER_MINUTE[period])
    return replace(atom, norm=norm, unit="request/minute")


class _Reader:
    """Cached access to the rows of the latest scan."""

    def __init__(self, conn: sqlite3.Connection, scan_id: int, show_inferred: str) -> None:
        self.conn = conn
        self.scan_id = scan_id
        self.strict = show_inferred == "strict"
        #: Files that the system map could read as a specification or manifest.
        self.recognised = {
            (row["root_id"], row["path"])
            for row in conn.execute("SELECT DISTINCT root_id, path FROM map_edge")
        }
        self.atoms = _atoms_module()
        self.declarations = verdicts.Declarations(conn)
        self.versions = revisions.Membership(conn)
        from kblayer import subjects  # imported late: subjects uses this module

        self.subjects = subjects.Subjects(conn)
        from kblayer import readings  # imported late, like subjects

        self.page_readings = readings.PageReadings(conn)
        self._documents: dict[tuple[int, str], revisions.DocumentSubject] | None = None
        self._places: dict[str, list[verdicts.Place]] = {}
        self._values: dict[str, list[Value]] = {}
        self._indexes: dict[str, _Index] = {}
        self._blob_indexes: dict[str, _Index] = {}
        #: Filled by ``run``: every usable lineage link of the scan.
        self.links: list[_Link] = []

    def places(self, body_hash: str) -> list[verdicts.Place]:
        if body_hash not in self._places:
            self._places[body_hash] = verdicts.places_of(self.conn, self.scan_id, body_hash)
        return self._places[body_hash]

    def text(self, body_hash: str) -> str:
        return store.get_body(self.conn, body_hash) or ""

    def values(self, body_hash: str) -> list[Value]:
        """Labelled values of a passage, without negation and modal markers."""
        if body_hash not in self._values:
            text = self.text(body_hash)
            self._values[body_hash] = [
                Value(in_common_unit(text, atom), self.atoms.label(text, atom) or "")
                for atom in self._atom_rows(body_hash)
                if atom.type not in MARKER_TYPES and not _EXPLAINED.match(text, atom.end)
            ]
        return self._values[body_hash]

    def subject(self, place: verdicts.Place, text: str, value: Value):
        """What a value is about (``kblayer.subjects.Subject``)."""
        return self.subjects.of_value(place, text, value.atom.start, value.atom.end)

    def told_apart(self, left: tuple, right: tuple, *, only_by_type: bool = False) -> str:
        """Why an assisted reader takes two (place, text, value) sides for different things, or ''.

        ``only_by_type`` says that nothing but the type of the two values pairs them.
        """
        sides = [(place.root_id, place.path, text, place.start_line, value.atom.start, value.atom.end)
                 for place, text, value in (left, right)]
        return self.page_readings.told_apart(*sides, only_by_type=only_by_type)

    def same_document_subject(self, one: verdicts.Place, two: verdicts.Place) -> bool:
        """True when two documents are about one thing by their titles or names."""
        if self._documents is None:
            self._documents = revisions.document_subjects(self.conn, self.scan_id)
        a, b = (self._documents.get((p.root_id, p.path)) for p in (one, two))
        return a is not None and b is not None and a.is_same(b)

    def markers(self, body_hash: str) -> list[str]:
        """The distinct negation and modal markers of a passage, e.g. ``modal:must``."""
        return sorted({
            f"{atom.type}:{atom.norm}"
            for atom in self._atom_rows(body_hash) if atom.type in MARKER_TYPES
        })

    def _atom_rows(self, body_hash: str) -> list[Atom]:
        """Stored atoms of the current extractor version, in text order."""
        rows = self.conn.execute(
            "SELECT type, raw, norm, unit, start, end FROM atom "
            "WHERE body_hash = ? AND extractor_version = ? ORDER BY start, end, type",
            (body_hash, self.atoms.EXTRACTOR_VERSION),
        )
        return [Atom(*row) for row in rows]

    def index(self, body_hash: str) -> _Index:
        """The labelled values of a passage, indexed."""
        if body_hash not in self._indexes:
            self._indexes[body_hash] = _Index(self.values(body_hash))
        return self._indexes[body_hash]

    def blob_index(self, sha256: str) -> _Index:
        """The labelled values of every passage of one captured file version, indexed."""
        if sha256 not in self._blob_indexes:
            hashes = {p["body_hash"] for p in verdicts.passages_of_blob(self.conn, sha256)}
            self._blob_indexes[sha256] = _Index([v for h in sorted(hashes) for v in self.values(h)])
        return self._blob_indexes[sha256]

    def comparable(self, a: Value, b: Value) -> bool:
        return bool(self.atoms.comparable(a.atom, b.atom))

    def is_truth(self, place: verdicts.Place) -> bool:
        """True for a file recognised as a specification or manifest."""
        return place.item_kind == "source" and (place.root_id, place.path) in self.recognised

    def is_original(self, place: verdicts.Place) -> bool:
        """True for a document that its owner declared to be an original."""
        origin = self.declarations.origin_of(place.root_id, place.path, place.sha256)
        return place.item_kind == "doc" and origin == "declared_original"


# --------------------------------------------------------------------------- stated scope

_ENVIRONMENT = re.compile(
    r"(?<![A-Za-z0-9])(?:(?P<preprod>pre-?prod(?:uction)?)|(?P<prod>prod(?:uction)?)"
    r"|(?P<staging>staging|stg)|(?P<dev>dev|development)|(?P<test>test|testing)"
    r"|(?P<qa>qa)|(?P<uat>uat)|(?P<sandbox>sandbox))(?![A-Za-z0-9])",
    re.IGNORECASE,
)
_REGION = re.compile(r"\b[a-z]{2}-(?:north|south|east|west|central)[a-z]*-\d\b", re.IGNORECASE)
_VERSION = re.compile(
    r"(?<![A-Za-z0-9.])v(\d+(?:\.\d+)*)\b|\b(?:version|release)\s+(\d+(?:\.\d+)*)", re.IGNORECASE
)
_MONTHS = "jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec"
_DATE = re.compile(
    rf"\b(\d{{4}}-\d{{2}}(?:-\d{{2}})?)\b|\b((?:{_MONTHS})[a-z]*\.?\s+\d{{4}})\b", re.IGNORECASE
)
_SENTENCE_END = re.compile(r"[.!?]\s+|\n\s*\n|\n(?=\s*(?:[-*+|]|\d+[.)])\s*)")


def environments(text: str) -> set[str]:
    """Deployment environments and regions that a text names."""
    found = {match.lastgroup for match in _ENVIRONMENT.finditer(text)}
    return found | {match.group(0).lower() for match in _REGION.finditer(text)}


def _versions(text: str) -> set[str]:
    return {match.group(1) or match.group(2) for match in _VERSION.finditer(text)}


def _dates(text: str) -> set[str]:
    return {" ".join(match.group(0).lower().split()) for match in _DATE.finditer(text)}


def _statement(text: str, start: int, end: int, passage_kind: str) -> str:
    """The sentence (in prose) or the line (elsewhere) around a value, with the value blanked.

    Blanking keeps a compared version or date from counting as its own scope.
    """
    masked = text[:start] + " " * (end - start) + text[end:]
    if passage_kind != "para":
        first = masked.rfind("\n", 0, start) + 1
        last = masked.find("\n", end)
        return masked[first: len(masked) if last < 0 else last]
    first, last = 0, len(masked)
    for match in _SENTENCE_END.finditer(masked):
        if match.end() <= start:
            first = match.end()
        elif match.start() >= end:
            last = match.start()
            break
    return masked[first:last]


def scope_of(text: str, atom: Atom, place: verdicts.Place) -> dict[str, list[str]]:
    """Environments, versions and dates stated for a value.

    The nearest statement wins: the sentence or line, then (environments only) the rest of
    the passage, then the headings, then the file path.
    """
    near = _statement(text, atom.start, atom.end, place.passage_kind)
    masked = text[: atom.start] + " " + text[atom.end:]
    around = [place.heading_path, place.path]
    tiers = {
        "environment": (environments, [near, masked, *around]),
        "version": (_versions, [near, *around]),
        "date": (_dates, [near, *around]),
    }
    scope = {}
    for name, (reader, texts) in tiers.items():
        found = next((hits for hits in map(reader, texts) if hits), set())
        if found:
            scope[name] = sorted(found)
    return scope


def scopes_differ(left: dict[str, list[str]], right: dict[str, list[str]]) -> bool:
    """True when both sides state the same kind of scope and have nothing in common there."""
    return any(
        name in right and not set(values) & set(right[name]) for name, values in left.items()
    )


# --------------------------------------------------------------------------- findings

def _finding(kind: str, left: str, right: str, identity: list, detail: dict,
             detector: str, display: bool) -> dict:
    return {
        "finding_id": store.digest([kind, left, right, identity]),
        "type": kind, "left_hash": left, "right_hash": right,
        "detail_json": store.canonical_json(detail),
        "detector": detector, "display": int(display),
    }


def _at(place: verdicts.Place, text: str = "", value: Value | None = None) -> dict:
    """Where a side of a finding is: the line of its value, or the passage's first line."""
    line = place.start_line + (text.count("\n", 0, value.atom.start) if value else 0)
    return {"root_id": place.root_id, "root": place.root, "path": place.path, "line": line}


def _primary(places: list[verdicts.Place], prefer: str) -> verdicts.Place:
    """The occurrence to cite when the same text occurs in several files."""
    return min(places, key=lambda p: (p.item_kind != prefer, p.root, p.path, p.start_line))


@dataclass
class _Link:
    """All lineage evidence that passage ``child`` is derived from passage ``parent``."""

    child: str
    parent: str
    declared: bool
    relations: set[str]
    #: The files are linked by a declaration, although this passage link may be inferred.
    files_declared: bool = False
    #: The child is a declared original and the parent is machine-readable.
    both_originals: bool = False
    #: At least two pairing methods found this link independently.
    methods_agree: bool = False


def _lineage_links(reader: _Reader) -> list[_Link]:
    """Directed passage links whose two texts are both in the latest scan, one per pair."""
    pairs: dict[tuple[str, str], _Link] = {}
    rows = reader.conn.execute(
        "SELECT a_id, b_id, direction, basis, relation, evidence_json FROM link "
        "WHERE level = 'passage' AND direction <> 'unknown' AND a_id <> b_id ORDER BY link_id"
    )
    for row in rows:
        child, parent = row["a_id"], row["b_id"]
        if row["direction"] == "b_from_a":
            child, parent = parent, child
        link = pairs.setdefault((child, parent), _Link(child, parent, False, set()))
        link.declared = link.declared or row["basis"] == "declared"
        link.relations.add(row["relation"])
        link.methods_agree = link.methods_agree or _methods_agree(row["evidence_json"])
    declared_files = _declared_file_pairs(reader.conn)
    _add_declared_counterparts(reader, pairs, declared_files)
    return [link for link in pairs.values() if _complete(reader, link, declared_files)]


def _methods_agree(evidence_json: str) -> bool:
    """True when a link's evidence shows two methods that support it.

    Shared values and shared names alone do not count as two: both rest on the same words.
    """
    scores = json.loads(evidence_json).get("methods") or {}
    support = {name for name, score in scores.items() if score >= METHOD_SUPPORT.get(name, score + 1)}
    return len(support) >= 2 and support != {"shared_values", "map"}


def _add_declared_counterparts(reader: _Reader, pairs: dict[tuple[str, str], _Link],
                               declared_files: set[tuple[str, str]]) -> None:
    """Pair passages of a declared source that text similarity did not pair.

    A paraphrase, or a very small estate, can leave a declared source without any passage
    link. A derived passage is then compared with the passage of that source that shares the
    most value labels. Only equal labels of values, not of names, count; a tie is left alone.
    """
    for child_blob, parent_blob in sorted(declared_files):
        parents = _passages_with_values(reader, parent_blob)
        parent_hashes = set(parents)
        for child in _passages_with_values(reader, child_blob):
            if child in parent_hashes or any((child, parent) in pairs for parent in parents):
                continue
            shared = {parent: _shared_labels(reader, child, parent) for parent in parents}
            best = max(shared.values(), default=0)
            closest = [parent for parent, count in shared.items() if count == best]
            if best and len(closest) == 1:
                pairs[(child, closest[0])] = _Link(child, closest[0], False, {"declared_source"})


def _passages_with_values(reader: _Reader, sha256: str) -> list[str]:
    """Distinct content passages of a file that state at least one value."""
    hashes = [p["body_hash"] for p in verdicts.passages_of_blob(reader.conn, sha256)
              if p["kind"] not in ("blank", "heading", "frontmatter")]
    return [h for h in dict.fromkeys(hashes) if reader.values(h)]


def _shared_labels(reader: _Reader, child: str, parent: str) -> int:
    """How many values (not names) of ``child`` have an equally labelled one in ``parent``."""
    index = reader.index(parent)
    count = 0
    for value in reader.values(child):
        words, group = label_words(value.label), index.group(value)
        if value.atom.type in NAMING_TYPES or group is None or not _can_align(words):
            continue
        count += any(reader.comparable(value, other)
                     for other in group.labelled(words))
    return count


def _declared_file_pairs(conn: sqlite3.Connection) -> set[tuple[str, str]]:
    """(derived, source) blobs of files that a declaration links."""
    rows = conn.execute(
        "SELECT a_id, b_id, direction FROM link "
        "WHERE level = 'doc' AND basis = 'declared' AND direction <> 'unknown'"
    )
    return {
        (row["a_id"], row["b_id"]) if row["direction"] == "a_from_b" else (row["b_id"], row["a_id"])
        for row in rows
    }


def _complete(reader: _Reader, link: _Link, declared_files: set[tuple[str, str]]) -> bool:
    """Fill in what the files say about a link; False when it must not be compared."""
    children, parents = reader.places(link.child), reader.places(link.parent)
    if not children or not parents:
        return False
    link.files_declared = any(
        (child.sha256, parent.sha256) in declared_files for child in children for parent in parents
    )
    if link.declared:
        return True
    # An owner's declaration that the text is an original outranks an inferred direction.
    all_original = all(
        reader.declarations.origin_of(p.root_id, p.path, p.sha256) == "declared_original"
        for p in children
    )
    link.both_originals = all_original and any(p.item_kind == "source" for p in parents)
    return link.both_originals or not all_original


class _LinkComparison:
    """Compares the values of one derived passage with one of its sources."""

    def __init__(self, reader: _Reader, link: _Link, peers: list[_Link]) -> None:
        self.reader = reader
        self.link = link
        self.left = reader.values(link.child)
        self.right = reader.values(link.parent)
        self.left_text = reader.text(link.child)
        self.right_text = reader.text(link.parent)
        self.left_place = _primary(reader.places(link.child), "doc")
        self.right_place = min(
            reader.places(link.parent),
            key=lambda p: (not reader.is_truth(p), not reader.is_original(p),
                           p.item_kind != "source", p.root, p.path, p.start_line),
        )
        self.weakness = self._link_weakness()
        self.left_index = reader.index(link.child)
        self.right_index = reader.index(link.parent)
        self.source_files = [
            reader.blob_index(sha) for sha in sorted({p.sha256 for p in reader.places(link.parent)})
        ]
        self.peers = [
            reader.index(peer.parent) for peer in peers
            if peer.parent != link.parent and (peer.declared or not link.declared)
        ]
        #: Per type, unit and label words: source values that may be aligned (see the methods).
        self._unclaimed: dict[tuple, list[tuple[int, Value]]] = {}
        self._free: dict[tuple, list[Value]] = {}
        self._unmatched: dict[tuple, list[Value]] = {}
        self._similar: dict[tuple, list[tuple[int, frozenset[str]]]] = {}
        self.counts = {"values": len(self.left),
                       "compared": sum(map(self._has_comparable, self.left)),
                       "matched": sum(map(self.right_index.states, self.left))}

    def _has_comparable(self, value: Value) -> bool:
        group = self.right_index.group(value)
        return group is not None and any(
            self.reader.comparable(value, other) for other in group.norms.values())

    def _link_weakness(self) -> str:
        """Why nothing that rests on this link is shown; empty when it is good enough."""
        reader, link = self.reader, self.link
        if not reader.strict:
            return ""
        if all(place.item_kind == "code" for place in reader.places(link.parent)):
            return "program code is not a value source"
        if link.declared or link.files_declared:
            return ""
        place = self.right_place
        if not reader.is_truth(place) and (link.both_originals or not reader.is_original(place)):
            return "the other file is not a recognised specification or a declared original"
        return "" if link.methods_agree else "fewer than two pairing methods support the link"

    def _other_subject(self, value: Value, other: Value) -> str:
        """Why the two values may be about different things; empty when nothing says so."""
        from kblayer import subjects  # imported late: subjects uses compare

        if value.atom.type == other.atom.type == "identifier" \
                and subjects.one_path_in_other(value.atom.raw, other.atom.raw):
            return "one path is a part of the other"
        related = self.reader.subjects.relation(
            self.reader.subject(self.left_place, self.left_text, value),
            self.reader.subject(self.right_place, self.right_text, other))
        if related == subjects.DIFFERENT:
            return "the statements are about different services"
        if self.link.declared or self.link.files_declared or "near_copy" in self.link.relations:
            return ""
        if related in (subjects.SAME, subjects.OVERLAP) \
                or self.reader.same_document_subject(self.left_place, self.right_place):
            return ""
        return "nothing says that both statements are about the same thing"

    def _held_back(self, kind: str, value: Value | None, other: Value | None, rule: str) -> str:
        """Why a finding that would otherwise be shown is hidden; empty when it is shown."""
        link = self.link
        if self.reader.strict and not self.weakness and value is not None and other is not None:
            other_subject = self._other_subject(value, other)
            if other_subject:
                return other_subject
        if self.weakness or not self.reader.strict or link.declared or link.files_declared:
            return self.weakness
        if kind == "value_missing":
            return "a missing value is shown only for a declared source"
        if value is not None and value.atom.type not in QUANTITY_TYPES:
            return "names are not compared over an inferred link"
        if value is not None and rule != "label":
            return "the labels are not equal and the link is only inferred"
        if value is not None and self.left_place.item_kind == "doc" \
                and self.left_place.passage_kind == "code" and _is_flag(self.left_text, value.atom):
            return "a flag of an example command says what to type, not what is deployed"
        return ""

    def _only_references(self) -> bool:
        """True for two tables whose only values are references such as "ADR 14" or "PAY-12".

        Citing the same or another record says nothing about agreement.
        """
        from kblayer import atoms  # imported late: tests may replace the module used elsewhere

        in_tables = self.left_place.passage_kind == self.right_place.passage_kind == "table"
        return in_tables and bool(self.left) and bool(self.right) and all(
            atoms.is_reference(value.atom, value.label) for value in self.left + self.right
        )

    def findings(self) -> list[dict]:
        if self._only_references():
            return []
        found: list[dict] = []
        doubtful = False
        unsure: set[int] = set()        # equal to a value of another label, while its own label differs
        for value in self.left:
            aligned, rule = self._align(value)
            if self.right_index.states(value):
                if rule == "label" and not self.right_index.states_labelled(value):
                    doubtful = True
                    unsure.add(value.atom.start)
                    found.append(self._differs(value, next(self._differing(value, aligned)), rule,
                                               "equal value has another label"))
            elif aligned:
                found += self._judge_difference(value, aligned, rule)
            else:
                found.append(self._missing(value))
        self.reader.matched += self._matched_values(unsure)
        complete = 0 < self.counts["compared"] == self.counts["matched"]
        if complete and not doubtful:
            found.append(self._make("values_match", [], {}, True))
        found += self._marker_finding()
        if self.link.both_originals:
            # Neither side derives from the other, so only a disagreement is worth recording.
            return [finding for finding in found if finding["type"] == "contested"]
        return found

    def _matched_values(self, unsure: set[int]) -> list[tuple]:
        """(passage, start, end, root, path, line) of the values that equal one of the source.

        Over a weak link nothing counts, and over a link that is only inferred the labels must be
        equal too: ``account`` calls these values agreeing.
        """
        if self.weakness:
            return []
        link = self.link
        sure = link.declared or link.files_declared or "near_copy" in link.relations
        return [(link.child, value.atom.start, value.atom.end, self.right_place.root_id, self.right_place.path,
                 self.right_place.start_line)
                for value in self.left
                if value.atom.start not in unsure and self.right_index.states(value)
                and (sure or self.right_index.states_labelled(value))]

    def _differing(self, value: Value, others: list[Value]) -> Iterator[Value]:
        """Those of ``others`` that can be compared with a value and state something else."""
        return (o for o in others if o.atom.norm != value.atom.norm
                and self.reader.comparable(value, o))

    def _align(self, value: Value) -> tuple[list[Value], str]:
        """The source values this value should be compared with, and the rule used.

        The list is in text order and holds one value per norm and label. For the rule ``label``
        it is every source value with that label: ``_differing`` leaves out the ones that do not
        count. It has at least one that does, or the list is empty.
        """
        group = self.right_index.group(value)
        if group is None:
            return [], ""
        words = label_words(value.label)
        if _can_align(words):
            equal = group.labelled(words)
            if next(self._differing(value, equal), None) is not None:
                return equal, "label"
        if value.atom.type in NAMING_TYPES:
            return [], ""   # related passages name different things; only equal labels count
        closest, unclear = self._closest_labels(value, group, words)
        if closest:
            return ([], "") if unclear else (closest, "label_overlap")
        if self._is_only_one(value):
            others = self._first_differing(value, group, list(group.labels))
            if others and self._may_align_by_type(value, others[0]):
                return others, "only_value_of_type"
        return [], ""

    def _closest_labels(self, value: Value, group: _Group,
                        words: frozenset[str]) -> tuple[list[Value], bool]:
        """Differing source values under the most similar label, and whether they disagree."""
        key = (value.atom.type, value.atom.unit, words)
        if key not in self._similar:
            self._similar[key] = sorted(group.similar_labels(words), key=lambda s: -s[0])
        by_score: dict[int, list[frozenset[str]]] = defaultdict(list)
        for score, label in self._similar[key]:
            by_score[score].append(label)
        for labels in by_score.values():        # the most similar first
            closest = self._first_differing(value, group, labels)
            if closest:
                return closest, len({other.atom.norm for other in closest}) > 1
        return [], False

    def _first_differing(self, value: Value, group: _Group,
                         labels: list[frozenset[str]]) -> list[Value]:
        """Up to two unclaimed source values per label that differ from a value, in text order.

        Two of one label have different norms, which is all that has to be known of the rest.
        """
        found = []
        for label in labels:
            differing = ((position, other) for position, other in self._unclaimed_of(group, label)
                         if other.atom.norm != value.atom.norm
                         and self.reader.comparable(value, other))
            found += islice(differing, 2)
        return [other for _, other in sorted(found, key=lambda pair: pair[0])]

    def _unclaimed_of(self, group: _Group, label: frozenset[str]) -> list[tuple[int, Value]]:
        """Source values of one label, without those that belong to another value here.

        A source value whose label a value here repeats exactly belongs to that one.
        """
        entries = group.labels[label]
        first = next(iter(entries.values()))[1]
        key = (first.atom.type, first.atom.unit, label)
        if key not in self._unclaimed:
            here = self.left_index.group(first)
            mine = here.labelled(label) if here is not None and _can_align(label) else []
            self._unclaimed[key] = [
                (position, other) for position, other in entries.values()
                if not any(self.reader.comparable(own, other) for own in mine)
            ]
        return self._unclaimed[key]

    def _may_align_by_type(self, value: Value, other: Value) -> bool:
        """Aligning without a common label needs good evidence that the passages correspond.

        Similar text is enough. A declared source is enough unless the two labels name
        different things ("subscription: 90 days" and "rerun: 30 days").
        """
        if "near_copy" in self.link.relations:
            return True
        if not (self.link.declared or self.link.files_declared):
            return False
        mine, theirs = label_words(value.label), label_words(other.label)
        return not mine or not theirs or bool((mine & theirs) - LABEL_QUALIFIERS)

    def _is_only_one(self, value: Value) -> bool:
        """True when each passage states exactly one value of this type and unit family."""
        groups = self.left_index.group(value), self.right_index.group(value)
        return all(group is not None and len(group.norms) == 1 for group in groups)

    def _judge_difference(self, value: Value, aligned: list[Value], rule: str) -> list[dict]:
        """A value without an equal in the source passage, but with an aligned counterpart."""
        # The weaker the alignment, the less it takes to stay silent: without equal labels,
        # the same value under any label counts as "stated elsewhere".
        def stated_in(places: list[_Index]) -> bool:
            if rule == "label":
                return any(place.states_labelled(value) for place in places)
            return any(place.states(value) for place in places)

        if stated_in(self.source_files):
            return [self._missing(value, "stated elsewhere in the source file")]
        if stated_in(self.peers):
            return [self._missing(value, "stated by another linked source")]
        other = next(self._differing(value, self._free_of(value, aligned, rule)), None)
        if other is None:
            return [self._missing(value, "the aligned source value is already matched")]
        if self._has_rivals(value, other):
            return [self._differs(value, other, rule, "several values here have this label")]
        if (set(value.label.split()) | set(other.label.split())) & DOCUMENT_LABEL_WORDS:
            return [self._differs(value, other, rule, "describes the document itself")]
        left_scope = scope_of(self.left_text, value.atom, self.left_place)
        right_scope = scope_of(self.right_text, other.atom, self.right_place)
        scope = {"left": left_scope, "right": right_scope}
        if scopes_differ(left_scope, right_scope):
            return [self._differs(value, other, rule, "different stated scope", scope)]
        apart = _loose_notation(value, other) or _other_answer(self.left_text, value, self.right_text, other)
        if apart:
            return [self._differs(value, other, rule, apart, scope)]
        apart = self.reader.told_apart((self.left_place, self.left_text, value), (self.right_place, self.right_text, other),
                                       only_by_type=rule == "only_value_of_type")
        if apart:
            return [self._differs(value, other, rule, apart, scope)]
        found = [self._differs(value, other, rule, "", scope)]
        earlier = self._earlier_version(value)
        if earlier:
            extra = {"earlier": earlier, "aligned_by": rule}
            found.append(self._pair("stale", value, other, extra, True))
        return found

    def _free_of(self, value: Value, aligned: list[Value], rule: str) -> list[Value]:
        """The aligned source values that no value here repeats under a similar label."""
        if rule != "label":
            return [other for other in aligned if not self.left_index.states_labelled(other)]
        # With this rule ``aligned`` depends on the label alone, so it is filtered once.
        key = (value.atom.type, value.atom.unit, label_words(value.label))
        if key not in self._free:
            self._free[key] = [o for o in aligned if not self.left_index.states_labelled(o)]
        return self._free[key]

    def _has_rivals(self, value: Value, other: Value) -> bool:
        """True when several different unmatched values here have the label of ``value``."""
        words = label_words(value.label)
        if not _can_align(words):
            return False
        key = (value.atom.type, value.atom.unit, words)
        if key not in self._unmatched:
            self._unmatched[key] = [
                mine for mine in self.left_index.group(value).labelled(words)
                if not self.right_index.states(mine)
            ]
        rivals = (mine for mine in self._unmatched[key] if self.reader.comparable(mine, other))
        return len(list(islice(rivals, 2))) > 1

    def _earlier_version(self, value: Value) -> dict | None:
        """The newest earlier capture of the source file that stated this value.

        The value must have stood there under a similar label. The caller has already
        established that no passage of the current source file states it so.
        """
        rows = self.reader.conn.execute(
            """
            SELECT scan_id, sha256 FROM item
            WHERE root_id = ? AND path = ? AND scan_id < ? AND state = 'captured' AND sha256 <> ?
            ORDER BY scan_id DESC
            """,
            (self.right_place.root_id, self.right_place.path, self.reader.scan_id,
             self.right_place.sha256),
        )
        for row in rows:
            if self.reader.blob_index(row["sha256"]).states_labelled(value):
                return {"scan_id": row["scan_id"], "sha256": row["sha256"]}
        return None

    def _make(self, kind: str, identity: list, extra: dict, display: bool,
              detector: str = DETECTOR, value: Value | None = None,
              other: Value | None = None) -> dict:
        detail = {
            "basis": "declared" if self.link.declared else "inferred",
            "counts": self.counts,
            "left_at": _at(self.left_place, self.left_text, value),
            "right_at": _at(self.right_place, self.right_text, other),
            **extra,
        }
        if self.weakness:
            detail["weak_link"] = True
        held_back = self._held_back(kind, value, other, extra.get("aligned_by", "")) if display else ""
        if held_back:
            detail["hidden_because"] = held_back
            display = False
        return _finding(kind, self.link.child, self.link.parent, identity, detail,
                        detector, display)

    def _pair(self, kind: str, value: Value, other: Value, extra: dict, display: bool) -> dict:
        extra = {"left": value.record(), "right": other.record(), **extra}
        return self._make(kind, [value.identity(), other.identity()], extra, display,
                          value=value, other=other)

    def _differs(self, value: Value, other: Value, rule: str, hidden_because: str,
                 scope: dict | None = None) -> dict:
        extra: dict = {"aligned_by": rule}
        if scope:
            extra["scope"] = scope
        if hidden_because:
            extra["hidden_because"] = hidden_because
        kind = "value_differs"
        if self.link.both_originals:
            kind = "contested"
            extra["both_originals"] = True
        return self._pair(kind, value, other, extra, not hidden_because)

    def _missing(self, value: Value, hidden_because: str = "") -> dict:
        """A value without a counterpart in the source passage."""
        if not hidden_because:
            if any(place.states(value) for place in self.source_files):
                hidden_because = "stated elsewhere in the source file"
            elif any(place.states(value) for place in self.peers):
                hidden_because = "stated by another linked source"
            elif value.atom.type not in SHOWN_WHEN_MISSING:
                hidden_because = "this type is not shown when missing"
            elif not self._is_close_counterpart():
                hidden_because = "the source passage is not a close enough counterpart"
        extra: dict = {"left": value.record()}
        if hidden_because:
            extra["hidden_because"] = hidden_because
        elif not self.link.declared:        # nothing contradicts it, and the page does not name this source
            extra["to_check"] = "the closest source passage does not hold it, and the page does not name its source"
        return self._make("value_missing", [value.identity()], extra,
                          0 if hidden_because else 2 if "to_check" in extra else 1, value=value)

    def _is_close_counterpart(self) -> bool:
        """Whether a missing value says something about the source passage.

        A passage that merely resembles its source is expected to add other things. An
        inferred link therefore needs similar text in which every value but one matches.
        """
        if self.link.declared:
            return True
        one_left_over = self.counts["matched"] == self.counts["values"] - 1 > 0
        return one_left_over and "near_copy" in self.link.relations

    def _marker_finding(self) -> list[dict]:
        """Negation or modal words on one side only. Always hidden: wording varies freely.

        The schema has no type for this, so it is a hidden ``value_differs`` row with its
        own detector name.
        """
        here = self.reader.markers(self.link.child)
        there = self.reader.markers(self.link.parent)
        if here == there:
            return []
        extra = {"markers": {"left": here, "right": there},
                 "hidden_because": "wording difference, not a value"}
        return [self._make("value_differs", ["markers", here, there], extra, False,
                           MARKER_DETECTOR)]


def _compare_links(reader: _Reader) -> list[dict]:
    by_child: dict[str, list[_Link]] = defaultdict(list)
    for link in reader.links:
        by_child[link.child].append(link)
    found = []
    for link in reader.links:
        found += _LinkComparison(reader, link, by_child[link.child]).findings()
    return found


# --------------------------------------------------------------------------- contested

def _contested(reader: _Reader) -> tuple[list[dict], int]:
    """Undirected disagreements between documents about one map node.

    Returns the findings and the number of label groups that were too general to compare.
    """
    directed = {
        frozenset((row["a_id"], row["b_id"]))
        for row in reader.conn.execute(
            "SELECT a_id, b_id FROM link WHERE level = 'passage' AND direction <> 'unknown'"
        )
    }
    by_node: dict[int, list[str]] = defaultdict(list)
    for row in reader.conn.execute(
        "SELECT DISTINCT node_id, body_hash FROM map_mention ORDER BY node_id, body_hash"
    ):
        by_node[row["node_id"]].append(row["body_hash"])

    found: dict[str, dict] = {}
    skipped = 0
    for node_id, hashes in by_node.items():
        for group in _label_groups(reader, hashes):
            if len(group) > MAX_LABEL_GROUP:
                skipped += 1
                continue
            for left, right in combinations(sorted(group), 2):
                if frozenset((left, right)) in directed:
                    continue
                finding = _contest(reader, node_id, left, group[left], right, group[right])
                if finding:
                    found.setdefault(finding["finding_id"], finding)
    return list(found.values()), skipped


def _label_groups(reader: _Reader, hashes: list[str]) -> list[dict[str, list[Value]]]:
    """Per (type, label): the document passages that state a value, and their values."""
    groups: dict[tuple[str, frozenset[str]], dict[str, list[Value]]] = defaultdict(dict)
    for body_hash in hashes:
        in_documents = [
            p for p in reader.places(body_hash)
            if p.item_kind == "doc" and p.passage_kind != "frontmatter"
        ]
        if not in_documents:
            continue
        for value in reader.values(body_hash):
            about_document = set(value.label.split()) & DOCUMENT_LABEL_WORDS
            if not value.label or value.atom.type in NAMING_TYPES or about_document:
                continue
            groups[(value.atom.type, label_words(value.label))].setdefault(body_hash, []).append(value)
    return list(groups.values())


def _contest(reader: _Reader, node_id: int, left: str, left_values: list[Value],
             right: str, right_values: list[Value]) -> dict | None:
    """A finding when two passages share no value for the same label."""
    index = _Index(right_values)
    if any(map(index.states, left_values)):
        return None
    pairs = ((a, b) for a in left_values for b in right_values if reader.comparable(a, b))
    a, b = next(pairs, (None, None))
    if a is None:
        return None
    left_text, right_text = reader.text(left), reader.text(right)
    left_place = _primary(reader.places(left), "doc")
    right_place = _primary(reader.places(right), "doc")
    scope = {"left": scope_of(left_text, a.atom, left_place),
             "right": scope_of(right_text, b.atom, right_place)}

    left_files = {(p.root_id, p.path) for p in reader.places(left)}
    right_files = {(p.root_id, p.path) for p in reader.places(right)}
    hidden_because = ""
    if scopes_differ(scope["left"], scope["right"]):
        hidden_because = "different stated scope"
    elif left_files & right_files:
        hidden_because = "both passages are in one file"
    elif reader.versions.families(left_files) & reader.versions.families(right_files):
        hidden_because = "the passages are in versions of one document"
    elif reader.versions.all_superseded(left_files) or reader.versions.all_superseded(right_files):
        hidden_because = "a later version of one passage's document is known"
    elif len({v.atom.norm for v in left_values}) > 1 or len({v.atom.norm for v in right_values}) > 1:
        hidden_because = "one passage states several values for this label"
    else:
        sides = (left_place, left_text, a), (right_place, right_text, b)
        hidden_because = _loose_notation(a, b) or _other_answer(left_text, a, right_text, b) or _contest_subject(reader, *sides) or reader.told_apart(*sides)

    detail = {
        "node_id": node_id, "scope": scope,
        "left": a.record(), "right": b.record(),
        "left_at": _at(left_place, left_text, a), "right_at": _at(right_place, right_text, b),
    }
    if hidden_because:
        detail["hidden_because"] = hidden_because
    return _finding("contested", left, right, [a.identity(), b.identity()], detail,
                    CONTESTED_DETECTOR, not hidden_because)


def _is_flag(text: str, atom: Atom) -> bool:
    """Whether a value is given to a command by a flag: ``--rate=10``, ``--rate 10``."""
    line = text[text.rfind("\n", 0, atom.start) + 1:atom.start]
    return re.search(r"(?:^|\s)--?[A-Za-z][\w-]*[= ][\"']?$", line) is not None


def _loose_notation(one: Value, other: Value) -> str:
    """Why two sizes are no difference when only MB stands where the other side has MiB, else ''."""
    from kblayer import atoms  # imported late: tests may replace the module used elsewhere

    return atoms.LOOSE_NOTATION if atoms.same_size_loosely(one.atom, other.atom) else ""


_PATH = re.compile(r"(?<![\w/.])/[A-Za-z{:][\w{}:<>./*-]*")


def _path_beside(text: str, atom: Atom) -> str:
    """The endpoint that a line names before a value, else the first one after it; '' for none."""
    from kblayer.atoms import line_start_of

    start = line_start_of(text, atom.start)
    stop = text.find("\n", atom.end)
    before = _PATH.findall(text, start, atom.start)
    after = _PATH.findall(text, atom.end, len(text) if stop < 0 else stop)
    found = before[-1] if before else after[0] if after else ""
    return re.sub(r"\{[^}]*\}|:\w+|<\w+>", "{}", found).rstrip("./")


def _other_answer(left_text: str, left: Value, right_text: str, right: Value) -> str:
    """Why two status codes are no difference, else ''. A code is the answer of one endpoint in one case."""
    if "http_status" not in (left.atom.type, right.atom.type):
        return ""
    one, other = _path_beside(left_text, left.atom), _path_beside(right_text, right.atom)
    return "" if one and one == other else "two status codes of no common endpoint"


def _contest_subject(reader: _Reader, left: tuple, right: tuple) -> str:
    """Why two (place, text, value) sides may be about different things; empty when they are not."""
    from kblayer import subjects  # imported late: subjects uses this module

    related = reader.subjects.relation(reader.subject(*left), reader.subject(*right))
    if related == subjects.SAME:
        return ""
    if related == subjects.DIFFERENT:
        return "the statements are about different services"
    if related == subjects.UNNAMED and reader.same_document_subject(left[0], right[0]):
        return ""
    return "nothing says that both statements are about the same thing"


# --------------------------------------------------------------------------- unverifiable

def _has_captured_source(reader: _Reader, sha256: str) -> bool:
    """True when a link leads from this file, or a passage of it, to a captured source."""
    captured = "SELECT 1 FROM item i WHERE i.sha256 = {} AND i.scan_id = ? AND i.state = 'captured'"
    rows = reader.conn.execute(
        f"""
        SELECT 1 FROM link WHERE level = 'doc' AND a_id = ? AND direction <> 'b_from_a'
            AND b_id <> a_id AND EXISTS ({captured.format('link.b_id')})
        UNION ALL
        SELECT 1 FROM link WHERE level = 'doc' AND b_id = ? AND direction <> 'a_from_b'
            AND b_id <> a_id AND EXISTS ({captured.format('link.a_id')})
        LIMIT 1
        """,
        (sha256, reader.scan_id, sha256, reader.scan_id),
    ).fetchone()
    if rows is not None:
        return True
    own = {p["body_hash"] for p in verdicts.passages_of_blob(reader.conn, sha256)}
    return any(link.child in own for link in reader.links)


def _unverifiable(reader: _Reader) -> list[dict]:
    """Documents declared derived for which no source was captured."""
    found = []
    items = reader.conn.execute(
        """
        SELECT i.root_id, r.label, i.path, i.sha256 FROM item i JOIN root r USING (root_id)
        WHERE i.scan_id = ? AND i.state = 'captured' AND i.kind = 'doc'
        ORDER BY i.root_id, i.path
        """,
        (reader.scan_id,),
    ).fetchall()
    for item in items:
        origin = reader.declarations.origin_of(item["root_id"], item["path"], item["sha256"])
        if origin != "declared_derived" or _has_captured_source(reader, item["sha256"]):
            continue
        passages = verdicts.passages_of_blob(reader.conn, item["sha256"])
        first = next((p for p in passages if p["kind"] != "blank"), None)
        if first is None:
            continue
        # The finding is about a file. The path is part of its identity, because two files
        # may start with the same passage.
        identity = [item["root_id"], item["path"]]
        detail = {"left_at": {"root_id": item["root_id"], "root": item["label"],
                              "path": item["path"], "line": first["start_line"]}}
        found.append(_finding("unverifiable", first["body_hash"], "", identity, detail,
                              LINEAGE_DETECTOR, True))
    return found


# --------------------------------------------------------------------------- run

def _store(conn: sqlite3.Connection, scan_id: int, findings: list[dict],
           show_inferred: str) -> None:
    """Make this module's findings exactly those the latest scan supports.

    Findings of other detectors (``kblayer.revisions``) are left alone.
    """
    keep = {finding["finding_id"] for finding in findings}
    old = conn.execute(
        "SELECT finding_id FROM finding WHERE detector IN (?, ?, ?, ?)", DETECTORS
    ).fetchall()
    conn.executemany("DELETE FROM finding WHERE finding_id = ?",
                     [(row["finding_id"],) for row in old if row["finding_id"] not in keep])
    conn.executemany(
        """
        INSERT INTO finding(finding_id, type, left_hash, right_hash, detail_json, detector,
                            display, scan_id)
        VALUES (:finding_id, :type, :left_hash, :right_hash, :detail_json, :detector,
                :display, :scan_id)
        ON CONFLICT(finding_id) DO UPDATE SET detail_json = excluded.detail_json,
            detector = excluded.detector, display = excluded.display, scan_id = excluded.scan_id
        """,
        [{**finding, "scan_id": scan_id} for finding in findings],
    )
    conn.executemany(
        "INSERT INTO meta(key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        [(verdicts.COMPARED_SCAN_KEY, str(scan_id)), (MODE_KEY, show_inferred)],
    )


def _not_extracted(reader: _Reader) -> int:
    """Passage texts of the latest scan whose values were never extracted."""
    return reader.conn.execute(
        """
        SELECT COUNT(DISTINCT p.body_hash) FROM passage p
        JOIN doc_text d ON d.doc_text_id = p.doc_text_id
        JOIN item i ON i.sha256 = d.sha256
        WHERE i.scan_id = ? AND i.state = 'captured' AND NOT EXISTS (
            SELECT 1 FROM atom_run a WHERE a.body_hash = p.body_hash AND a.extractor_version = ?)
        """,
        (reader.scan_id, reader.atoms.EXTRACTOR_VERSION),
    ).fetchone()[0]


def run(conn: sqlite3.Connection, *, show_inferred: str = "strict") -> dict:
    """Write the findings for the latest finished scan. The caller commits.

    ``show_inferred`` decides what is shown of findings on inferred links: see the module
    docstring. The same findings are recorded in both modes.
    Returns the number of findings per type (shown and hidden) and what was left out.
    """
    if show_inferred not in SHOW_MODES:
        raise ValueError(f"show_inferred must be one of {SHOW_MODES}, not {show_inferred!r}")
    scan_id = store.latest_scan_id(conn)
    if scan_id is None:
        return {"scan_id": None, "show_inferred": show_inferred, "findings": {}, "shown": 0, "hidden": 0,
                "labels_too_general": 0, "bodies_without_extraction": 0,
                "note": "No finished scan; nothing was compared"}
    reader = _Reader(conn, scan_id, show_inferred)
    reader.links = _lineage_links(reader)
    reader.matched = []
    contested, too_general = _contested(reader)
    collected = _compare_links(reader) + contested + _unverifiable(reader)

    unique: dict[str, dict] = {}
    for finding in collected:
        unique.setdefault(finding["finding_id"], finding)
    findings = list(unique.values())
    _store(conn, scan_id, findings, show_inferred)
    account.ensure_schema(conn)
    conn.execute("DELETE FROM compare_matched")
    conn.executemany("INSERT INTO compare_matched VALUES (?, ?, ?, ?, ?, ?)", sorted(set(reader.matched)))

    by_type = {kind: sum(1 for f in findings if f["type"] == kind) for kind in store.FINDING_TYPES}
    shown = sum(f["display"] for f in findings)
    return {"scan_id": scan_id, "show_inferred": show_inferred, "findings": by_type, "shown": shown,
            "hidden": len(findings) - shown, "labels_too_general": too_general,
            "bodies_without_extraction": _not_extracted(reader)}
