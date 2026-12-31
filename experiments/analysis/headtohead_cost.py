"""What each side of ``experiments/headtohead.py`` cost, and whether an agent looked outside its folder.

    py -3.12 -m experiments.analysis.headtohead_cost TRANSCRIPTS [--out FILE] [--work NAME ...]

TRANSCRIPTS is a session's ``subagents`` folder. An agent belongs to a run when its task names a brief
``.../<work>/briefs/<run>/<arm>/<name>.md`` (or ``.../briefs/<arm>/<name>.md``, the first run of ``told``).
Tokens processed count every request with its whole context, cached or not; new tokens leave out what was read from the cache.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

BRIEF = re.compile(r"([A-Za-z]:/[^`\s]*?/([\w-]+))/briefs/(?:(\w+)/)?(alone|layer)/([\w-]+)\.md")
ABSOLUTE = re.compile(r"(?<![\w/])(?:[A-Za-z]:[\\/]|/[a-z]/)[^\s\"'`|;)]*")
#: The harness puts long results there, and gives each agent a place for its own scripts.
OWN = ("/tool-results/", "/scratchpad")
LAYER = re.compile(r"tools/[\w-]+\.py[\"']?\s+(\w+)")


def read(path: Path) -> dict | None:
    """One agent: which brief, tool calls by kind, tokens and seconds."""
    task, tools, layer, outside, per, times = None, Counter(), Counter(), [], {}, []
    for line in path.open(encoding="utf-8"):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        message = entry.get("message") or {}
        content = message.get("content")
        if task is None and entry.get("type") == "user":
            text = content if isinstance(content, str) else " ".join(part.get("text", "") for part in content or [] if isinstance(part, dict))
            if not text.strip():
                continue
            match = BRIEF.search(text)
            if match is None or "You are only a dispatcher" in text:
                return None
            task = {"work": match[2], "run": match[3] or "told", "arm": match[4], "name": match[5]}
            home = match[1].lower()
        if entry.get("type") != "assistant":
            continue
        if entry.get("timestamp"):
            times.append(datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00")))
        for part in content or []:
            if not (isinstance(part, dict) and part.get("type") == "tool_use"):
                continue
            tools[part["name"]] += 1
            given = part.get("input") or {}
            spoken = "\n".join(str(value) for key, value in given.items()
                               if key in ("command", "file_path", "path", "pattern", "glob")).replace("\\", "/")
            layer.update(LAYER.findall(spoken))
            for place in ABSOLUTE.findall(spoken):
                plain = re.sub(r"^/([a-z])/", r"\1:/", place.lower())
                if part["name"] != "Grep" and home not in plain and not any(own in plain for own in OWN):
                    outside.append(place[:120])
        if message.get("id"):
            used = message.get("usage") or {}
            seen = used.get("input_tokens", 0) + used.get("cache_creation_input_tokens", 0)
            old = per.get(message["id"], (0, 0, 0))
            per[message["id"]] = (max(old[0], seen + used.get("cache_read_input_tokens", 0)), max(old[1], seen), max(old[2], used.get("output_tokens", 0)))
    if task is None or not times:
        return None
    return {**task, "agent": path.stem, "tools": dict(tools), "tool_calls": sum(tools.values()), "layer": dict(layer), "outside": outside,
            "processed": sum(v[0] for v in per.values()), "new": sum(v[1] for v in per.values()), "output": sum(v[2] for v in per.values()),
            "seconds": round((max(times) - min(times)).total_seconds())}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("transcripts", type=Path)
    parser.add_argument("--work", nargs="+", help="only runs staged in folders of these names")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    found = [one for path in sorted(args.transcripts.glob("agent-*.jsonl")) if (one := read(path)) and (not args.work or one["work"] in args.work)]
    groups = defaultdict(list)
    for one in found:
        groups[one["run"], one["arm"]].append(one)
    print("| Run | Side | Agents | Tool calls | of these to the layer | Tokens processed | New tokens | Output | Seconds |\n|" + "---|" * 9)
    for (run, arm), own in sorted(groups.items()):
        mean = lambda key: sum(one[key] for one in own) / len(own)      # noqa: E731
        print(f"| {run} | {arm} | {len(own)} | {mean('tool_calls'):.1f} | {sum(sum(one['layer'].values()) for one in own) / len(own):.1f} "
              f"| {mean('processed') / 1000:.0f}k | {mean('new') / 1000:.0f}k | {mean('output') / 1000:.1f}k | {mean('seconds'):.0f} |")
    for one in found:
        if one["outside"]:
            print(f"outside its folder: {one['run']}/{one['arm']}/{one['name']}: {sorted(set(one['outside']))[:6]}")
    if args.out:
        args.out.write_bytes((json.dumps(found, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
