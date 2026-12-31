"""Measure the layer's shown findings against the labelled wiki.

Written by the lead during integration. The labels come from ``label.py``, which
uses the fact ledger and imports nothing from ``kblayer``; this script only
compares the two, so the detector is not graded by itself.

Usage::

    py -3.12 experiments/detector_eval.py --state STATE --labels experiments/estate/labels_rN.json \
        --wiki-root wiki

For every labelled statement in the wiki (a page and a line where a ledger fact
is stated) the script asks whether a shown finding covers that line.

* recall: of the statements labelled ``outdated`` or ``wrong``, how many are covered
  by a shown ``value_differs``, ``stale`` or ``contested`` finding;
* false alarms: shown findings that cover only statements labelled ``correct``;
* unlabelled: shown findings on lines where the ledger states nothing. These need
  a person's judgement and are listed, not counted either way.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

PROBLEM_TYPES = ("value_differs", "stale", "contested")
BAD_OUTCOMES = ("outdated", "wrong")


def load_statements(labels_path: Path) -> list[dict]:
    """Flatten the label file into one record per statement."""
    data = json.loads(labels_path.read_text(encoding="utf-8"))
    statements = []
    for fact in data["facts"]:
        for st in fact.get("statements", []):
            statements.append({
                "fact_id": fact["id"],
                "page": st["page"],
                "line": st["line"],
                "outcome": st["outcome"],
                "found": st.get("found", ""),
            })
    return statements


def load_findings(state: Path, wiki_root: str) -> list[dict]:
    """Shown problem findings whose left side is a passage in the wiki root."""
    conn = sqlite3.connect(str(state / "index.sqlite"))
    conn.row_factory = sqlite3.Row
    try:
        scan_id = conn.execute(
            "SELECT max(scan_id) FROM scan WHERE finished_at IS NOT NULL"
        ).fetchone()[0]
        rows = conn.execute(
            f"""
            SELECT DISTINCT f.finding_id, f.type, f.detail_json, i.path, p.start_line, p.end_line, b.text
            FROM finding f
            JOIN passage p ON p.body_hash = f.left_hash
            JOIN body b ON b.body_hash = p.body_hash
            JOIN doc_text d ON d.doc_text_id = p.doc_text_id
            JOIN item i ON i.sha256 = d.sha256 AND i.scan_id = ?
            JOIN root r ON r.root_id = i.root_id
            WHERE f.display = 1 AND f.type IN ({",".join("?" * len(PROBLEM_TYPES))})
              AND r.label = ?
            """,
            (scan_id, *PROBLEM_TYPES, wiki_root),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def atom_line(finding: dict) -> int | None:
    """The line of the differing value on this page, when the detail gives it.

    One text can stand on several pages. The layer keeps one finding for it and names one of the
    pages, so the line is counted from the passage on the page in hand, not taken from ``left_at``.
    """
    detail = json.loads(finding["detail_json"])
    start = (detail.get("left") or {}).get("start")
    if isinstance(start, int):
        return finding["start_line"] + finding["text"].count("\n", 0, start)
    line = (detail.get("left_at") or {}).get("line")
    return line if isinstance(line, int) else None


def covers(finding: dict, statement: dict) -> bool:
    if finding["path"] != statement["page"]:
        return False
    exact = atom_line(finding)
    if exact is None:
        return finding["start_line"] <= statement["line"] <= finding["end_line"]
    return exact == value_line(finding, statement)


def value_line(finding: dict, statement: dict) -> int:
    """The line on which the value of a labelled statement stands.

    A label names the line where the statement begins. In "**Can I delete it?**" with the answer on
    the next line that is the question. When the value the labeller found does not stand there, the
    first later line of the same passage that holds it counts.
    """
    first, found = statement["line"], statement["found"]
    if not found or not finding["start_line"] <= first <= finding["end_line"]:
        return first
    lines = finding["text"].split("\n")[first - finding["start_line"]:]
    return next((first + i for i, line in enumerate(lines) if found in line), first)


def evaluate(statements: list[dict], findings: list[dict], bad_outcomes: tuple[str, ...] = BAD_OUTCOMES) -> dict:
    bad = [s for s in statements if s["outcome"] in bad_outcomes]
    good = [s for s in statements if s["outcome"] == "correct"]
    caught = [s for s in bad if any(covers(f, s) for f in findings)]
    missed = [s for s in bad if s not in caught]

    true_alarms, false_alarms, unlabelled = [], [], []
    for f in findings:
        on_bad = [s for s in bad if covers(f, s)]
        on_good = [s for s in good if covers(f, s)]
        if on_bad:
            true_alarms.append(f)
        elif on_good:
            false_alarms.append(f)
        else:
            unlabelled.append(f)

    def brief(f: dict) -> dict:
        detail = json.loads(f["detail_json"])
        left, right = detail.get("left") or {}, detail.get("right") or {}
        right_at = detail.get("right_at") or {}
        return {
            "type": f["type"], "where": f"{f['path']}:{atom_line(f) or f['start_line']}",
            "here": f"{left.get('raw')} [{left.get('label')}]",
            "there": f"{right.get('raw')} [{right.get('label')}] at {right_at.get('path')}:{right_at.get('line')}",
            "aligned_by": detail.get("aligned_by"), "basis": detail.get("basis"),
        }

    return {
        "statements": {"bad": len(bad), "correct": len(good), "other": len(statements) - len(bad) - len(good)},
        "recall": {"caught": len(caught), "of": len(bad)},
        "shown_findings": len(findings),
        "true_alarms": len(true_alarms),
        "false_alarms": len(false_alarms),
        "unlabelled": len(unlabelled),
        "missed_examples": missed[:40],
        "true_alarm_examples": [brief(f) for f in true_alarms[:40]],
        "false_alarm_examples": [brief(f) for f in false_alarms[:40]],
        "unlabelled_examples": [brief(f) for f in unlabelled[:40]],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--state", required=True, type=Path)
    parser.add_argument("--labels", required=True, type=Path)
    parser.add_argument("--wiki-root", default="wiki", help="label of the root that holds the wiki")
    parser.add_argument("--bad", default=",".join(BAD_OUTCOMES),
                        help="comma-separated statement outcomes that count as bad (default: outdated,wrong)")
    args = parser.parse_args(argv)
    result = evaluate(load_statements(args.labels), load_findings(args.state, args.wiki_root),
                      tuple(part for part in args.bad.split(",") if part))
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
