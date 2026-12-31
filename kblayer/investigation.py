"""The readable report of one session: each call, what it served, and each conclusion.

``kblayer trace --steps`` prints it. It states what the trace holds and nothing more: which files
and how many passages were served, not what the agent read in them, understood or used.
"""

from __future__ import annotations

import json
import sqlite3

from kblayer import conclude, coverage, trace, verdicts

MAX_ASKED = 300
MAX_FILES_IN_A_STEP = 30


def newest_session(trace_conn: sqlite3.Connection) -> str:
    """The session of the newest call."""
    owned = trace.calls(trace_conn)
    if not owned:
        raise ValueError("nothing has been recorded")
    return owned[-1][0]


def sessions(trace_conn: sqlite3.Connection) -> dict:
    """Every session with its first question, in the order they began."""
    found: dict[str, dict] = {}
    asked: dict[str, str] = {}      # the question of the first conclusion says more than the first search
    stored = trace.conclusions(trace_conn)
    for session, row in trace.calls(trace_conn):
        entry = found.setdefault(session, {
            "session_id": session, "agent": row["agent"], "calls": 0, "conclusions": 0,
            "first_at": row["ts"], "last_at": row["ts"], "first_question": ""})
        entry["calls"] += 1
        entry["last_at"] = row["ts"]
        entry["conclusions"] += len(stored.get(row["seq"], {}).get("conclusions", []))
        if question := stored.get(row["seq"], {}).get("question"):
            asked.setdefault(session, verdicts.one_line(question, MAX_ASKED))
        if not entry["first_question"] and row["query_text"]:
            entry["first_question"] = verdicts.one_line(row["query_text"], MAX_ASKED)
    for session_id, question in asked.items():
        found[session_id]["first_question"] = question
    return {"sessions": list(found.values()), **_chain(trace_conn)}


def steps(trace_conn: sqlite3.Connection, index: sqlite3.Connection | None, session_id: str) -> dict:
    """The calls of one session in time order. Without an index, passages are counted per call only."""
    session, rows, hooked = trace.session_rows(trace_conn, session_id)
    if not rows:
        raise ValueError("no such session in the trace; run 'trace --steps' to list the sessions")
    stored = trace.conclusions(trace_conn)
    summary = trace.summarize(trace_conn, session)
    numbers = {row["seq"]: number for number, row in enumerate(rows, 1)}
    listed = []
    for number, row in enumerate(rows, 1):
        conclusion = stored.get(row["seq"])
        for one in (conclusion or {}).get("conclusions", []):       # numbered as this report numbers the calls
            for place in one["evidence"]:
                place["served_in"] = [numbers[seq] for seq in place.get("served_rows", []) if seq in numbers]
        listed.append(_step(index, number, row, conclusion))
    level, not_recorded = summary["coverage_level"], summary["not_recorded"]
    if hooked and level == "mcp_only":      # the hooks did write here, whatever the server rows assumed
        level = "mcp_file_and_shell_hooks"
        not_recorded = trace.COVERAGE_LIMITS[level]
    if not hooked and any(row["surface"] == "mcp" for row in rows):
        # The installed marker speaks for the state folder, not for this agent.
        level, not_recorded = "mcp_only", ("No hook wrote into this session: files the agent opened or searched by "
                                           "itself were not recorded.")
    return {
        "session_id": session,
        "server_sessions": sorted({row["session_id"] for row in rows} - {session}),
        "steps": listed,
        "coverage_level": level,
        "not_recorded": not_recorded,
        "hooks_active": hooked,
        **_chain(trace_conn),
    }


def _chain(trace_conn: sqlite3.Connection) -> dict:
    ok, _, first_bad = trace.verify_chain(trace_conn)
    return {"chain_intact": ok} if ok else {"chain_intact": False, "first_bad_row": first_bad}


def _step(index: sqlite3.Connection | None, number: int, row: sqlite3.Row, conclusion: dict | None) -> dict:
    paths, passages = json.loads(row["paths_json"]), json.loads(row["passages_json"])
    asked = verdicts.one_line(row["query_text"], MAX_ASKED)
    if not asked and row["query_hash"]:
        asked = f"(text not kept; hash {row['query_hash'][:16]})"
    step = {
        "step": number, "seq": row["seq"], "at": row["ts"], "agent": row["agent"], "surface": row["surface"],
        "tool": row["tool"], "asked": asked, "outcome": row["outcome"],
        "files": _files(index, row["scan_id"], paths, passages),
        "passages": len(passages), "statuses": json.loads(row["verdicts_json"]),
    }
    if conclusion is not None:
        step["conclusion"] = conclusion
    return step


def _files(index: sqlite3.Connection | None, scan_id: int | None, paths: list[str], passages: list[str]) -> list[dict]:
    """Each file served with the number of the served passages that are in it, where that can be told."""
    wanted, files = set(passages), []
    for path in paths:
        entry: dict = {"path": verdicts.one_line(path, MAX_ASKED)}
        place = coverage._locate(index, path, passages) if index is not None else None
        if isinstance(place, tuple):
            held = {found[0] for found in index.execute(
                "SELECT p.body_hash FROM item i JOIN doc_text d ON d.sha256 = i.sha256 "
                "JOIN passage p ON p.doc_text_id = d.doc_text_id "
                "WHERE i.scan_id = ? AND i.root_id = ? AND i.path = ?", (scan_id, *place))}
            entry["passages"] = len(wanted & held)
        files.append(entry)
    return files


# --------------------------------------------------------------------------- text

def as_text(report: dict) -> str:
    """The report as plain ASCII text."""
    lines = _session_lines(report) if "sessions" in report else _step_lines(report)
    text = "\n".join(lines) + "\n"
    text = text.replace("\u2039", "(").replace("\u203a", ")")
    return text.encode("ascii", "backslashreplace").decode("ascii")


def _chain_line(report: dict) -> str:
    if report["chain_intact"]:
        return "Trace chain: intact (removal of the newest rows cannot be noticed from here)."
    return f"Trace chain: BROKEN at row {report['first_bad_row']}; what follows may have been altered."


def _session_lines(report: dict) -> list[str]:
    lines = [f"{len(report['sessions'])} sessions in the trace."]
    for one in report["sessions"]:
        lines += ["", f"{one['session_id']}  ({one['agent']}, {one['calls']} calls, {one['conclusions']} conclusions, "
                      f"{one['first_at']})",
                  f"    first question: {one['first_question'] or '(none kept)'}"]
    return [*lines, "", "Read one with: trace --steps --session ID (or last).", _chain_line(report)]


def _step_lines(report: dict) -> list[str]:
    lines = [f"Investigation of session {report['session_id']}: {len(report['steps'])} calls."]
    if report["server_sessions"]:
        lines.append(f"Joined with the MCP server session {', '.join(report['server_sessions'])}.")
    for step in report["steps"]:
        lines += ["", f"Step {step['step']}  {step['at']}  {step['agent']} via {step['surface']}: {step['tool']}"
                      + ("" if step["outcome"] == "ok" else f"  [{step['outcome']}]")]
        lines.append(f"  asked: {step['asked'] or '(nothing)'}")
        if step["files"]:
            lines.append("  served:")
            lines += [f"    {f['path']}" + (f"  ({f['passages']} passage{'' if f['passages'] == 1 else 's'})" if f.get("passages") else "")
                      for f in step["files"][:MAX_FILES_IN_A_STEP]]
            if len(step["files"]) > MAX_FILES_IN_A_STEP:
                lines.append(f"    and {len(step['files']) - MAX_FILES_IN_A_STEP} more")
        else:
            lines.append("  served: no file")
        if step["statuses"]:
            lines.append(f"  statuses shown: {', '.join(step['statuses'])}")
        if "conclusion" in step:
            lines += _conclusion_lines(step["conclusion"], report["hooks_active"])
    lines += ["", f"Not seen by this trace: {report['not_recorded']}",
              "A served file was shown to the agent; the trace does not say what the agent read in it or used.",
              _chain_line(report)]
    return lines


def _conclusion_lines(record: dict, hooked: bool) -> list[str]:
    one = verdicts.one_line
    lines = []
    for conclusion in record.get("conclusions", []):
        lines.append(f"  conclusion {conclusion['n']}: {conclusion['support']}")
        lines.append(f"    claim: {one(conclusion['claim'], 500)}")
        if "value" in conclusion:
            lines.append(f"    value: {one(conclusion['value'], 200)}")
        for place in conclusion["evidence"]:
            served = place.get("served_in") or []
            shown = f"file shown in step {', '.join(map(str, served))}" if served else conclude.not_served(hooked)
            if not place["found"]:
                shown = f"not found: {one(place.get('problem', ''), 200)}"
            lines.append(f"    cites {one(place['path'], 300)} lines {place['lines']}  ({shown})")
            if place.get("excerpt"):
                lines.append(f"      | {place['excerpt']}")
        if not conclusion["evidence"]:
            lines.append("    cites nothing")
        lines += [f"    reason: {one(reason, 300)}" for reason in conclusion["reasons"]]
    lines += [f"  not found: {one(text, 300)}" for text in record.get("not_found", [])]
    return lines
