"""What becomes of every outdated line of a wiki. Needs no model.

    py -3.12 -m experiments.recall --state STATE --estate experiments/estate_h [--out FILE]

The key is ``outdated_lines.json`` of the estate: two readers went through every page, independently of each
other, of the layer and of ``label.py``, whose labels pass over whole classes of statements. For each line and
fact of the key exactly one of these holds, the first that applies:

    shown         a certain difference about this fact is shown on this line
    to check      a probable difference about this fact is given on this line, marked as one to look at
    not checked   the layer says of this value that it was not checked
    other fact    something else on the line is flagged, this fact is not mentioned
    reassured     the layer says that this value agrees with a source
    silent        nothing at all is said about the line

The last three are failures: nobody who relies on the layer would look at the line. The first three are not
equal either, so they are counted apart. The other way round, every line that is shown or to check and does not
stand in the key is listed as a **false alarm**.
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kblayer import account, api, store  # noqa: E402

STATES = ("shown", "to check", "not checked", "other fact", "reassured", "silent")
FAILURES = ("other fact", "reassured", "silent")
KEY = "outdated_lines.json"
#: Kinds of fact of the ledger that a difference about calls speaks of.
CALLS = ("dependencies",)


#: Words in the label of a difference that say which kind of fact it is about.
WORDS = {"retries": r"retr", "timeout": r"time.?out|time.?limit|deadline|wait|budget", "rate_limit": r"rate|requests.?per|quota",
         "memory_limit": r"memory", "payload_limit": r"body|payload|upload", "replicas": r"replica|cop(?:y|ies)|instances", "version": r"version|release",
         "port": r"port"}


def _plain(text: object) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(text).lower())


def about(finding: dict, line: dict) -> bool:
    """Whether a difference on the line is about the fact of the key, and not about another value beside it."""
    kind = line["fact_id"].partition(".")[2]
    if finding["check"] == "dependencies" or kind in CALLS:
        return finding["check"] == "dependencies" and kind in CALLS
    if kind == "owner" or finding["check"] == "owner":
        return finding["check"] == "owner" and kind == "owner" or _plain(finding["value"]) != "" and _plain(finding["value"]) in _plain(line["quote"])
    word = WORDS.get(kind.partition(".")[0])
    if word and re.search(word, finding["label"], re.IGNORECASE):
        return True                 # "none" and "never retries" for 0 retries
    value, quote = _plain(finding["value"]), _plain(line["quote"])
    return bool(value) and (value in quote or quote in value) or not value


def differences(conn: sqlite3.Connection, root: str) -> dict[tuple[str, int], list[dict]]:
    """Shown differences and those to check, by page and line."""
    found: dict[tuple[str, int], list[dict]] = defaultdict(list)
    for row in conn.execute("SELECT display, detail_json FROM finding WHERE display > 0 AND type <> 'values_match'"):
        detail = json.loads(row["detail_json"])
        at, left = detail.get("left_at") or {}, detail.get("left") or {}
        if at.get("root") != root or not at.get("line"):
            continue
        one = {"display": row["display"], "check": detail.get("check") or "value", "value": left.get("raw", ""), "service": detail.get("service", ""),
               "label": f"{left.get('label', '')} {(detail.get('right') or {}).get('label', '')}"}
        found[at["path"], at["line"]].append(one)
    return found


def has_account(conn: sqlite3.Connection) -> bool:
    return conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'account'").fetchone() is not None


def accounted(conn: sqlite3.Connection, root: str, line: dict) -> str:
    """What the layer says of the outdated value itself: one of ``STATES`` but 'other fact'.

    Another value on the line that is said to be unchecked does not count. For a list of calls the list is the value.
    """
    if not has_account(conn):
        entry = api.check(conn, [{"path": f"{root}/{line['page']}", "lines": str(line["line"])}])["items"][0]
        return "reassured" if entry.get("verdict") == "VALUES_MATCH_SOURCE" else "silent"
    rows = conn.execute("SELECT value, kind, service, state FROM account WHERE root = ? AND path = ? AND line <= ? AND end_line >= ?",
                        (root, line["page"], line["line"], line["line"])).fetchall()
    kind, quote = line["fact_id"].partition(".")[2], _plain(line["quote"])
    words = {word for word in re.findall(r"[a-z]{4,}", line["quote"].lower())}
    same_kind = {"dependencies": "calls", "owner": "owner", "retries": "retries", "endpoint": "endpoints", "config_key": "setting"}.get(kind.partition(".")[0])
    states = []
    for row in rows:
        value = _plain(row["value"])
        cut = len(row["value"]) >= account.MAX_VALUE_CHARS and quote[:20] in value       # a long value is kept shortened
        if value and (value in quote or quote in value or cut) or same_kind == row["kind"] and (
                kind in CALLS and row["service"] or words & set(re.findall(r"[a-z]{4,}", row["value"].lower()))):
            states.append(row["state"])
    for state, outcome in (("differs", "shown"), ("to check", "to check"), ("not checked", "not checked"), ("agrees", "reassured")):
        if state in states:         # the same passage on two pages has one finding, but an entry on each
            return outcome
    return "silent"


def measure(state: Path, estate: Path, root: str = "wiki") -> dict:
    key = json.loads((estate / KEY).read_text(encoding="utf-8"))["lines"]
    conn = store.open_index(state)
    rows, counts = [], {"certain": Counter(), "contact or other side": Counter()}
    try:
        found = differences(conn, root)
        for line in key:
            here = found.get((line["page"], line["line"]), [])
            mine = [one for one in here if about(one, line)]
            if any(one["display"] == 1 for one in mine):
                outcome = "shown"
            elif mine:
                outcome = "to check"
            else:
                outcome = accounted(conn, root, line)
                if outcome == "silent" and here:
                    outcome = "other fact"
            counts["certain" if line["kind"] == "plain" else "contact or other side"][outcome] += 1
            if outcome != "shown":
                rows.append({**line, "outcome": outcome})
        places = {(line["page"], line["line"]) for line in key}
        alarms = [{"page": page, "line": number, "level": "shown" if any(one["display"] == 1 for one in ones) else "to check",
                   "about": [f"{one['service']} {one['check']}: {one['value']}" for one in ones][:3]}
                  for (page, number), ones in sorted(found.items()) if (page, number) not in places]
        account = dict(conn.execute("SELECT state, COUNT(*) FROM account WHERE root = ? GROUP BY state", (root,)).fetchall()) \
            if has_account(conn) else {}
        flagged = {level: sum(any(one["display"] == number for one in ones) for ones in found.values()) for level, number in (("shown", 1), ("to check", 2))}
    finally:
        conn.close()
    total = counts["certain"] + counts["contact or other side"]
    return {"outdated": len(key), "outcomes": {name: total[name] for name in STATES},
            "by_kind": {name: {one: count[one] for one in STATES if count[one]} for name, count in counts.items()},
            "unnoticed": sum(total[name] for name in FAILURES), "lines_flagged": flagged,
            "false_shown": sum(one["level"] == "shown" for one in alarms), "false_to_check": sum(one["level"] == "to check" for one in alarms),
            "account": account, "missed": rows, "false_alarms": alarms}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--estate", type=Path, required=True)
    parser.add_argument("--root", default="wiki", help="label of the folder with the pages")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = measure(args.state, args.estate, args.root)
    if args.out:
        args.out.write_bytes((json.dumps(result, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    print(json.dumps({name: value for name, value in result.items() if name not in ("missed", "false_alarms")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
