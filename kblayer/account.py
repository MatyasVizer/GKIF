"""The account of every line: each value that a page states, and what happened to it.

A value is a duration, size, rate, count, port, version, endpoint, name of a setting, a known
service in a statement about calls, or a team in a statement about ownership. Each ends in one
state: ``agrees`` (compared, with the place in the source), ``differs`` (a finding with
``display = 1``), ``to check`` (a finding with ``display = 2``) or ``not checked`` (with a short
reason). Nothing is called ``agrees`` that was not compared; when it is in doubt whether a text is
a value, it is kept and stays ``not checked``.

The table is written at the end of the conformance stage. A read adds the findings that are stored
now, so a finding added later is seen as well.
"""

from __future__ import annotations

import json
import re
import sqlite3
from bisect import bisect_right, insort
from typing import Iterable

from kblayer import atoms, store
from kblayer.model import Atom

DIFFERS, TO_CHECK, NOT_CHECKED, AGREES = "differs", "to check", "not checked", "agrees"
#: When one value has several states, the first of these holds.
_RANK = {DIFFERS: 0, TO_CHECK: 1, AGREES: 2, NOT_CHECKED: 3}
BUILT_KEY = "account_scan_id"

NOT_RECOGNISED = "not recognised as a statement about a service"
NO_SOURCE = "nothing in the sources read so far states this"
MENTION = "what this line says about it was not compared"
OTHER_VALUE = "another value beside a compared one; it was not compared"
PAST = "the page is about the past or a decision"
SUPERSEDED = "a later version of this document exists"

MAX_VALUE_CHARS = 60

_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS account ("
    " root_id INTEGER NOT NULL, root TEXT NOT NULL, path TEXT NOT NULL, line INTEGER NOT NULL, end_line INTEGER NOT NULL,"
    " offset_line INTEGER NOT NULL, start INTEGER NOT NULL, end INTEGER NOT NULL, body_hash TEXT NOT NULL,"
    " value TEXT NOT NULL, service TEXT NOT NULL, kind TEXT NOT NULL, state TEXT NOT NULL, reason TEXT NOT NULL,"
    " source TEXT NOT NULL, finding_id TEXT NOT NULL)",
    "CREATE INDEX IF NOT EXISTS account_page ON account(root_id, path, body_hash, offset_line)",
    "CREATE INDEX IF NOT EXISTS account_service ON account(service, state)",
    # Written by ``compare``: the values of a passage that equal a value of a linked source.
    "CREATE TABLE IF NOT EXISTS compare_matched ("
    " left_hash TEXT NOT NULL, start INTEGER NOT NULL, end INTEGER NOT NULL, root_id INTEGER NOT NULL,"
    " path TEXT NOT NULL, line INTEGER NOT NULL)",
    "CREATE INDEX IF NOT EXISTS compare_matched_left ON compare_matched(left_hash)",
)

_COLUMNS = ("root_id", "root", "path", "line", "end_line", "offset_line", "start", "end", "body_hash",
            "value", "service", "kind", "state", "reason", "source", "finding_id")


def ensure_schema(conn: sqlite3.Connection) -> None:
    for statement in _SCHEMA:
        conn.execute(statement)


def built(conn: sqlite3.Connection, scan_id: int | None = None) -> bool:
    """Whether the account belongs to the latest scan."""
    scan_id = store.latest_scan_id(conn) if scan_id is None else scan_id
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (BUILT_KEY,)).fetchone()
    return row is not None and scan_id is not None and row[0] == str(scan_id)


# --------------------------------------------------------------------------- what is a value

_SKIPPED_TYPES = ("negation", "modal", "date", "identifier")
#: Digits that no detector claimed: "5m", "512M", "1.500".
_DIGITS = re.compile(r"(?<![\w.,/#$\\-])\d+(?:[.,]\d+)*(?![\d])(?:\s?(?:(?:ms|s|m|h|d|[KMG]i?B?)(?![\w])|%))?")
#: Numbers that number something or name a time of day.
_NUMBERING = re.compile(
    r"(?:\b(?:section|step|chapter|figure|table|page|item|part|phase|rfc|issue|ticket|pr|adr|no\.|nr\.)\s*#?\s*\d+(?:\.\d+)*)"
    r"|(?<![\w.])\d{1,2}:\d{2}(?::\d{2})?(?!\d)"
    r"|^[ \t>]*(?:[-*+][ \t]+)?\d{1,4}[.)](?=[ \t])"
    r"|^[ \t>]*#{1,6}[ \t]+\d+(?:\.\d+)*[.)]?(?=[ \t])", re.I | re.M)
_WORD_COUNT = re.compile(
    r"\b(?:once|twice|thrice|(?:no|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\s+"
    r"(?:retry|retries|replicas?|instances?|copies|pods?|attempts?|times))\b", re.I)
_SETTING = re.compile(r"(?<![\w<>{}$*.-])[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+(?![\w<>{}*]|\.\w)")
_MARKED_KEY = re.compile(r"`([A-Za-z][\w-]*(?:[._:][A-Za-z][\w-]*|[a-z][A-Z]\w*)+)`")
_FILE_NAME = re.compile(r"\.(?:md|txt|ya?ml|json|toml|py|js|ts|go|java|rs|sh|conf|ini|xml|proto|sql|tf|env|cs|rb)$", re.I)
_OWNING = re.compile(r"\b(?:own(?:s|ed|er|ers|ership|ing)?|maintain\w*|responsib\w*|contact|operated|team|teams|squad|on-?call|steward\w*)\b", re.I)
_CALLING = re.compile(r"\b(?:call(?:s|ed|er|ers|ing)?|depend\w*|uses?|used by|upstreams?|downstreams?|consum\w*|talks? to|sends? (?:\w+ )?to|connects? to)\b", re.I)
#: Lines that say something about retries, or about what can be deleted, without a number or a path.
_SAYS_RETRIES = re.compile(r"\bretr(?:y|ies|ied|ying)\b", re.I)
_SAYS_ENDPOINT = re.compile(r"(?-i:\b(?:DELETE|PUT|PATCH|POST)\b)(?!\s+/)|\b(?:can|cannot|may|must)\s+(?:not\s+)?(?:only\s+)?be\s+(?:deleted|cancelled|removed|withdrawn|undone)\b"
                            r"|\bto\s+(?:undo|cancel|delete|withdraw)\b", re.I)
#: "All three callers", "two services call it", "the three backends": other services without their names.
_COUNTS_SERVICES = re.compile(
    r"\b(?:(?:all\s+)?(?:two|three|four|five|six|seven|eight|nine|ten|\d{1,2})|all|both)\s+(?:(?:of|other|the|our|more|[a-z]+-[a-z]+)\s+){0,2}"
    r"(?:services|programs|apps|callers|backends|neighbours|neighbors|consumers|clients|upstreams|dependencies)\b", re.I)
#: "the pricing service", "from the pricing and catalogue services": everyday names that the sources need not know.
_SERVICE_IN_WORDS = re.compile(r"\bthe\s+(?:[\w-]+\s+){1,4}(?:services?|apps?)\b", re.I)
#: A setting written as code in small letters: `stock-count-timeout`.
_MARKED_NAME = re.compile(r"`([a-z][a-z0-9]*(?:[-_][a-z0-9]+){1,6})`")
_NOTHING = re.compile(r"[\s\u2013\u2014-]*|n/?a|none|nobody|nothing|-", re.I)
_LABELLED = re.compile(r"^\s*(?:[-*+]\s+)?(?P<label>[A-Z][\w '/-]{1,40}?)\s*:\s+(?P<rest>\S.*)$")
#: Head of the column that says which service a row is about.
_SUBJECT_HEAD = re.compile(r"\b(?:services?|programs?|apps?|applications?|components?|systems?|modules?|names?|who|what)\b|^\W*$", re.I)
#: Lines that only lead to other pages.
_LEADS_ON = re.compile(r"^\W*(?:see(?: also)?|more(?: in| on| about)?|related|back to|read|next|previous)\b", re.I)
_CODE_COLUMN = re.compile(r"\b(?:code|status|http)\b", re.I)
_ORDINAL_COLUMN = re.compile(r"(?:#|no\.?|nr\.?|step|order|id|rank)", re.I)
_PAYLOAD_FENCE = re.compile(r"\s*(?:```|~~~)\s*(?:json|jsonc|xml|html|proto|graphql|sample|example|output|log)\b", re.I)
_KIND_WORDS = tuple((kind, re.compile(rf"\b(?:{words})\b", re.I)) for kind, words in (
    ("timeout", r"time[ -]?outs?|timeouts?|time limit|deadline"), ("retries", r"retr(?:y|ies)"),
    ("replicas", r"replicas?|instances|copies|pods"), ("port", r"ports?"), ("owner", r"own(?:s|ed|er|ers)?|maintain\w*|team"),
    ("calls", r"calls?|called by|depends|dependencies|upstreams?"), ("version", r"version|release"),
    ("rate", r"rate|requests (?:per|a|an)|rpm|rps"), ("memory", r"memory"), ("body", r"body|payload"),
))
_COUNTED = re.compile(r"\b(replicas?|instances?|copies|pods?|retry|retries)\b", re.I)
_KIND_OF_TYPE = {"duration": "timeout", "port": "port", "version": "version", "endpoint": "endpoints"}


def _is_payload(text: str) -> bool:
    """A code block that shows an example of data, not a command or a setting."""
    if _PAYLOAD_FENCE.match(text):
        return True
    body = re.sub(r"^\s*(?:```|~~~)[^\n]*\n", "", text).lstrip()
    return body.startswith(("{", "[", "<"))


class _Lines:
    """The line (0-based) of a position, looked up: a long table is one passage."""

    def __init__(self, text: str) -> None:
        self.starts = [0, *(match.end() for match in re.finditer("\n", text))]

    def of(self, position: int) -> int:
        return bisect_right(self.starts, position) - 1


class _Spans:
    """Spans that do not overlap each other much, asked which of them a span touches."""

    def __init__(self, spans: Iterable[tuple] = ()) -> None:
        self.items = sorted(spans, key=lambda item: item[:2])
        self.longest = max((item[1] - item[0] for item in self.items), default=0)

    def add(self, item: tuple) -> None:
        insort(self.items, item, key=lambda one: one[:2])
        self.longest = max(self.longest, item[1] - item[0])

    def touching(self, start: int, end: int) -> list[tuple]:
        first = bisect_right(self.items, start - self.longest - 1, key=lambda one: one[0])
        found = []
        for item in self.items[first:]:
            if item[0] >= end:
                break
            if start < item[1]:
                found.append(item)
        return found


class _Passage:
    def __init__(self, text: str, plain: str, kind: str) -> None:
        self.text, self.plain, self.kind = text, plain, kind
        self.lines = _Lines(plain)
        self.heads = plain.partition("\n")[0].strip().strip("|").split("|") if kind == "table" else []

    def line_of(self, position: int) -> str:
        begin = self.plain.rfind("\n", 0, position) + 1
        end = self.plain.find("\n", position)
        return self.plain[begin:len(self.plain) if end < 0 else end]

    def column_head(self, position: int) -> str:
        if self.kind != "table":
            return ""
        begin = self.plain.rfind("\n", 0, position) + 1
        index = self.plain[begin:position].count("|") - self.line_of(position).lstrip().startswith("|")
        return self.heads[index].strip() if 0 <= index < len(self.heads) else ""


def _tokens(passage: _Passage, found: list[Atom], known, heading: str) -> list[tuple[int, int, str]]:
    """(start, end, type) of every value of a passage, in text order, without overlaps."""
    taken = _Spans()
    out: list[tuple[int, int, str]] = []

    def add(start: int, end: int, kind: str) -> None:
        if not taken.touching(start, end):
            taken.add((start, end))
            out.append((start, end, kind))

    for match in _NUMBERING.finditer(passage.plain):
        taken.add(match.span())
    for atom in sorted(found, key=lambda one: one.start):
        if atom.type in _SKIPPED_TYPES:
            if atom.type == "date":
                taken.add((atom.start, atom.end))
            continue
        head = passage.column_head(atom.start)
        if atom.type == "http_status" and (_CODE_COLUMN.search(head) or passage.kind != "table"):
            taken.add((atom.start, atom.end))
            continue
        if atom.type == "number" and not atom.unit and _ORDINAL_COLUMN.fullmatch(head):
            taken.add((atom.start, atom.end))
            continue
        if atom.type == "url" and not re.match(r"\w+://[\w-]+(?::\d+)?(?:/|$)|\w+://[^/]+:\d+", atom.raw):
            taken.add((atom.start, atom.end))        # a link to a page, not an address of the system
            continue
        add(atom.start, atom.end, atom.type)
    for match in _WORD_COUNT.finditer(passage.plain):
        add(*match.span(), "number")
    for match in _DIGITS.finditer(passage.plain):
        if not (re.fullmatch(r"(?:19|20)\d\d", match.group())) \
                and not _ORDINAL_COLUMN.fullmatch(passage.column_head(match.start())) \
                and not _CODE_COLUMN.search(passage.column_head(match.start())):
            suffix = match.group().lstrip("0123456789., ")
            add(*match.span(), "size" if suffix[:1] in ("K", "M", "G") else "duration" if suffix in ("ms", "s", "m", "h", "d")
                else "number")
    for match in _SETTING.finditer(passage.plain):
        add(*match.span(), "setting name")
    for match in _MARKED_KEY.finditer(passage.text):
        if not _FILE_NAME.search(match[1]):
            add(*match.span(1), "setting name")
    if known is not None:
        heading = heading.rsplit(" > ", 1)[-1]
        for match in re.finditer(r"[^\n]+", passage.plain):
            line, begin = match.group(), match.start()
            context = lambda position: f"{line} {passage.column_head(position)} {heading}"
            for name in known.names.find(passage.plain, begin, match.end()):
                if passage.kind != "heading" and _CALLING.search(context(name.start)):
                    add(name.start, name.end, "service")
            for team in known.teams.find(line):
                position = passage.plain.find(team, begin, match.end())
                if position >= 0 and _OWNING.search(context(position)):
                    add(position, position + len(team), "team")
    return sorted(out)


def _guess_kind(passage: _Passage, start: int, type_: str) -> str:
    """What a value that no statement covers is probably about, or ''."""
    if match := _COUNTED.search(passage.plain, start, start + 30):
        return "retries" if match[1].lower().startswith("retr") else "replicas"
    allowed = {"duration": ("timeout", "retries"), "size": ("memory", "body"), "port": ("port",),
               "version": ("version",), "endpoint": ("endpoints",)}.get(type_)
    for text in (passage.column_head(start), passage.line_of(start)):
        for kind, words in _KIND_WORDS:
            if (allowed is None or kind in allowed) and words.search(text):
                return kind
    return {"service": "calls", "team": "owner", "setting name": "setting"}.get(type_) or _KIND_OF_TYPE.get(type_, "")


# --------------------------------------------------------------------------- writing

def write(conn: sqlite3.Connection, scan_id: int | None, known, notes: dict, passages: Iterable[tuple]) -> None:
    """Replace the account. The caller commits.

    ``notes`` maps (root_id, path, first line of a passage) to what the conformance stage did
    there: ``{"statements": [...], "skips": [...]}``. ``passages`` yields
    ``(place, text, plain, history)`` for every passage of every page, ``history`` being '' or
    why the passage was not read.
    """
    ensure_schema(conn)
    conn.execute("DELETE FROM account")
    if scan_id is None:
        return
    rows: list[tuple] = []
    for place, text, plain, history in passages:
        if place.kind in ("blank", "frontmatter") or place.kind == "code" and _is_payload(text):
            continue
        found = [Atom(r["type"], r["raw"], r["norm"], r["unit"], r["start"], r["end"]) for r in conn.execute(
            "SELECT * FROM atom WHERE body_hash = ? AND extractor_version = ?", (place.body_hash, atoms.EXTRACTOR_VERSION))]
        passage = _Passage(text, plain, place.kind)
        tokens = _tokens(passage, found, known, place.heading_path)
        noted = notes.get((place.root_id, place.path, place.start_line), {})
        entries = _entries(passage, place, known, tokens, noted, history)
        _overlay(conn, place.body_hash, passage.text, entries)
        _several(passage, known, entries)
        for entry in entries:
            offset = passage.lines.of(entry["start"])
            entry.update(root_id=place.root_id, root=place.root, path=place.path, body_hash=place.body_hash,
                         offset_line=offset, line=place.start_line + offset,
                         end_line=place.start_line + passage.lines.of(max(entry["end"] - 1, entry["start"])))
            rows.append(tuple(entry.get(name, "") for name in _COLUMNS))
    conn.executemany(f"INSERT INTO account({', '.join(_COLUMNS)}) VALUES ({', '.join('?' * len(_COLUMNS))})", rows)
    conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)", (BUILT_KEY, str(scan_id)))


def _entry(start: int, end: int, value: str, service: str, kind: str, state: str, reason: str = "",
           source: str = "", finding_id: str = "") -> dict:
    return {"start": start, "end": end, "value": " ".join(value.split())[:MAX_VALUE_CHARS], "service": service,
            "kind": kind, "state": state, "reason": reason, "source": source, "finding_id": finding_id}


def _entries(passage: _Passage, place, known, tokens: list, noted: dict, history: str) -> list[dict]:
    """The entries of one passage: the statements first, then the values that none of them covers."""
    title = "" if known is None or place.title_service is None else known.nodes[place.title_service]["name"]
    made: dict[tuple[int, int], dict] = {}
    covered = _Spans()
    values = _Spans(tokens)
    for said in noted.get("statements", ()):
        start, end = said["start"], said["end"]
        inside = values.touching(start, end)
        if said["kind"] in ("calls", "owner"):
            # A list of names or a team was compared; a number in the same cell was not.
            for a, b, type_ in inside:
                if type_ not in ("service", "team"):
                    made.setdefault((a, b), _entry(a, b, passage.plain[a:b], said["service"],
                                                   _guess_kind(passage, a, type_), NOT_CHECKED, OTHER_VALUE))
        covered.add((start, end))
        parts = [(start, end, said["state"], said["reason"], said["source"])]
        if said["is_value"] and len(inside) > 1 and said["state"] == AGREES:
            # One cell with several values: only the one that equals the source was compared.
            equal = [token for token in inside if _equals(passage.plain[token[0]:token[1]], said["compared"])]
            parts = [(a, b, AGREES, "", said["source"]) if (a, b, kind) in equal else (a, b, NOT_CHECKED, OTHER_VALUE, "")
                     for a, b, kind in inside]
        for a, b, state, reason, source in parts:
            entry = _entry(a, b, passage.plain[a:b], said["service"], said["kind"], state, reason, source,
                           said["finding_id"] if state != AGREES else "")
            if (a, b) not in made or _RANK[state] < _RANK[made[a, b]["state"]]:
                made[a, b] = entry
    skips = noted.get("skips", ())
    said_of_line: dict[int, str] = {}
    for at, why in skips:
        said_of_line.setdefault(passage.lines.of(at), why)
    named_on: dict[int, set[int]] = {}
    for start, end, type_ in tokens:
        if covered.touching(start, end):
            continue
        reason = history or said_of_line.get(passage.lines.of(start), NOT_RECOGNISED)
        service = title
        if known is not None and not service:
            number = passage.lines.of(start)
            if number not in named_on:
                begin = passage.lines.starts[number]
                named_on[number] = {one.service for one in known.names.find(
                    passage.plain, begin, begin + len(passage.line_of(start)))}
            if len(named_on[number]) == 1:
                service = known.nodes[next(iter(named_on[number]))]["name"]
        made[start, end] = _entry(start, end, passage.plain[start:end], service, _guess_kind(passage, start, type_),
                                  NOT_CHECKED, reason)
    held = {passage.lines.of(a) for a, _ in made}
    for at, why in skips:           # recognised and not decided, where no value was found to hang it on
        if passage.lines.of(at) not in held:
            held.add(passage.lines.of(at))
            rest = passage.plain[at:].partition("\n")[0].split("|")[0].strip()
            if rest:
                end = at + len(rest)
                made[at, end] = _entry(at, end, rest, title, _guess_kind(passage, at, ""), NOT_CHECKED, why)
    if known is not None and passage.kind not in ("heading", "code"):
        _mentions(passage, place, known, made, title, history)
    return [made[key] for key in sorted(made)]


def _mentions(passage: _Passage, place, known, made: dict, title: str, history: str) -> None:
    """The safety net: what a line says about another service, a team, retries or a deletion, when no rule spoke of it.

    Patterns can never foresee every wording. A line that names such a thing and has no entry about it would be passed
    over in silence, so it gets one: not checked.
    """
    own = place.title_service
    offset = 0
    for number, line in enumerate(passage.plain.split("\n")):
        begin, offset = offset, offset + len(line) + 1
        if not line.strip() or passage.kind == "table" and number < 2 or _LEADS_ON.match(line):
            continue
        end = begin + len(line)
        here = {span: entry for span, entry in made.items() if span[0] < end and begin < span[1]}
        names = known.names.find(passage.plain, begin, end)
        if passage.kind == "table" and names and not line[:names[0].start - begin].strip(" |`*[_"):
            if any(span[0] >= names[0].end for span in here) or len({name.service for name in names}) == 1:
                made.pop(next((span for span in here if span[0] < names[0].end and names[0].start < span[1]
                               and here[span]["state"] == NOT_CHECKED), None), None)
            subject = names[0].service      # the service that the row is about
        else:
            subject = own if own is not None else names[0].service if names and here else None
        subject_name = title or (known.nodes[subject]["name"] if subject is not None else "")
        _unknown(passage, begin, end, made, subject_name, history)
        texts = known.nodes
        for name in names:
            span = (name.start, name.end)
            if passage.kind == "table" and name.service == subject != own and not line[:name.start - begin].strip(" |`*[_") == "" \
                    and not _SUBJECT_HEAD.search(passage.column_head(name.start)):
                subject_name = ""       # the row may be about something that the sources do not know
            elif name.service in (own, subject):
                continue
            if any(a < span[1] and span[0] < b for a, b in made) \
                    or name.service != subject and texts[name.service]["name"] in {entry["service"] for entry in here.values()}:
                continue
            made[span] = _entry(*span, passage.plain[span[0]:span[1]], subject_name,
                                "calls", NOT_CHECKED, history or MENTION)
        for team in known.roster.find(passage.plain, begin, end):
            if not any(a < team.end() and team.start() < b for a, b in made):
                made[team.span()] = _entry(*team.span(), team.group(), subject_name, "owner", NOT_CHECKED, history or MENTION)
        nothing_yet = not any(span[0] < end and begin < span[1] for span in made)
        for kind, pattern in (("retries", _SAYS_RETRIES), ("endpoints", _SAYS_ENDPOINT), ("calls", _COUNTS_SERVICES),
                              *((("calls", _SERVICE_IN_WORDS),) if nothing_yet and passage.kind != "table" else ())):
            for match in pattern.finditer(passage.plain, begin, end):
                if not any(a < match.end() and match.start() < b for a, b in made):
                    made[match.span()] = _entry(*match.span(), match.group(), subject_name, kind, NOT_CHECKED, history or MENTION)
        if passage.kind == "table" and names and not any(span[0] < end and begin < span[1] for span in made):
            span = _longest_cell(passage, begin, end, names)
            if span:                # a row about a service whose words no rule can read
                made[span] = _entry(*span, passage.plain[slice(*span)], subject_name, "", NOT_CHECKED, history or MENTION)


def _longest_cell(passage: _Passage, begin: int, end: int, names: list) -> tuple[int, int] | None:
    """The longest cell in words beside the names of a row."""
    best = None
    for part, start, _ in _cells_of(passage.plain[begin:end].split("|"), begin):
        start += len(part) - len(part.lstrip())
        stop = start + len(part.strip())
        if len(part.split()) >= 3 and not any(start <= name.start < stop for name in names) \
                and (best is None or stop - start > best[1] - best[0]):
            best = (start, stop)
    return best


def _unknown(passage: _Passage, begin: int, end: int, made: dict, service: str, history: str) -> None:
    """What stands where a value belongs and is nothing that the sources know: a team, a caller, a setting.

    Of all lines these need the word "not checked" most: the sources may not have been read far enough.
    """
    def add(start: int, stop: int, kind: str) -> None:
        if passage.plain[start:stop].strip() and not any(a < stop and start < b for a, b in made):
            made[start, stop] = _entry(start, stop, passage.plain[start:stop], service, kind, NOT_CHECKED, history or NO_SOURCE)

    for match in _MARKED_NAME.finditer(passage.text, begin, min(len(passage.text), end)):
        if passage.plain[match.start(1):match.end(1)] == match[1] and not _FILE_NAME.search(match[1]):
            add(*match.span(1), "setting")
    if passage.kind == "table":
        position = begin
        for part in passage.plain[begin:end].split("|"):
            start, stop = position + len(part) - len(part.lstrip()), position + len(part.rstrip())
            position += len(part) + 1
            if stop - start < 2 or stop - start > 80 or _NOTHING.fullmatch(part.strip()):
                continue
            head = passage.column_head(start)
            if _OWNING.search(head):
                add(start, stop, "owner")
            elif _CALLING.search(head):
                add(start, stop, "calls")
    elif match := _LABELLED.match(passage.plain[begin:end]):
        kind = "owner" if _OWNING.search(match["label"]) else "calls" if _CALLING.search(match["label"]) else ""
        if kind and not _NOTHING.fullmatch(match["rest"].strip(" .")):
            add(begin + match.start("rest"), min(begin + match.end("rest"), begin + match.start("rest") + 80), kind)


def _several(passage: _Passage, known, entries: list[dict]) -> None:
    """A row for several services with several values in a cell: which belongs to which was not compared."""
    if known is None or passage.kind != "table":
        return
    for entry in entries:
        if entry["state"] != AGREES or entry["finding_id"] or entry["service"] and entry["kind"]:
            continue
        begin = passage.plain.rfind("\n", 0, entry["start"]) + 1
        cells = passage.line_of(entry["start"]).split("|")
        if any(len({name.service for name in known.names.find(cell, 0, len(cell))}) > 1 for cell in cells) \
                and any("," in cell and a <= entry["start"] < b for cell, a, b in _cells_of(cells, begin)):
            entry.update(state=NOT_CHECKED, reason="the row holds values of several services", source="")


def _cells_of(cells: list[str], begin: int) -> list[tuple[str, int, int]]:
    found = []
    for cell in cells:
        found.append((cell, begin, begin + len(cell)))
        begin += len(cell) + 1
    return found


def _equals(text: str, compared: Atom | None) -> bool:
    if compared is None:
        return False
    return any(atoms.same_value(atom, compared) for atom in atoms.extract(text)) \
        or text.strip() == compared.norm


def _overlay(conn: sqlite3.Connection, body_hash: str, text: str, entries: list[dict]) -> None:
    """Add what the stored findings and matches say about the values of a passage."""
    spans = _Spans((entry["start"], entry["end"], number) for number, entry in enumerate(entries))

    def touching(start: int, end: int) -> list[dict]:
        return [entries[item[2]] for item in spans.touching(start, end)]

    for row in conn.execute("SELECT start, end, root_id, path, line FROM compare_matched WHERE left_hash = ?", (body_hash,)):
        for entry in touching(row["start"], row["end"]):
            if entry["state"] == NOT_CHECKED:
                entry.update(state=AGREES, reason="", source=f"{row['path']}:{row['line']}" if row["line"] else row["path"])
    for row in conn.execute(
            "SELECT finding_id, display, detail_json, left_hash, type FROM finding WHERE left_hash = ? AND display > 0"
            " AND type IN ('value_differs', 'value_missing', 'contested', 'stale') AND detector NOT LIKE 'revisions%'"
            " UNION SELECT finding_id, display, detail_json, left_hash, type FROM finding WHERE right_hash = ?"
            " AND display > 0 AND type = 'contested'", (body_hash, body_hash)):
        detail = json.loads(row["detail_json"])
        side = detail.get("left" if row["left_hash"] == body_hash else "right") or {}
        start, end = side.get("start"), side.get("end")
        if start is None or end is None or not 0 <= start <= len(text):
            continue
        state = TO_CHECK if row["display"] == 2 else DIFFERS
        at = detail.get("right_at" if row["left_hash"] == body_hash else "left_at") or {}
        source = f"{at.get('path', '')}:{at['line']}" if at.get("line") else str(at.get("path", ""))
        reason = str(detail.get("to_check") or "") if state == TO_CHECK else ""
        hit = touching(start, end)
        if not hit:
            hit = [_entry(start, end, str(side.get("raw") or text[start:end]), str(detail.get("service") or ""),
                          "", NOT_CHECKED)]
            spans.add((start, end, len(entries)))
            entries.extend(hit)
        for entry in hit:
            # The finding that an entry rests on says what it is now, whatever it was when the table was written.
            if entry["finding_id"] == row["finding_id"] and entry["state"] in (DIFFERS, TO_CHECK) \
                    or _RANK[state] < _RANK[entry["state"]]:
                entry.update(state=state, reason=reason, source=source, finding_id=row["finding_id"])


# --------------------------------------------------------------------------- reading

def rows_of_page(conn: sqlite3.Connection, root_id: int, path: str) -> list[dict]:
    return [dict(row) for row in conn.execute(
        "SELECT * FROM account WHERE root_id = ? AND path = ? ORDER BY line, start", (root_id, path))]


def of_passage(conn: sqlite3.Connection, root_id: int, path: str, body_hash: str, text: str,
               start_line: int | None, lines: tuple[int, int] | None = None) -> list[dict]:
    """The entries of one passage of a page, at the lines where the passage stands now.

    With ``lines``, only the rows that can stand on them are read.
    """
    sql, wanted = "SELECT * FROM account WHERE root_id = ? AND path = ? AND body_hash = ?", [root_id, path, body_hash]
    if lines is not None and start_line is not None:
        sql += " AND offset_line BETWEEN ? AND ?"       # a value may begin a few lines above what it says
        wanted += [lines[0] - start_line - 20, lines[1] - start_line]
    own = [dict(row) for row in conn.execute(sql + " ORDER BY line, start", wanted)]
    if not own:
        entries: list[dict] = []
    else:
        first = own[0]["line"] - own[0]["offset_line"]     # the same text twice on a page is taken once
        entries = [row for row in own if row["line"] - row["offset_line"] == first]
    _overlay(conn, body_hash, text, entries)
    lines = _Lines(text)
    for entry in entries:
        entry["line"] = (start_line or 1) + lines.of(entry["start"])
        entry["end_line"] = (start_line or 1) + lines.of(max(entry["end"] - 1, entry["start"]))
    return sorted(entries, key=lambda entry: (entry["line"], entry["start"]))


def short_reason(reason: str) -> str:
    if reason.startswith(("the map knows no", "the map holds no")):
        return NO_SOURCE
    return reason or NOT_RECOGNISED


def compact(entries: list[dict], limit: int, *, reasons: bool = False, more: str = "") -> str:
    """"41: 11 s; 45-47: 'called by'", cut at ``limit`` characters with the number of lines left out."""
    from kblayer import verdicts        # imported late: verdicts imports this module

    by_line: dict[int, list[dict]] = {}
    for entry in entries:
        by_line.setdefault(entry["line"], []).append(entry)

    def said(own: list[dict]) -> str:
        texts = []
        for entry in own:
            text = verdicts.show_value(entry["value"])
            if reasons:
                text += f" ({verdicts.one_line(short_reason(entry['reason']), 90)})"
            elif entry["state"] == AGREES and entry["source"]:
                text += f" = {verdicts.show_plain_path(entry['source'])}"
            if text not in texts:
                texts.append(text)
        return ", ".join(texts)

    runs: list[list] = []
    length, unread = 0, 0
    ordered = sorted(by_line)
    for number, line in enumerate(ordered):
        text = said(by_line[line])
        if runs and runs[-1][2] == text and runs[-1][1] == line - 1:
            runs[-1][1] = line
            continue
        if length > limit:          # enough to be cut: the other lines are only counted
            unread = len(ordered) - number
            break
        runs.append([line, line, text])
        length += len(text) + 6
    parts = [f"{a}{f'-{b}' if b != a else ''}: {text}" for a, b, text in runs]
    whole = "; ".join(parts)
    if not unread and len(whole) <= limit:
        return whole
    shown: list[str] = []
    for part in parts:
        if len("; ".join([*shown, part])) > limit - 60 - len(more):
            break
        shown.append(part)
    rest = len(parts) - len(shown) + unread
    note = f"and {rest} more place{'s' if rest != 1 else ''}" + (f" ({more})" if more else "")
    return "; ".join([*shown, note])


def totals(conn: sqlite3.Connection) -> dict | None:
    """Counts over all pages, or None when no account of the latest scan exists."""
    if not built(conn):
        return None
    counts = dict(conn.execute("SELECT state, COUNT(*) FROM account GROUP BY state").fetchall())
    pages = conn.execute("SELECT COUNT(*) FROM (SELECT DISTINCT root_id, path FROM account)").fetchone()[0]
    result = {"statements": sum(counts.values()), "pages": pages, "agree": counts.get(AGREES, 0),
              "differ": counts.get(DIFFERS, 0), "to_check": counts.get(TO_CHECK, 0), "not_checked": counts.get(NOT_CHECKED, 0)}
    result["text"] = (f"{result['statements']} statements on {pages} pages: {result['agree']} agree, "
                      f"{result['differ']} differ, {result['to_check']} to check, {result['not_checked']} not checked")
    return result


def listing(conn: sqlite3.Connection, page: str = "", states: tuple[str, ...] = (NOT_CHECKED, TO_CHECK)) -> list[dict]:
    """Every entry in the given states, of all pages or of one (``path`` or ``root/path``)."""
    if not built(conn):
        return []
    marks = ", ".join("?" * len(states))
    sql = f"SELECT * FROM account WHERE state IN ({marks})"
    wanted: list = list(states)
    if page:
        sql += " AND (path = ? OR root || '/' || path = ?)"
        wanted += [page, page]
    return [dict(row) for row in conn.execute(sql + " ORDER BY root, path, line, start", wanted)]
