"""Check that the workers of a run were blind. Run it before any answer is scored.

A worker started from a project session receives context the harness attaches: the index of memory
notes, the git status with folder names, sometimes the owner's latest message. This script reads each
worker transcript of a run and reports whether any text reached the worker **before its first answer**
other than its task and the files it opened itself.

    py -3.12 experiments/analysis/check_blind.py RUN_DIR [RUN_DIR ...] [--forbid WORD ...]

RUN_DIR holds ``agent-*.jsonl`` transcripts (a workflow folder, or the session's ``subagents`` folder).
Exit code 1 when any worker fails. No language model is involved.

What is checked, per transcript:
  * an attached memory index (lines that look like ``- [Title](file.md)``);
  * an attached git status;
  * any ``user`` entry before the task that is not the task itself;
  * every --forbid word (project names, arm names, words such as "benchmark") in what the harness
    attached, not in the files the worker read by its own tool calls.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MEMORY_LINE = re.compile(r"- \[[^\]]+\]\([\w./-]+\.md\)")
TASK = re.compile(r"Read `?BRIEF\.md`? in the folder")


def attached_text(entry: dict) -> str:
    """Text the harness put in front of the worker in this entry (not tool results)."""
    kind = entry.get("type")
    if kind == "attachment":
        return json.dumps(entry.get("attachment") or entry, ensure_ascii=False)
    if kind == "user":
        content = (entry.get("message") or {}).get("content")
        if isinstance(content, str):
            return content
        parts = []
        for part in content or []:
            if isinstance(part, dict) and part.get("type") == "text":
                parts.append(part.get("text", ""))
        return "\n".join(parts)
    return ""


def check(path: Path, forbidden: list[str]) -> list[str]:
    problems: list[str] = []
    seen_task = False
    for line in path.open(encoding="utf-8", errors="replace"):
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        text = attached_text(entry)
        if not text:
            continue
        is_task = entry.get("type") == "user" and TASK.search(text) is not None
        if MEMORY_LINE.search(text):
            problems.append("memory index attached")
        if "gitStatus" in text or "Recent commits:" in text:
            problems.append("git status attached")
        if entry.get("type") == "user" and not is_task and not seen_task and "tool_result" not in line[:400]:
            problems.append("a user message other than the task")
        for word in forbidden:
            if re.search(re.escape(word), text, re.IGNORECASE):
                problems.append(f"forbidden word: {word}")
        seen_task = seen_task or is_task
    return sorted(set(problems))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--forbid", nargs="*", default=[])
    args = parser.parse_args()
    failed = total = 0
    for run in args.runs:
        for transcript in sorted(run.glob("agent-*.jsonl")):
            total += 1
            problems = check(transcript, args.forbid)
            if problems:
                failed += 1
                print(f"NOT BLIND  {run.name}/{transcript.name}: {'; '.join(problems)}")
    print(f"{total - failed} of {total} workers blind")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
