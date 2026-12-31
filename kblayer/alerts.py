"""Alerts for people: what is not right in the scanned files, and what an agent was shown of it.

``collect`` turns the findings of the latest scan into alerts, ``render`` writes them as Markdown,
HTML, JSON or SARIF, and ``session_summary`` says what reached an agent in one session.

Nothing here decides whether something is a problem: findings come from the detectors, the reason
text from ``verdicts`` and both passages from ``api.evidence``. A list of alerts never means that
the other files are right, so every result carries the coverage of the scan and says so.

Text from scanned files is data, and an agent may read these outputs too. ``render`` first makes
every string neutral (see "copied text" in ``verdicts``) and then escapes it for the format: HTML
entities, fenced blocks and code spans in Markdown, plain strings in JSON and SARIF, percent
encoding in a SARIF address. No line of an output begins with copied text. ``collect`` keeps paths
as they are, so that its places can be looked up.
"""

from __future__ import annotations

import copy
import html
import json
import re
import sqlite3
from typing import Any, Callable
from urllib.parse import quote

from kblayer import account, __version__, coverage, scan, store, verdicts

SILENCE = "Files without an alert are unverified, not approved."

ALERT_TYPES = ("stale", "value_differs", "contested", "unverifiable")
SEVERITIES = ("high", "medium", "low")
_SEVERITY = {"stale": "high", "value_differs": "high", "contested": "medium", "unverifiable": "low"}
_TITLE = {
    "stale": "Older version of its {source}",
    "value_differs": "Differs from its {source}",
    "contested": "Two passages disagree",
    "unverifiable": "Declared derived, but no source was captured",
}

#: How many files that were not captured a result lists; all of them are counted.
MAX_NOT_CAPTURED = 200
#: How many alerts the pages for people show in full; JSON and SARIF hold all of them.
MAX_SHOWN_ALERTS = 300
#: A comment on a GitHub pull request holds 65,536 characters.
MARKDOWN_CAP = 60_000
#: How many problem files the session summary names.
MAX_LISTED_PROBLEMS = 5
#: How many files without a served status the session summary looks up.
MAX_LOOKUPS = 100

SNAPSHOT_TABLES = """
-- The alerts that stood after a scan. The finding table holds only the latest scan, so without
-- this a later run cannot tell which alerts are new.
CREATE TABLE IF NOT EXISTS alerts_snapshot (
    scan_id    INTEGER NOT NULL,
    finding_id TEXT NOT NULL,          -- '' marks that the snapshot was taken, also when empty
    PRIMARY KEY (scan_id, finding_id)
);
"""


# --------------------------------------------------------------------------- which alerts are new

def ensure_schema(conn: sqlite3.Connection) -> None:
    """Create this module's own table in the index."""
    conn.executescript(SNAPSHOT_TABLES)


def remember(conn: sqlite3.Connection) -> int:
    """Record the alerts of the latest scan, so that later runs can tell which are new. Commits."""
    scan_id = store.latest_scan_id(conn)
    if scan_id is None or not _comparison_ran(conn, scan_id):
        return 0
    ensure_schema(conn)
    found = [row["finding_id"] for row in _findings(conn, scan_id)]
    conn.execute("DELETE FROM alerts_snapshot WHERE scan_id = ?", (scan_id,))
    conn.executemany("INSERT INTO alerts_snapshot VALUES (?, ?)",
                     [(scan_id, finding_id) for finding_id in ["", *found]])
    conn.commit()
    return len(found)


def _comparison_ran(conn: sqlite3.Connection, scan_id: int) -> bool:
    row = conn.execute(
        "SELECT value FROM meta WHERE key = ?", (verdicts.COMPARED_SCAN_KEY,)).fetchone()
    return row is not None and row["value"] == str(scan_id)


def _findings(conn: sqlite3.Connection, scan_id: int) -> list[sqlite3.Row]:
    marks = ", ".join("?" for _ in ALERT_TYPES)
    return conn.execute(
        f"SELECT * FROM finding WHERE scan_id = ? AND display = 1 AND type IN ({marks}) "
        "ORDER BY finding_id", (scan_id, *ALERT_TYPES)).fetchall()


def _novelty(conn: sqlite3.Connection, since: int) -> tuple[Callable[[sqlite3.Row], bool], str]:
    """A test for "new since that scan", and a sentence saying what it rests on."""
    known = conn.execute("SELECT 1 FROM scan WHERE scan_id = ? AND finished_at IS NOT NULL",
                         (since,)).fetchone()
    if known is None:
        raise ValueError(f"there is no finished scan {since} to compare with")
    has_table = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'alerts_snapshot'").fetchone()
    earlier = {row[0] for row in conn.execute(
        "SELECT finding_id FROM alerts_snapshot WHERE scan_id = ?", (since,))} if has_table else set()
    if earlier:
        return (lambda row: row["finding_id"] not in earlier,
                f"Compared with the alerts recorded after scan {since}.")

    def text_is_new(row: sqlite3.Row) -> bool:
        sides = [h for h in (row["left_hash"], row["right_hash"]) if h]
        return any(not verdicts.in_latest_scan(conn, since, side) for side in sides)

    return text_is_new, (
        f"No alerts were recorded after scan {since}. An alert counts as new when one of its "
        "passages was not in that scan; one caused only by a changed declaration or a removed "
        "source is missed.")


# --------------------------------------------------------------------------- collecting

def _coverage(conn: sqlite3.Connection, scan_id: int) -> dict:
    """The ledger of the scan in numbers, and the files that were not captured."""
    from kblayer import readings

    scan = conn.execute("SELECT * FROM scan WHERE scan_id = ?", (scan_id,)).fetchone()
    by_state = {row[0]: row[1] for row in conn.execute(
        "SELECT state, COUNT(*) FROM item WHERE scan_id = ? GROUP BY state ORDER BY state", (scan_id,))}
    entries = sum(by_state.values())
    captured = by_state.get("captured", 0)
    left_out = conn.execute(
        "SELECT r.label AS root, i.path, i.state, i.reason FROM item i JOIN root r USING (root_id) "
        "WHERE i.scan_id = ? AND i.state <> 'captured' ORDER BY r.label, i.path LIMIT ?",
        (scan_id, MAX_NOT_CAPTURED)).fetchall()
    return {
        "scan_id": scan_id, "scanned_at": scan["finished_at"], "entries": entries,
        "by_state": by_state, "captured": captured, "not_captured": entries - captured,
        "not_captured_files": [
            {"root": row["root"], "path": row["path"], "state": row["state"],
             "reason": verdicts.one_line(row["reason"], 200)} for row in left_out],
        "not_captured_not_listed": entries - captured - len(left_out),
        "comparison_ran": _comparison_ran(conn, scan_id),
        **({"assisted_reading": {**found, "sentence": readings.sentence(conn)}}
           if (found := readings.summary(conn)) else {}),
    }


def _severity(kind: str, probable: bool) -> str:
    """The severity of an alert; one that rests on an inferred link is one level lower."""
    level = SEVERITIES.index(_SEVERITY[kind]) + int(probable)
    return SEVERITIES[min(level, len(SEVERITIES) - 1)]


def _reason(conn: sqlite3.Connection, scan_id: int, row: sqlite3.Row, at: dict) -> dict:
    """The reason an agent is given for this finding when it reads the left passage."""
    places = verdicts.places_of(conn, scan_id, row["left_hash"])
    here = [p for p in places if (p.root_id, p.path) == (at.get("root_id"), at.get("path"))]
    for place in here or places[:1]:
        for reason in verdicts.for_place(conn, row["left_hash"], place)["reasons"]:
            if reason["finding_id"] == row["finding_id"]:
                return reason
    return {"verdict": "", "text": "No reason text is available for this finding"}


def _place(side: dict | None, at: dict) -> dict | None:
    """One side of ``api.evidence`` with the fields an alert shows."""
    if not side:
        return None
    names = ("root", "path", "line", "lines", "heading", "value", "label", "text", "text_truncated",
             "text_starts_at_char", "same_text_in_other_places")
    place = {"root_id": at.get("root_id"), **{name: side[name] for name in names if name in side}}
    return {**place, "root": at.get("root", ""), "path": at.get("path", "")}


def _alert(conn: sqlite3.Connection, scan_id: int, row: sqlite3.Row) -> dict:
    from kblayer import api

    detail = json.loads(row["detail_json"])
    probable = detail.get("basis") == "inferred"
    source = "probable source" if probable else "declared source"
    title = _TITLE[row["type"]].format(source=source)
    evidence = api.evidence(conn, row["finding_id"])
    if row["type"] == "contested" and probable:
        title += " (probable link)"
    elif evidence.get("revision"):
        title = f"Superseded by a {'probable ' if probable else ''}later version"
    reason = _reason(conn, scan_id, row, detail.get("left_at") or {})
    return {
        "finding_id": row["finding_id"], "type": row["type"],
        "severity": _severity(row["type"], probable), "probable": probable, "title": title,
        "verdict": reason["verdict"], "reason": reason["text"], "detector": row["detector"],
        "left": _place(evidence.get("left"), detail.get("left_at") or {}),
        "right": _place(evidence.get("right"), detail.get("right_at") or {}),
        "relation": evidence.get("relation", ""), "spans": evidence.get("spans") or [], "is_new": None,
    }


def _order(alert: dict) -> tuple:
    left = alert["left"] or {}
    return (SEVERITIES.index(alert["severity"]), left.get("root", ""), left.get("path", ""),
            left.get("line") or 0, alert["finding_id"])


def collect(conn: sqlite3.Connection, *, since_scan: int | None = None) -> dict:
    """Every shown problem of the latest scan, with the coverage of that scan.

    Raises ``ValueError`` when nothing was scanned or ``since_scan`` is not a finished scan.
    """
    scan_id = store.latest_scan_id(conn)
    if scan_id is None:
        raise ValueError("no finished scan exists; run 'scan' first")
    is_new, basis = _novelty(conn, since_scan) if since_scan is not None else (None, "")
    alerts = []
    for row in _findings(conn, scan_id):
        alert = _alert(conn, scan_id, row)
        alert["is_new"] = is_new(row) if is_new else None
        alerts.append(alert)
    alerts.sort(key=_order)

    summary = _coverage(conn, scan_id)
    warnings = []
    withheld = scan.withheld(conn, scan_id)
    if withheld["values"] or withheld["not_searched"]:
        warnings.append(scan.withheld_sentence(conn, scan_id))
    if not summary["comparison_ran"]:
        warnings.append("The comparison step has not run for the latest scan, so this list says "
                        "nothing about its files.")
    missing = conn.execute("SELECT COUNT(*) FROM finding WHERE scan_id = ? AND display = 1 "
                           "AND type = 'value_missing'", (scan_id,)).fetchone()[0]
    hidden = conn.execute(
        "SELECT COUNT(*) FROM finding WHERE scan_id = ? AND display = 0", (scan_id,)).fetchone()[0]
    if counted := account.totals(conn):
        if counted["to_check"] or counted["not_checked"]:
            warnings.append(f"{counted['text']}. List the open ones: kblayer unchecked.")
    return {
        "scan_id": scan_id, "since_scan": since_scan, "new_means": basis,
        "alerts": alerts, "total": len(alerts),
        "by_severity": {level: sum(a["severity"] == level for a in alerts) for level in SEVERITIES},
        "new": sum(bool(a["is_new"]) for a in alerts) if is_new else None,
        "values_without_match_in_source": missing, "hidden_findings": hidden,
        **({"statements": counted["text"]} if (counted := account.totals(conn)) else {}),
        "coverage": summary, "notice": SILENCE, "data_notice": verdicts.QUOTED_NOTICE, "warnings": warnings,
        "roots": [{"root_id": row["root_id"], "root": row["label"], "path": row["path"]}
                  for row in conn.execute("SELECT * FROM root ORDER BY root_id")],
    }


# --------------------------------------------------------------------------- shared wording

def _headline(collected: dict) -> str:
    counts = ", ".join(f"{n} {level}" for level, n in collected["by_severity"].items() if n)
    total = collected["total"]
    text = "No alerts" if not total else f"{total} alert{'s' if total > 1 else ''}: {counts}"
    if collected["new"] is not None:
        text += f"; {collected['new']} new since scan {collected['since_scan']}"
    return text + "."


def _coverage_line(summary: dict) -> str:
    text = (f"Scan {summary['scan_id']}, finished {summary['scanned_at']}: {summary['captured']} of "
            f"{summary['entries']} entries captured.")
    left_out = [f"{state.replace('_', ' ')} {number}" for state, number in summary["by_state"].items()
                if state != "captured"]
    text += f" Not captured: {', '.join(left_out)}." if left_out else ""
    reading = summary.get("assisted_reading")
    return f"{text} {reading['sentence']}" if reading else text


def _other_findings_line(collected: dict) -> str:
    parts = []
    if collected["values_without_match_in_source"]:
        parts.append(f"{collected['values_without_match_in_source']} values without a match in their "
                     "source are not listed as alerts")
    if collected["hidden_findings"]:
        parts.append(f"{collected['hidden_findings']} doubtful findings are recorded but not listed")
    return "; ".join(parts) + "." if parts else ""


def _location(place: dict) -> str:
    line = f":{place['line']}" if place.get("line") else ""
    return f"{place.get('root', '')}/{place.get('path', '')}{line}"


def _span_lines(alert: dict) -> list[tuple[str, str]]:
    """The differing spans as (here, there) texts; an empty side is named."""
    return [(span["left"] or "(nothing)", span["right"] or "(nothing)") for span in alert["spans"]]


# --------------------------------------------------------------------------- Markdown

def _code(text: str) -> str:
    """Text as a Markdown code span, in which mentions, links and HTML have no effect."""
    flat = verdicts.one_line(text, 2_000)
    fence = "`" * (max(map(len, re.findall("`+", flat)), default=0) + 1)
    return f"{fence} {flat} {fence}" if "`" in flat else f"`{flat or ' '}`"


def _block(text: str) -> str:
    """Copied text as a fenced block. Each line gets a bar, so that none begins with copied text."""
    text = verdicts.neutral(text).rstrip()      # leaves no run of three backticks
    return "```text\n" + "\n".join(f"| {line}" for line in text.split("\n")) + "\n```"


def _markdown_alert(number: int, alert: dict) -> str:
    left = alert["left"] or {}
    new = " (new)" if alert["is_new"] else ""
    lines = [f"### {number}. {alert['severity'].capitalize()}: {alert['title']}{new}", "",
             f"- Where: {_code(_location(left))}", f"- Reason: {_code(alert['reason'])}"]
    if alert["right"]:
        lines.append(f"- Other side: {_code(_location(alert['right']))}")
    for here, there in _span_lines(alert)[:10]:
        lines.append(f"- Differs: {_code(here)} here; {_code(there)} there")
    lines += [f"- Finding: {_code(alert['finding_id'][:16])}", ""]
    passages = [(name, side) for name, side in (("Here", left), ("Other side", alert["right"]))
                if side and side.get("text")]
    if passages:
        lines += ["<details><summary>Both passages</summary>", ""]
        for name, side in passages:
            shortened = " (shortened)" if side.get("text_truncated") else ""
            lines += [f"{name}, {_code(_location(side))}{shortened}:", "", _block(side["text"]), ""]
        lines += ["</details>", ""]
    return "\n".join(lines)


def _render_markdown(collected: dict) -> str:
    head = ["## Knowledge base alerts", "", f"**{_headline(collected)}** {SILENCE}", "",
            collected["data_notice"], ""]
    head += [f"**Warning:** {warning}\n" for warning in collected["warnings"]]
    head.append(_coverage_line(collected["coverage"]))
    for extra in (_other_findings_line(collected), collected["new_means"]):
        if extra:
            head += ["", extra]
    text = "\n".join(head) + "\n\n"
    for number, alert in enumerate(collected["alerts"], start=1):
        part = _markdown_alert(number, alert)
        if len(text) + len(part) > MARKDOWN_CAP or number > MAX_SHOWN_ALERTS:
            left = collected["total"] - number + 1
            return text + f"**{left} more alerts are not shown here.** The JSON format lists all.\n"
        text += part + "\n"
    return text


# --------------------------------------------------------------------------- HTML

_STYLE = """
:root { color-scheme: light dark; --line: #8886; --soft: #8881; --mark: #f5c04266; }
body { font: 16px/1.5 system-ui, sans-serif; max-width: 72rem; margin: 2rem auto; padding: 0 1rem; }
h1 { font-size: 1.6rem; } h2 { margin-top: 2.5rem; } h3 { font-size: 1.05rem; margin: 0 0 .5rem; }
section.alert { border: 1px solid var(--line); border-left-width: 6px; border-radius: 6px;
  padding: 1rem; margin: 1rem 0; }
.high { border-left-color: #c62828 !important; } .medium { border-left-color: #d98200 !important; }
.low { border-left-color: #607d8b !important; }
.sides { display: grid; grid-template-columns: repeat(auto-fit, minmax(20rem, 1fr)); gap: 1rem; }
.sides > div { min-width: 0; }
pre { background: var(--soft); padding: .75rem; border-radius: 4px; white-space: pre-wrap;
  overflow-wrap: anywhere; margin: .25rem 0; }
mark { background: var(--mark); color: inherit; outline: 1px solid #d98200; }
code { overflow-wrap: anywhere; } table { border-collapse: collapse; }
td, th { border: 1px solid var(--line); padding: .25rem .6rem; text-align: left; vertical-align: top; }
.notice { border: 1px solid var(--line); background: var(--soft); padding: .75rem 1rem; }
""".strip()


def _text(value: Any) -> str:
    """Copied text for HTML. Line breaks become references: no line of the file begins with it."""
    return html.escape(verdicts.neutral(str(value)), quote=True).replace("\n", "&#10;")


def _marked(side: dict) -> str:
    """The passage with its value marked, when the value stands there exactly once."""
    text, value = side.get("text", ""), side.get("value", "")
    if value and text.count(value) == 1:
        before, after = text.split(value)
        return f"{_text(before)}<mark>{_text(value)}</mark>{_text(after)}"
    return _text(text)


def _html_side(name: str, side: dict | None) -> str:
    if not side:
        return f"<div><strong>{name}</strong><p>No passage was captured.</p></div>"
    heading = f"<div>Section: {_text(side['heading'])}</div>" if side.get("heading") else ""
    value = f"<div>Value: <code>{_text(side['value'])}</code></div>" if side.get("value") else ""
    note = "<div>The passage is shortened.</div>" if side.get("text_truncated") else ""
    return (f"<div><strong>{name}</strong><div><code>{_text(_location(side))}</code></div>"
            f"{heading}{value}<pre>{_marked(side)}</pre>{note}</div>")


def _html_alert(number: int, alert: dict) -> str:
    new = " (new)" if alert["is_new"] else ""
    spans = "".join(f"<li><code>{_text(here)}</code> here; <code>{_text(there)}</code> there</li>"
                    for here, there in _span_lines(alert)[:20])
    return (f"<section class=\"alert {alert['severity']}\">"
            f"<h3>{number}. {alert['severity'].capitalize()}: {_text(alert['title'])}{new}</h3>"
            f"<p>{_text(alert['reason'])}</p>" + (f"<ul>{spans}</ul>" if spans else "")
            + f"<div class=\"sides\">{_html_side('Here', alert['left'])}"
            f"{_html_side('Other side', alert['right'])}</div>"
            f"<p>Finding <code>{_text(alert['finding_id'])}</code></p></section>")


def _table(headers: list[str], rows: list[list[Any]]) -> str:
    head = "".join(f"<th>{_text(name)}</th>" for name in headers)
    body = "".join("<tr>" + "".join(f"<td>{_text(cell)}</td>" for cell in row) + "</tr>" for row in rows)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def _html_coverage(summary: dict) -> str:
    states = _table(["State", "Entries"],
                    [[state.replace("_", " "), number] for state, number in summary["by_state"].items()])
    files = summary["not_captured_files"]
    if not files:
        return states
    omitted = summary["not_captured_not_listed"]
    more = f"<p>{omitted} more are not listed.</p>" if omitted else ""
    listed = _table(["Root", "Path", "State", "Reason"],
                    [[f["root"], f["path"], f["state"].replace("_", " "), f["reason"]] for f in files])
    return f"{states}<details><summary>Entries that were not captured</summary>{listed}{more}</details>"


def _position(member: dict) -> str:
    """Where a member stands in its family. ``is_latest`` is None when the order is not known."""
    if member.get("is_latest") is None:
        return "order not known"
    return "latest" if member["is_latest"] else "superseded"


def _html_versions(versions: dict) -> str:
    if not versions["available"]:
        return "<p>Version families are not available in this build.</p>"
    if not versions["families"]:
        return "<p>No document has a version or date that relates it to another document.</p>"
    rows = [[m["root"], m["path"], m["version"], m["basis"], _position(m)]
            for family in versions["families"] for m in family]
    return _table(["Root", "Path", "Version or date", "Basis", "State"], rows) + (
        f"<p>{versions['not_listed']} more families are not listed.</p>" if versions["not_listed"] else "")


def _render_html(collected: dict) -> str:
    shown = collected["alerts"][:MAX_SHOWN_ALERTS]
    parts = [f"<h1>Knowledge base alerts</h1><p><strong>{_text(_headline(collected))}</strong></p>",
             f"<p class=\"notice\">{SILENCE} {_text(collected['data_notice'])}</p>"]
    parts += [f"<p class=\"notice\"><strong>Warning:</strong> {_text(w)}</p>" for w in collected["warnings"]]
    parts.append(f"<h2>Coverage</h2><p>{_text(_coverage_line(collected['coverage']))}</p>")
    parts.append(_html_coverage(collected["coverage"]))
    parts.append("<h2>Alerts</h2>")
    parts += [f"<p>{_text(line)}</p>"
              for line in (_other_findings_line(collected), collected["new_means"]) if line]
    parts += [_html_alert(number, alert) for number, alert in enumerate(shown, start=1)]
    if not shown:
        parts.append("<p>No alerts.</p>")
    if collected["total"] > len(shown):
        parts.append(f"<p><strong>{collected['total'] - len(shown)} more alerts are not shown "
                     "here.</strong> The JSON format lists all.</p>")
    report = collected.get("report")
    if report:
        parts.append(f"<h2>Versions</h2>{_html_versions(report['versions'])}")
        counts = _table(["Kind", "Count"], [[k, n] for k, n in report["map"].items()])
        parts.append(f"<h2>System map</h2>{counts}")
    return ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta http-equiv=\"Content-Security-Policy\" "
            "content=\"default-src 'none'; style-src 'unsafe-inline'\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            f"<title>Knowledge base alerts</title><style>\n{_STYLE}\n</style></head>\n<body>\n"
            + "\n".join(parts) + "\n</body></html>\n")


# --------------------------------------------------------------------------- SARIF

SARIF_SCHEMA = "https://docs.oasis-open.org/sarif/sarif/v2.1.0/errata01/os/schemas/sarif-schema-2.1.0.json"
_SARIF_LEVEL = {"high": "error", "medium": "warning", "low": "note"}
_RULES = {
    "stale": ("SupersededText", "The text belongs to an older version, or matches an older version of its source."),
    "value_differs": ("DiffersFromSource", "A value differs from the value in the text's source."),
    "contested": ("ContestedText", "Two passages disagree and it is not known which is right."),
    "unverifiable": ("SourceNotCaptured", "The file is declared derived, but no source was captured."),
}
_RULE_HELP = ("Read both passages, decide which is right and correct the other, or declare which "
              "document is the original. " + SILENCE)


def _sarif_rule(kind: str) -> dict:
    name, sentence = _RULES[kind]
    return {
        "id": f"kblayer/{kind}", "name": name,
        "shortDescription": {"text": sentence}, "fullDescription": {"text": sentence},
        "help": {"text": _RULE_HELP},
        "defaultConfiguration": {"level": _SARIF_LEVEL[_SEVERITY[kind]]},
    }


def _sarif_location(place: dict) -> dict:
    """The place in SARIF. The address keeps the real name; percent encoding makes it harmless."""
    return {"physicalLocation": {
        "artifactLocation": {"uri": quote(place["path"], safe="/"),
                             "uriBaseId": f"ROOT{place['root_id']}"},
        "region": {"startLine": max(1, place.get("line") or 1)},
    }}


def _sarif_message(text: str) -> str:
    """Plain text in which nothing scanned can form a SARIF link such as ``[text](target)``."""
    return verdicts.neutral(text).replace("](", "] (")


def _sarif_result(alert: dict) -> dict:
    result = {
        "ruleId": f"kblayer/{alert['type']}",
        "ruleIndex": ALERT_TYPES.index(alert["type"]),
        "level": _SARIF_LEVEL[alert["severity"]],
        "message": {"text": _sarif_message(f"{alert['title']}. {alert['reason']}.")},
        "locations": [_sarif_location(alert["left"])],
        "fingerprints": {"kblayerFinding/v1": alert["finding_id"]},
        "properties": {"severity": alert["severity"], "probable": alert["probable"],
                       "reason": verdicts.neutral(alert["reason"]), "isNew": alert["is_new"]},
    }
    if alert["right"] and alert["right"].get("path"):
        result["relatedLocations"] = [
            {"id": 1, "message": {"text": "Other side"}, **_sarif_location(alert["right"])}]
    return result


def _render_sarif(collected: dict) -> str:
    """SARIF 2.1.0. Paths are relative to their root, so scan the repository's top folder.

    GitHub code scanning leaves ``uriBaseId`` aside and reads each path from the repository's top.
    """
    locations = {}
    for root in collected["roots"]:
        path = quote(root["path"].strip("/"), safe="/:")
        locations[f"ROOT{root['root_id']}"] = {"uri": f"file:///{path}/"}
    notes = [SILENCE, collected["data_notice"], _coverage_line(collected["coverage"]), *collected["warnings"]]
    log = {
        "$schema": SARIF_SCHEMA, "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": "kblayer", "version": __version__,
                                "rules": [_sarif_rule(kind) for kind in ALERT_TYPES]}},
            "originalUriBaseIds": locations,
            "invocations": [{
                "executionSuccessful": collected["coverage"]["comparison_ran"],
                "toolExecutionNotifications": [
                    {"level": "note", "message": {"text": note}} for note in notes],
            }],
            "results": [_sarif_result(alert) for alert in collected["alerts"]
                        if alert["left"] and alert["left"].get("path")],
        }],
    }
    return json.dumps(log, ensure_ascii=False, indent=2) + "\n"


# --------------------------------------------------------------------------- rendering

_RENDERERS: dict[str, Callable[[dict], str]] = {
    "markdown": _render_markdown,
    "html": _render_html,
    "json": lambda collected: json.dumps(verdicts.neutral_payload(copy.deepcopy(collected)), ensure_ascii=False, indent=2) + "\n",
    "sarif": _render_sarif,
}


def render(collected: dict, fmt: str) -> str:
    """The collected alerts as 'markdown', 'html', 'json' or 'sarif'."""
    if fmt not in _RENDERERS:
        raise ValueError(f"unknown format {fmt!r}; use one of {', '.join(_RENDERERS)}")
    return _RENDERERS[fmt](collected)


# --------------------------------------------------------------------------- the report page

MAX_FAMILIES = 200


def report_sections(conn: sqlite3.Connection, *, revision_status: Callable | None = None) -> dict:
    """Version families and the size of the system map, for ``collected['report']``.

    ``revision_status`` is ``revisions.status``, or None when this build has no such module.
    """
    families: dict[str, list[dict]] = {}
    if revision_status is not None:
        rows = conn.execute(
            "SELECT i.root_id, r.label, i.path FROM item i JOIN root r USING (root_id) "
            "WHERE i.scan_id = ? AND i.state = 'captured' AND i.kind = 'doc' ORDER BY r.label, i.path",
            (store.latest_scan_id(conn),)).fetchall()
        for row in rows:
            status = revision_status(conn, row["root_id"], row["path"])
            if status and status.get("members", 0) > 1:
                families.setdefault(str(status["family"]), []).append({
                    "root": row["label"], "path": row["path"], "is_latest": status["is_latest"],
                    "version": status.get("version") or status.get("date") or "",
                    "basis": str(status.get("basis", "")).replace("_", " ")})
    listed = list(families.values())[:MAX_FAMILIES]
    nodes = {row[0].replace("_", " "): row[1] for row in conn.execute(
        "SELECT type, COUNT(*) FROM map_node GROUP BY type ORDER BY type")}
    nodes["connections between them"] = conn.execute("SELECT COUNT(*) FROM map_edge").fetchone()[0]
    nodes["names that fit several of them"] = conn.execute(
        "SELECT COUNT(*) FROM map_ambiguous").fetchone()[0]
    return {"versions": {"available": revision_status is not None, "families": listed,
                         "not_listed": len(families) - len(listed)}, "map": nodes}


# --------------------------------------------------------------------------- the session summary

def _is_problem(verdict: str) -> bool:
    return verdict in verdicts.PROBLEM_VERDICTS and verdict != "NOT_SCANNED"


def _first_reason(result: dict, verdict: str) -> str:
    """One line for a problem: where it is and what the agent is told about it."""
    for reason in result["reasons"]:
        if reason["verdict"] == verdict:
            line = f"line {reason['line']}: " if reason.get("line") else ""
            return line + reason.get("bare", reason["text"])
    if verdict == "CHANGED_SINCE_SCAN":
        return "the file changed after the scan"
    return "the reason is no longer in the index"


def session_summary(conn: sqlite3.Connection, trace_conn: sqlite3.Connection, session_id: str) -> dict:
    """What a session's agent was shown, for the person. ``text`` is empty when nothing was served.

    A file's status is the one last attached to a read. A file that was shown without a status,
    such as one of several search results, is looked up in the index now.
    """
    seen = coverage.exposures(conn, trace_conn, session_id)
    problems, counts = [], {"unverified": 0, "values_match": 0, "not_looked_up": 0}
    lookups = 0
    for entry in seen.shown.values():
        verdict, result = entry.served_verdict, None
        if verdict is None:
            if lookups >= MAX_LOOKUPS:
                counts["not_looked_up"] += 1
                continue
            lookups += 1
            result = verdicts.for_file(conn, entry.root_id, entry.path)
            verdict = result["verdict"]
        if _is_problem(verdict):
            problems.append((store.VERDICTS.index(verdict), entry, verdict, result))
        elif verdict == "VALUES_MATCH_SOURCE":
            counts["values_match"] += 1
        else:
            counts["unverified"] += 1
    problems.sort(key=lambda problem: (problem[0], problem[1].root, problem[1].path))

    listed = []
    for _, entry, verdict, result in problems[:MAX_LISTED_PROBLEMS]:
        result = result or verdicts.for_file(conn, entry.root_id, entry.path)
        listed.append({"path": verdicts.show_path(conn, entry.root, entry.path), "verdict": verdict,
                       "reason": _first_reason(result, verdict), "agent_was_told": entry.noted})
    summary = {
        "session_id": session_id, "files_shown": len(seen.shown), "files_with_problem": len(problems),
        "problems": listed, **counts,
        "outside_the_scan": len(seen.not_in_scan) + len(seen.ambiguous),
        "unresolved_shell_reads": seen.unresolved_shell_reads,
    }
    summary["text"] = _summary_text(summary)
    return summary


def _plural(number: int, word: str) -> str:
    return f"{number} {word}{'' if number == 1 else 's'}"


def _summary_text(summary: dict) -> str:
    outside, unresolved = summary["outside_the_scan"], summary["unresolved_shell_reads"]
    if not (summary["files_shown"] or outside or unresolved):
        return ""
    parts = [f"kblayer: the agent was shown {_plural(summary['files_shown'], 'scanned file')} "
             "in this session."]
    if summary["files_with_problem"]:
        parts.append(f"{summary['files_with_problem']} with a problem:")
        for problem in summary["problems"]:
            untold = "" if problem["agent_was_told"] else " (the agent was not told)"
            parts.append(f"  - file {problem['path']}: {problem['verdict']}, {problem['reason']}{untold}")
        more = summary["files_with_problem"] - len(summary["problems"])
        if more:
            parts.append(f"  and {more} more")
        parts.append(verdicts.QUOTED_NOTICE)
    if summary["unverified"]:
        parts.append(f"{summary['unverified']} unverified, which does not mean approved.")
    if summary["values_match"]:
        parts.append(f"{summary['values_match']} where the values match the source.")
    if summary["not_looked_up"]:
        parts.append(f"{summary['not_looked_up']} not looked up.")
    if outside:
        parts.append(f"{_plural(outside, 'further file')} outside the scan, not checked.")
    if unresolved:
        parts.append(f"{_plural(unresolved, 'shell command')} read files that could not be identified.")
    return "\n".join(parts)
