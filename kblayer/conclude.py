"""What an agent concluded, checked by fixed rules against the places it cites.

``kb_conclude`` and ``kblayer conclude`` come here through ``api.conclude``. No model is called.
For each conclusion: does every cited place exist in the last scan, is the quote on those lines,
does the value stand on them, was the file served to the agent earlier in this session, and does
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
    checked = [_conclusion(conn, served, number, given)
               for number, given in enumerate(arguments["conclusions"], 1)]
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

def _conclusion(conn: sqlite3.Connection, served: "_Served", number: int, given: dict) -> dict:
    value = given.get("value")
    places = [_place(conn, served, item, value) for item in given.get("evidence") or []]
    entry: dict = {"n": number, "claim": _clean(given["claim"]), "evidence": places}
    if value is not None:
        entry["value"] = _clean(value)
    reasons: list[str] = []
    sources: list[dict] = []

    missing = [p for p in places if not p["found"]]
    reasons += [f"{p['path']} {p['lines']}: {p['problem']}" for p in missing]
    found = [p for p in places if p["found"]]
    holding = [p for p in found if p.get("value_found")]

    # A difference does not count against a claim that already states the source's value and cites a clean place for it.
    differing = [p for p in found if p["differences"]]
    clean = [p for p in holding if not p["differences"]]
    against: list[dict] = []
    for place in differing:
        for difference in place["differences"]:
            if value is not None and clean and difference.get("value") and _states(value, difference["value"]):
                reasons.append(f"{place['path']} {place['lines']} differs from its source; your value is the source's")
                continue
            if value is not None and place.get("value_found") and _about_another_value(value, difference):
                reasons.append(f"{place['path']} {place['lines']} also differs from its source about another value: "
                               f"{difference['text']}")
                continue
            against.append(difference)
            reasons.append(f"{place['path']} {place['lines']}: {difference['text']}")
            if difference.get("path") and difference not in sources:
                sources.append({k: difference[k] for k in ("path", "line", "value", "kind") if difference.get(k)})

    if not places:
        support = NO_EVIDENCE
        reasons.append("no file and lines were cited")
    elif missing:
        support = NOT_FOUND
    elif against:
        support = DIFFERS
    elif value is not None and not holding:
        support = VALUE_MISSING
        reasons.append("the value does not stand on the cited lines")
        reasons += [f"{p['path']} {p['lines']} reads: {p['excerpt']}" for p in found if p.get("excerpt")][:2]
    else:
        support = SUPPORTED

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

def _place(conn: sqlite3.Connection, served: "_Served", item: dict, value: str | None) -> dict:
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
    place["found"] = True

    if api._read_current(conn, target).state == "changed":
        place["notes"].append("the file changed since the scan; the scanned text was checked")
    if value is not None:
        holding = _value_line(text, value, start, start + len(segment))
        place["value_found"] = holding is not None
    else:
        holding = None
    shown = held[holding] if holding is not None else segment
    place["excerpt"] = verdicts.one_line(redact.redact(shown, "code", target.path).text, MAX_EXCERPT)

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
    """Whether two written values are the same value."""
    one, two = _one_value(value), _one_value(other)
    if one is not None and two is not None:
        return atoms.same_value(one, two)
    return _flat(value) == _flat(other)


def _about_another_value(value: str, difference: dict) -> bool:
    """True only when the claim's value and the differing value of the page are of different types, such as a count
    and a time limit. In every doubt the difference counts against the claim."""
    one, page = _one_value(value), _one_value(difference.get("page_value", ""))
    return one is not None and page is not None and (one.type, one.unit) != (page.type, page.unit)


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
