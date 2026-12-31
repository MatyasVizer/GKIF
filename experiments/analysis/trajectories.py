"""Hop paths of agent runs, read from workflow transcripts.

A *hop* is one tool call. Its *node* is what the call touched: a file of the agent's folder
(``wiki/...``, ``repos/...``), a search (``search:<tool>``), a call to the layer's command
(``layer:check``, ``layer:find``, ``layer:evidence``), or ``other``. The answer file and the brief
are left out. No language model is involved.

    py -3.12 experiments/analysis/trajectories.py RUN_DIR [RUN_DIR ...] --out paths.json

RUN_DIR is a workflow transcript folder (it holds journal.jsonl and agent-*.jsonl).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

FILE_IN_FOLDER = re.compile(r"(?:wiki|repos)/[\w./@+-]+\.[A-Za-z0-9]+")
LAYER = re.compile(r"tools[/\\]kb\.py\s+(\w+)")
#: A glob or a recursive read of a whole folder: ``wiki/*.md``, ``wiki/**``, ``-r ... wiki``.
BULK = {folder: re.compile(rf"{folder}/(?:[\w./-]*[*?]|\*\*)|-[rR]\w*\s+[^|;&]*\b{folder}\b|\b{folder}\s+-(?:Recurse|r)\b")
        for folder in ("wiki", "repos")}


def nodes_of(name: str, args: dict) -> list[str]:
    """The nodes one tool call touched, in order."""
    text = json.dumps(args, ensure_ascii=False).replace("\\\\", "/").replace("\\", "/")
    if name in ("Read", "Edit", "Write", "NotebookEdit"):
        path = str(args.get("file_path", "")).replace("\\", "/")
        found = FILE_IN_FOLDER.search(path)
        return [found.group(0)] if found else []
    if name in ("Grep", "Glob"):
        return [f"search:{name.lower()}"]
    if name in ("Bash", "PowerShell"):
        layer = LAYER.search(text)
        if layer:
            return [f"layer:{layer.group(1)}"]
        files = list(dict.fromkeys(FILE_IN_FOLDER.findall(text)))
        bulk = [f"bulk:{folder}" for folder in ("wiki", "repos") if BULK[folder].search(text)]
        if bulk and re.search(r"\b(cat|type|head|tail|Get-Content|gc|more|less|awk|sed|python|py)\b", text):
            return files + bulk          # a glob or a whole folder was read in one command
        if files:
            return files
        if re.search(r"\b(grep|rg|find|ls|Select-String|Get-ChildItem|dir)\b", text):
            return ["search:shell"]
        return []
    return []


def run_paths(run_dir: Path) -> dict[str, list[str]]:
    labels = {}
    for line in (run_dir / "journal.jsonl").open(encoding="utf-8"):
        entry = json.loads(line)
        if entry.get("type") == "started":
            labels[entry["agentId"]] = entry.get("label", entry["agentId"])
    paths = {}
    for agent, label in labels.items():
        file = run_dir / f"agent-{agent}.jsonl"
        if not file.exists():
            continue
        hops: list[str] = []
        for line in file.open(encoding="utf-8", errors="replace"):
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if entry.get("type") != "assistant":
                continue
            for part in (entry.get("message") or {}).get("content") or []:
                if isinstance(part, dict) and part.get("type") == "tool_use":
                    hops += nodes_of(part.get("name", ""), part.get("input") or {})
        paths[label] = hops
    return paths


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result: dict[str, list[str]] = {}
    for run in args.runs:
        for label, hops in run_paths(run).items():
            result[f"{run.name}:{label}"] = hops
    args.out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    for label, hops in result.items():
        files = [h for h in hops if h.startswith(("wiki/", "repos/"))]
        print(f"{label:44} hops {len(hops):3}  distinct files {len(set(files)):3}  wiki {sum(h.startswith('wiki/') for h in hops):3}"
              f"  repos {sum(h.startswith('repos/') for h in hops):3}  search {sum(h.startswith('search:') for h in hops):3}"
              f"  layer {sum(h.startswith('layer:') for h in hops):3}  bulk {sum(h.startswith('bulk:') for h in hops):2}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
