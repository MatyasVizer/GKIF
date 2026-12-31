"""What an agent concluded, checked by fixed rules against the places it cites.

``kb_conclude`` and ``kblayer conclude`` come here through ``api.conclude``. No model is called.
For each conclusion: does every cited place exist in the last scan, is the quote on those lines,
does the value stand on them (as written, as another writing
of it, or as the layer read that line; a value of several parts part by part), was the file served to the agent earlier in this session, and does
the layer hold a shown difference from a source, or a later version, for those lines. Paths,
lines, quotes and statuses are resolved as ``api.check`` resolves them.

The answer says ``supported`` when the cited text is there and holds the value. That says nothing
about whether the reasoning from the text to the claim is right.

The result carries the content to be kept in the trace as ``result.record`` and the question as
``result.question``; neither is part of the JSON. Secret-looking values are replaced in everything that is kept.
"""

from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import dataclass
from typing import Any

from kblayer import api, atoms, compare, coverage, redact, store, trace, verdicts

SUPPORTED = "supported"
DIFFERS = "differs_from_source"
VALUE_MISSING = "value_not_in_evidence"
NOT_FOUND = "evidence_not_found"
NO_EVIDENCE = "no_evidence"
SUPPORT_WORDS = (SUPPORTED, DIFFERS, VALUE_MISSING, NOT_FOUND, NO_EVIDENCE)

MEANING = ("'supported' means that the cited text is there and holds the value given. It does not say that the "
           "reasoning from the text to the claim is right. No model was used.")

#: Verdicts of ``check`` that are a shown difference; a possible conflict is not one.
DIFFERENCE_VERDICTS = ("STALE", "DIFFERS_FROM_SOURCE")
#: Calls that name or judge files without showing anything of them.
SHOWS_NOTHING = frozenset(("Glob", "kb_status", "kb_versions", "kb_note", "status", "versions"))

MAX_EXCERPT = 200
MAX_SHOWN_CLAIM = 80
MAX_SHOWN_REASONS = 4
MAX_SHOWN_REASON = 260


def run(conn: sqlite3.Connection, trace_conn: sqlite3.Connection, session_id: str, arguments: dict) -> dict:
    """Check the conclusions of one call. ``arguments`` fit ``mcp_server.CONCLUDE_SCHEMA``."""
    served = _Served(conn, trace_conn, session_id, arguments["question"])
    reading = _Reading(conn)
    checked = [_conclusion(conn, served, reading, number, given)
               for number, given in enumerate(arguments["conclusions"], 1)]
    for conclusion in checked:
        for place in conclusion["evidence"]:
            for working in ("place", "first", "last"):
                place.pop(working, None)
            for difference in place["differences"]:
                difference.pop("place", None)
    question, kept = _clean(arguments["question"]), trace.queries_kept()
    record = {
        "question": question if kept else "",
        "conclusions": checked,
        "not_found": [_clean(text) for text in arguments.get("not_found") or []],
        "scan_id": store.latest_scan_id(conn),
        "hooks_active": served.hooked,
    }
    if not kept:
        record["question_hash"] = store.sha256_hex(question.encode("utf-8"))

    counts = {word: sum(c["support"] == word for c in checked) for word in SUPPORT_WORDS}
    answer: dict = {
        "meaning": MEANING,
        "summary": {word: count for word, count in counts.items() if count},
        "conclusions": [_shown(c) for c in checked],
    }
    if any(c["support"] != SUPPORTED for c in checked):
        answer["next"] = "Correct the answer where support is not 'supported', before you give it."
    result = api.Served(verdicts.neutral_payload(answer))
    result.record, result.question = record, arguments["question"]
    return result


def _clean(text: Any) -> str:
    """Neutral text without secret-looking values, for the trace."""
    return verdicts.neutral(redact.redact(str(text), "code", "query.sh").text)


def _shown(conclusion: dict) -> dict:
    """The short form that the agent gets."""
    shown: dict = {
        "n": conclusion["n"], "claim": verdicts.one_line(conclusion["claim"], MAX_SHOWN_CLAIM),
        "support": conclusion["support"],
    }
    if conclusion["reasons"]:
        shown["reasons"] = [verdicts.one_line(r, MAX_SHOWN_REASON) for r in conclusion["reasons"][:MAX_SHOWN_REASONS]]
    if conclusion.get("sources"):
        shown["sources"] = conclusion["sources"][:3]
    if conclusion.get("what_to_do"):
        shown["what_to_do"] = conclusion["what_to_do"]
    return shown


# --------------------------------------------------------------------------- one conclusion

def _conclusion(conn: sqlite3.Connection, served: "_Served", reading: "_Reading", number: int, given: dict) -> dict:
    value = given.get("value")
    places = [_place(conn, served, item) for item in given.get("evidence") or []]
    entry: dict = {"n": number, "claim": _clean(given["claim"]), "evidence": places}
    if value is not None:
        entry["value"] = _clean(value)
    missing = [p for p in places if not p["found"]]
    found = [p for p in places if p["found"]]
    reasons = [f"{p['path']} {p['lines']}: {p['problem']}" for p in missing]

    absent: list[str] = []
    notes: list[str] = []
    if value is not None and found:
        absent, notes = _check_value(reading, value, found)
    for place in found:
        span = place.pop("span")
        shown = span.lines[place.pop("holding")] if "holding" in place else span.segment
        place["excerpt"] = verdicts.one_line(redact.redact(shown, "code", span.path).text, MAX_EXCERPT)

    against, differences, sources = _differences(value, found)
    reasons += differences

    if not places:
        support = NO_EVIDENCE
        reasons.append("no file and lines were cited")
    elif missing:
        support = NOT_FOUND
    elif against:
        support = DIFFERS
    elif absent:
        support = VALUE_MISSING
        shown_parts = ", ".join(f"'{verdicts.one_line(part, 60)}'" for part in absent)
        reasons.insert(0, f"not found on the cited lines: {shown_parts}")
        reasons += [f"{p['path']} {p['lines']} reads: {p['excerpt']}" for p in found if p.get("excerpt")][:2]
    else:
        support = SUPPORTED

    reasons += notes
    for place in found:
        reasons += [f"{place['path']} {place['lines']}: {note}" for note in place["notes"]]
        if not place["served_in"]:
            reasons.append(f"{place['path']}: {not_served(served.hooked)}")
    if places and value is None and support == SUPPORTED:
        reasons.append("no value was given, so only the places were checked")

    entry.update(support=support, reasons=[_clean(r) for r in dict.fromkeys(reasons)])
    if sources:
        entry["sources"] = sources
    advice = _advice(support, against)
    if advice:
        entry["what_to_do"] = advice
    return entry


def _differences(value: str | None, found: list[dict]) -> tuple[list[dict], list[str], list[dict]]:
    """(differences that count against the claim, what to say about all of them, their sources).

    A shown difference counts against a claim that gives the page's value as the answer, or that
    cannot be told apart from one. It does not count against a claim that also gives the source's
    value, such as "30 s; the page says 60 s", nor, without a value, against one that cites the
    source's line beside the page, nor against a value that is about something else.
    """
    parts = [value, *_parts_of(value)] if value is not None else []
    against: list[dict] = []
    reasons: list[str] = []
    sources: list[dict] = []
    for place in found:
        for difference in place["differences"]:
            where = f"{place['path']} {place['lines']}"
            source, page = difference.get("value"), difference.get("page_value")
            if value is None:
                excused = any(other is not place and other["place"] == difference.get("place")
                              and other["first"] <= difference.get("line", 0) <= other["last"] for other in found)
                said = "the source's line is cited beside it"
            elif source and any(_states(part, source) for part in parts):
                excused, said = True, "your value gives the source's"
            elif page and not any(_states(part, page) for part in parts):
                excused, said = True, "about a value that yours does not state"
            else:
                excused, said = False, ""
            if excused:
                reasons.append(f"{where} differs from its source ({said}): {difference['text']}")
            else:
                against.append(difference)
                reasons.append(f"{where}: {difference['text']}")
            short = {k: difference[k] for k in ("path", "line", "value", "kind") if difference.get(k)}
            if difference.get("path") and short not in sources:
                sources.append(short)
    return against, reasons, sources


def not_served(hooked: bool) -> str:
    """What is known about a cited file that no recorded call of the session served."""
    text = "no recorded call of this session served it"
    if hooked:
        return text
    return text + ("; files the agent opened by itself are not recorded here, so this does not mean that it "
                   "did not read it")


def _advice(support: str, against: list[dict]) -> str:
    if support == DIFFERS:
        first = next((d for d in against if d.get("value") and d.get("path")), None)
        if first:
            return verdicts.one_line(
                f"Use {first['value']} from {first['path']}:{first['line']} ({first['kind']} source), cite that "
                "line, and say that the other page differs.", MAX_SHOWN_REASON)
        return "Read the source named in the reason and say that the page differs from it."
    if support == VALUE_MISSING:
        return "Read the cited lines and correct the value or the place."
    if support == NOT_FOUND:
        return "Find the right path and lines with kb_find or kb_facts, or drop the claim."
    if support == NO_EVIDENCE:
        return "Cite the file and lines, or tell the person that the claim has no source."
    return ""


# --------------------------------------------------------------------------- one cited place

@dataclass(frozen=True)
class _Span:
    """The cited lines in the text of the scanned file."""

    target: Any             # what ``api._resolve`` made of the path
    text: str
    lines: list[str]
    segment: str
    start: int              # offsets of the segment in the text
    end: int

    @property
    def path(self) -> str:
        return self.target.path


def _place(conn: sqlite3.Connection, served: "_Served", item: dict) -> dict:
    """What is at one cited place. The path, the lines and the quote are read as ``check`` reads them."""
    given, asked = str(item["path"]), str(item["lines"])
    place: dict = {"path": verdicts.one_line(given, 300), "lines": asked, "found": False,
                   "differences": [], "notes": [], "served_in": [], "served_rows": []}
    if item.get("quote") is not None:
        place["quote"] = _clean(item["quote"])
    target = api._resolve(conn, given)
    if target.problem or target.is_folder:
        place["problem"] = (target.problem or "this is a folder; give a file").removeprefix("Not checked: ")
        return place
    place["path"], place["root"] = verdicts.one_line(target.path, 300), target.root
    text = api._captured_text(conn, target)
    if text is None:
        place["problem"] = "the file is not in the last scan"
        return place
    lines = api._line_range(asked)
    held = text.split("\n")
    count = len(held) - (1 if text.endswith("\n") else 0)
    if lines is None or lines[1] > count:
        place["problem"] = f"the file has {count} lines, so lines {asked} are not there"
        return place
    first, last = lines
    for number, seq in served.calls(target.root_id, target.path):
        place["served_in"].append(number)
        place["served_rows"].append(seq)

    start = sum(len(line) + 1 for line in held[: first - 1])
    segment = "\n".join(held[first - 1: last])
    if item.get("quote") is not None:
        problem = _quote_problem(text, segment, str(item["quote"]), lines)
        if problem:
            place["problem"] = problem
            return place
    place.update(found=True, place=[target.root_id, target.path], first=first, last=last,
                 span=_Span(target, text, held, segment, start, start + len(segment)))

    if api._read_current(conn, target).state == "changed":
        place["notes"].append("the file changed since the scan; the scanned text was checked")

    entry = api._check_one(conn, {"path": given, "lines": asked}, api.MAX_REASONS_OF_ONE)
    for reason in entry.get("reasons", []):
        line = reason.get("line")
        if line and not first <= line <= last:
            continue
        if reason["verdict"] in DIFFERENCE_VERDICTS:
            place["differences"].append(_difference(conn, reason))
        elif reason["verdict"] == "CONTESTED":
            place["notes"].append("the layer holds a possible conflict here; which side is right is not known")
    revision = entry.get("revision")
    if revision and revision.get("kind") != "series" and revision.get("is_latest") is False:
        place["notes"].append("a later version of this file exists; see kb_versions")
    return place


def _quote_problem(text: str, segment: str, quote: str, lines: tuple[int, int]) -> str:
    """'' when the quote is on the cited lines, else what is wrong."""
    if not quote.strip():
        return "the quote is empty"
    if api._find_quote(segment, quote)[1] is not None:
        return ""
    where = api._find_quote(text, quote)[1]
    if where is None:
        return "the quote does not occur in this file"
    if where[0] <= lines[1] and where[1] >= lines[0]:
        return ""           # it runs over the edge of the cited lines
    return f"the quote is on lines {where[0]}-{where[1]}, not on the cited lines"


def _difference(conn: sqlite3.Connection, reason: dict) -> dict:
    """The source place and value behind a reason of ``check`` that shows a difference."""
    found: dict = {"text": verdicts.one_line(str(reason.get("text", "")), MAX_SHOWN_REASON)}
    ident = reason.get("finding_id")
    row = conn.execute("SELECT detail_json FROM finding WHERE finding_id = ?", (ident,)).fetchone() if ident else None
    if row is None:
        return found
    detail = json.loads(row["detail_json"])
    page = (detail.get("left") or {}).get("raw")
    if page:
        found["page_value"] = verdicts.show_value(page)
    at = detail.get("latest_at") or detail.get("right_at") or {}
    if at.get("path") and at.get("line"):
        found["path"] = verdicts.show_path(conn, at.get("root", ""), at["path"])
        found["line"] = at["line"]
        found["place"] = [at.get("root_id"), at["path"]]
        found["kind"] = "declared" if detail.get("basis") == "declared" else "probable"
        raw = (detail.get("right") or {}).get("raw")
        if raw:
            found["value"] = verdicts.show_value(raw)
    return found


# --------------------------------------------------------------------------- does the value stand there

def _flat(text: str) -> str:
    return " ".join(text.split()).casefold()


def _one_value(value: str) -> atoms.Atom | None:
    """The value as one typed value, or None when it is words or several values."""
    found = atoms.extract(value)
    if len(found) != 1:
        return None
    rest = value[: found[0].start] + value[found[0].end:]
    return compare.in_common_unit(value, found[0]) if not rest.strip(" .,;:`*'\"()") else None


def _literal(value: str, text: str) -> bool:
    """The value as written, ignoring case and runs of blanks, and not as part of a longer number or word."""
    wanted = _flat(value)
    if not wanted:
        return False
    before = r"(?<![\w])(?<!\d[.,])" if wanted[0].isalnum() else ""
    after = r"(?!\d)(?![.,]\d)" if wanted[-1].isdigit() else r"(?!\w)" if wanted[-1].isalnum() else ""
    return re.search(before + re.escape(wanted) + after, _flat(text)) is not None


def _states(value: str, other: str) -> bool:
    """Whether a written value states another one; words beside it are passed over."""
    one, two = _atom_of(value), _atom_of(other)
    if one is None or two is None:
        return _flat(value) == _flat(other)
    if atoms.same_value(one, two):
        return True
    bare = "" in (one.unit, two.unit) and "number" in (one.type, two.type)
    return bare and _digits(one.raw) == _digits(two.raw) != ""


def _atom_of(text: str) -> atoms.Atom | None:
    """The one typed value in a text, words beside it passed over; None for none or several."""
    found = [atom for atom in atoms.extract(text) if atom.type not in compare.MARKER_TYPES and atom.type != "identifier"]
    return compare.in_common_unit(text, found[0]) if len(found) == 1 else None


def _digits(raw: str) -> str:
    found = re.search(r"\d[\d,.]*", raw)
    return found[0].rstrip(".,").replace(",", "") if found else ""


#: Where a value of several parts is split; "1,400" and "1,5 GB" stay whole.
_SPLIT = re.compile(r"\s*(?:;|(?<!\d),|,(?!\d)|\band\b)\s*", re.IGNORECASE)


def _parts_of(value: str) -> list[str]:
    return [part.strip() for part in _SPLIT.split(value) if part.strip()] or [value]


def _value_line(text: str, value: str, start: int, end: int) -> int | None:
    """The line (from 0) between two offsets of ``text`` that states the value, or None.

    A typed value ("30 s") also matches another writing of it ("30000 ms", "timeout_ms: 30000"),
    read by the same rules as the scan uses. Anything else must stand there as written.
    """
    first = text.count("\n", 0, start)
    wanted = _one_value(value)
    if wanted is not None:
        for found in atoms.extract(text):
            if start <= found.start < end and atoms.same_value(wanted, compare.in_common_unit(text, found)):
                return text.count("\n", 0, found.start)
    lines = text[start:end].split("\n")
    for number, line in enumerate(lines):
        if _literal(value, line):
            return first + number
    return first if _literal(value, text[start:end]) else None


# --------------------------------------------------------------------------- every part of the value

_ENDPOINT = re.compile(r"(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+(/\S*?)[.]?", re.IGNORECASE)
#: Units of atoms that only name what is counted.
_COUNTED = ("", "retry", "replica", "request", "time")


def _check_value(reading: "_Reading", value: str, found: list[dict]) -> tuple[list[str], list[str]]:
    """(the parts of the value that no cited place states, how the others were found where that needs saying).

    The whole value is looked for first. Failing that, it is split at commas, semicolons and "and",
    and every part has to stand in at least one cited place. Each place that states one is marked.
    """
    parts = [value]
    if not any(_holds(reading, value, place) is not None for place in found):
        parts = _parts_of(value)
    absent, notes = [], []
    for part in parts:
        answers = [(place, note) for place in found if (note := _holds(reading, part, place)) is not None]
        if not answers:
            answers = [(place, note) for place, note in _words_and_value(reading, part, found)]
        if not answers:
            said = reading.said_of_a_page(part, found)
            if said:
                notes.append(said)
            else:
                absent.append(part)
            continue
        for place, _ in answers:
            span = place["span"]
            line = _value_line(span.text, part, span.start, span.end)
            if line is None:
                atom = _atom_of(part)
                line = None if atom is None else _value_line(span.text, atom.raw, span.start, span.end)
            if line is not None:
                place.setdefault("holding", line)
        place, note = min(answers, key=lambda answer: bool(answer[1]))     # a plain finding says nothing
        if note:
            notes.append(f"{place['path']} {place['lines']}: {note}")
    return absent, notes


def _holds(reading: "_Reading", part: str, place: dict) -> str | None:
    """None when the place does not state the part; else what has to be said about how it does ('' for plain)."""
    span = place["span"]
    if _value_line(span.text, part, span.start, span.end) is not None:
        return ""
    if _states_endpoint(part, span):
        return ""
    for line, kind, shown, atom in reading.facts(place):
        if _equals(part, shown, atom):
            return f"the layer read line {line} as {shown} ({kind})"
    if reading.belongs(part, place):
        return f"'{part}' is the service this file belongs to"
    return _bare_number(reading, part, place)


def _equals(part: str, shown: str, fact: atoms.Atom | None) -> bool:
    """Whether a part of the claim is a fact as ``kb_facts`` shows it."""
    if _flat(part) == _flat(shown):
        return True
    wanted, held = _one_value(part), fact or _one_value(shown)
    if wanted is None or held is None:
        return False
    if atoms.same_value(wanted, held):
        return True
    if wanted.type == held.type == "number" and wanted.unit in _COUNTED:
        counted = held.unit in _COUNTED or (wanted.unit == "request" and held.unit.startswith("request/"))
        return counted and wanted.norm == held.norm
    return False


def _states_endpoint(part: str, span: "_Span") -> bool:
    """"POST /v2/quotes" against ``post("/v2/quotes")``, ``MapPost(...)`` or a path with ``post:`` below it."""
    asked = _ENDPOINT.fullmatch(part.strip(" `'\""))
    if not asked:
        return False
    method, path = asked[1], asked[2]
    wanted = re.compile(rf"(?<![\w/{{}}-]){re.escape(path)}(?![\w/{{}}-])")
    verb = re.compile(rf"(?<![a-z])(?:map|http)?{method}(?:mapping)?\s*[(\"':\]]", re.IGNORECASE)
    lines = span.segment.split("\n")
    for number, line in enumerate(lines):
        if not wanted.search(line):
            continue
        for below, other in enumerate(lines[number:]):
            if below and re.match(r"\s*[\"']?/", other):     # the next path of a description
                break
            if verb.search(other):
                return True
    return False


def _bare_number(reading: "_Reading", part: str, place: dict) -> str | None:
    """The claimed number stands on a line of which the layer read nothing, and the line gives it no unit."""
    wanted = _one_value(part)
    if wanted is None or not (wanted.unit or wanted.type != "number"):
        return None
    span, number = place["span"], _digits(wanted.raw)
    read = {line for line, *_ in reading.facts(place)}
    for atom in atoms.extract(span.text):
        if span.start <= atom.start < span.end and atom.type == "number" and not atom.unit and atom.norm == number \
                and span.text.count("\n", 0, atom.start) + 1 not in read:
            return "the number stands there; its unit is not written on the line"
    return None


def _words_and_value(reading: "_Reading", part: str, found: list[dict]) -> list[tuple[dict, str]]:
    """A part such as "site 5 MiB" or "quillfin 6": the value in it, in a place of the service it names."""
    atom = _atom_of(part)
    if atom is None or atom.raw.strip() == part.strip():
        return []
    words = part.replace(atom.raw, " ")
    services = reading.named(words)
    places = [p for p in found if services and reading.services_of(p) & services] or found
    answers = []
    for place in places:
        note = _holds(reading, atom.raw, place)
        if note is not None:
            answers.append((place, note or f"'{atom.raw}' stands there; the words beside it in '{part}' were not checked"))
    return answers


class _Reading:
    """What the layer read in the sources, for the lines a conclusion cites. Loaded when first needed."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self._sheet: Any = None
        self._facts: dict[tuple, list[tuple[int, str, str, int, atoms.Atom | None]]] | None = None

    def sheet(self) -> Any:
        from kblayer import facts

        if self._sheet is None and facts.has_map(self.conn):
            self._sheet = facts.Sheet(self.conn)
        return self._sheet

    def _all(self) -> dict:
        from kblayer import conformance, facts

        if self._facts is None:
            self._facts = {}
            sheet = self.sheet()
            kinds = ("owner", *facts._VALUES, "port", "calls", "endpoints", "setting")
            for service in sorted(set(sheet.known.group.values())) if sheet else ():
                for kind in kinds:
                    for fact in sheet.facts_of(service, kind):
                        atom = None
                        if kind in facts._VALUES:
                            try:
                                atom = conformance._fact_atom(facts._VALUES[kind], fact)
                            except ValueError:
                                pass
                        self._facts.setdefault((fact.root_id, fact.path), []).append(
                            (fact.line, kind, sheet._value(kind, fact)[0], service, atom))
        return self._facts

    def facts(self, place: dict) -> list[tuple[int, str, str, atoms.Atom | None]]:
        """(line, kind, value as shown, typed value) of the facts on the cited lines."""
        return [(line, kind, shown, atom) for line, kind, shown, _, atom in self._all().get(tuple(place["place"]), ())
                if place["first"] <= line <= place["last"]]

    def named(self, words: str) -> set[int]:
        sheet = self.sheet()
        return {name.service for name in sheet.known.names.find(words)} if sheet else set()

    def services_of(self, place: dict) -> set[int]:
        """The services that a cited file or the facts on its cited lines belong to."""
        sheet = self.sheet()
        if not sheet:
            return set()
        key = tuple(place["place"])
        found = {service for line, _, _, service, _ in self._all().get(key, ()) if place["first"] <= line <= place["last"]}
        return found | {service for service in set(sheet.known.group.values())
                        if key in sheet.own_files(service) or key in sheet.own_pages(service)}

    def belongs(self, part: str, place: dict) -> bool:
        """The part is nothing but the name of a service, and the cited file is that service's."""
        sheet = self.sheet()
        service = sheet.known.names.exactly(part.strip(" `'\"")) if sheet else None
        return service is not None and service in self.services_of(place)

    def said_of_a_page(self, part: str, found: list[dict]) -> str:
        """"the page says 60 s" beside a cited source line: a page does differ from that line with this value."""
        atom = _atom_of(part)
        if atom is None or atom.raw.strip() == part.strip():
            return ""
        rows = self.conn.execute(
            "SELECT detail_json FROM finding WHERE type IN ('value_differs', 'stale') AND display = 1 AND scan_id = ?",
            (store.latest_scan_id(self.conn),))
        for (text,) in rows:
            detail = json.loads(text)
            at, page = detail.get("right_at") or {}, (detail.get("left") or {}).get("raw")
            if page and _states(part, page) and any(
                    place["place"] == [at.get("root_id"), at.get("path")] and place["first"] <= at.get("line", 0) <= place["last"]
                    for place in found):
                return f"'{part}': a page that differs from the cited line says so"
        return ""


# --------------------------------------------------------------------------- what was served before

class _Served:
    """The earlier calls of this session that showed something of a file, under either of its ids."""

    def __init__(self, conn: sqlite3.Connection, trace_conn: sqlite3.Connection, session_id: str, question: str) -> None:
        asked = trace.row_query("kb_conclude", {"question": question})
        _, rows, self.hooked = trace.session_rows(trace_conn, session_id, ("kb_conclude", asked))
        self.files: dict[tuple[int, str], list[tuple[int, int]]] = {}
        located: dict[str, Any] = {}
        for number, row in enumerate(rows, 1):
            if row["outcome"] != "ok" or row["tool"] in SHOWS_NOTHING:
                continue
            passages = json.loads(row["passages_json"])
            for path in json.loads(row["paths_json"]):
                if path not in located or located[path] == "ambiguous":
                    located[path] = coverage._locate(conn, path, passages)
                    if located[path] == "not_in_scan":      # a path written with the root's name in front
                        target = api._resolve(conn, path)
                        if not (target.problem or target.is_folder):
                            located[path] = target.root_id, target.path
                place = located[path]
                if not isinstance(place, str):
                    calls = self.files.setdefault(place, [])
                    if (number, row["seq"]) not in calls:
                        calls.append((number, row["seq"]))

    def calls(self, root_id: int, path: str) -> list[tuple[int, int]]:
        """(number within the session, row) of the calls that served this file."""
        return self.files.get((root_id, path), [])
