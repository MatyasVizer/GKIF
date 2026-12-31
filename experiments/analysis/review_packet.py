"""Build the packet of shown findings that a reviewer has to judge.

    py -3.12 -m experiments.analysis.review_packet --out DIR \
        --collection "name=STATE[,labels=LABELS.json][,wiki=wiki]" [--collection ...]

A finding on a wiki line that the labels mark ``outdated`` counts as true by the labels and is
left out. Every other shown finding of the three problem types goes into ``PACKET.md`` with the
two passages as they stand on disk. ``key.json`` says which finding each item is; the reviewer
does not get it. The reviewer writes ``verdicts.json``: ``{"R01": {"verdict": "real" | "not" |
"cannot tell", "why": "..."}}``.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from experiments import detector_eval

CONTEXT = 3


def _lines(folder: str, path: str, line: int) -> str:
    file = Path(folder) / path
    try:
        text = file.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return "(the file could not be opened)"
    middle = max(line, 1)
    first, last = max(middle - CONTEXT, 1), min(middle + CONTEXT, len(text))
    return "\n".join(f"{number:>4}| {text[number - 1]}" for number in range(first, last + 1))


def collect(name: str, state: Path, labels: Path | None, wiki_root: str) -> list[dict]:
    conn = sqlite3.connect(str(state / "index.sqlite"))
    conn.row_factory = sqlite3.Row
    roots = {row["label"]: dict(row) for row in conn.execute("SELECT * FROM root")}
    by_id = {row["root_id"]: row["label"] for row in conn.execute("SELECT root_id, label FROM root")}
    scan_id = conn.execute("SELECT max(scan_id) FROM scan WHERE finished_at IS NOT NULL").fetchone()[0]
    rows = conn.execute(
        f"""
        SELECT f.finding_id, f.type, f.detector, f.detail_json, i.path, i.root_id, p.start_line, p.end_line
        FROM finding f
        JOIN passage p ON p.body_hash = f.left_hash
        JOIN doc_text d ON d.doc_text_id = p.doc_text_id
        JOIN item i ON i.sha256 = d.sha256 AND i.scan_id = ?
        WHERE f.display = 1 AND f.type IN ({",".join("?" * len(detector_eval.PROBLEM_TYPES))})
        ORDER BY i.root_id, i.path, p.start_line, f.finding_id
        """, (scan_id, *detector_eval.PROBLEM_TYPES)).fetchall()
    conn.close()
    bad = []
    if labels is not None:
        bad = [s for s in detector_eval.load_statements(labels) if s["outcome"] == "outdated"]
    items, seen = [], set()
    for row in map(dict, rows):
        if row["finding_id"] in seen:
            continue
        seen.add(row["finding_id"])
        label = by_id[row["root_id"]]
        if label == wiki_root and any(detector_eval.covers(row, s) for s in bad):
            continue
        detail = json.loads(row["detail_json"])
        left, right = detail.get("left") or {}, detail.get("right") or {}
        left_at, right_at = detail.get("left_at") or {}, detail.get("right_at") or {}
        folder = {key: value for key, value in roots[label].items() if isinstance(value, str)}
        left_folder = folder.get("path") or folder.get("abs_path") or ""
        right_label = right_at.get("root") or label
        right_row = {key: value for key, value in roots.get(right_label, {}).items() if isinstance(value, str)}
        items.append({
            "collection": name, "finding_id": row["finding_id"], "type": row["type"], "detector": row["detector"],
            "service": detail.get("service", ""), "check": detail.get("check", ""),
            "left": {"root": label, "path": row["path"], "line": left_at.get("line") or row["start_line"],
                     "value": left.get("raw"), "label": left.get("label"), "folder": left_folder},
            "right": {"root": right_label, "path": right_at.get("path", ""), "line": right_at.get("line") or 0,
                      "value": right.get("raw"), "label": right.get("label"),
                      "folder": right_row.get("path") or right_row.get("abs_path") or ""},
        })
    return items


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--collection", action="append", required=True)
    args = parser.parse_args(argv)
    items = []
    for text in args.collection:
        name, _, rest = text.partition("=")
        parts = rest.split(",")
        options = dict(part.split("=", 1) for part in parts[1:])
        items += collect(name, Path(parts[0]), Path(options["labels"]) if "labels" in options else None,
                         options.get("wiki", "wiki"))
    args.out.mkdir(parents=True, exist_ok=True)
    packet = ["# Findings to judge", "",
              f"{len(items)} items. A program compared documents with other files and says, for each item, that two "
              "places state different things about the same matter. Decide for each whether that is so.", ""]
    key = {}
    for number, item in enumerate(items, start=1):
        name = f"R{number:02d}"
        key[name] = {field: item[field] for field in ("collection", "finding_id", "type", "detector")}
        left, right = item["left"], item["right"]
        about = ", ".join(part for part in (item["service"], item["check"]) if part)
        packet += [f"## {name}", "",
                   f"Claimed difference{' (' + about + ')' if about else ''}: "
                   f"`{left['value']}` in the first place; `{right['value']}` in the second.", "",
                   f"First place, `{left['root']}/{left['path']}:{left['line']}` (folder `{left['folder']}`):", "",
                   "```text", _lines(left["folder"], left["path"], left["line"]), "```", ""]
        if right["path"]:
            packet += [f"Second place, `{right['root']}/{right['path']}:{right['line']}` "
                       f"(folder `{right['folder']}`):", "",
                       "```text", _lines(right["folder"], right["path"], right["line"]), "```", ""]
        else:
            packet += ["Second place: the program names no single line.", ""]
    (args.out / "PACKET.md").write_text("\n".join(packet), encoding="utf-8")
    (args.out / "key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    print(json.dumps({"items": len(items), "by_collection": {
        name: sum(1 for item in items if item["collection"] == name)
        for name in sorted({item["collection"] for item in items})}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
