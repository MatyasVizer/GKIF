"""Write the brief of every batch, and the workspaces of the agentic arms.

    .venv-bench/Scripts/python.exe -m bench.briefs --track H --split dev --arm R-bm25 R-dense R-prompt
    .venv-bench/Scripts/python.exe -m bench.briefs --track H --split test --arm A-plain A-gov --runs-root C:/work/runs

Files go to ``<runs root>/<track>/<split>/<arm>/batch-NN/BRIEF.md``. The wording lives in ``templates/``.
Briefs of different arms are built by one function and differ only in the parts named in ``extra_for``,
``render_passage`` and the source of the passages.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from string import Template

from bench.common import (ALL_SPLITS, AGENTIC_ARMS, ARMS, RUNS, TEMPLATES, TRACKS, arms_of, hints_path, is_top1, is_undated,
                          kb_dir,
                          load_questions, read_json,
                          served_path, sha256_text, write_json)

BATCH_SIZE = 20
AGENTIC_QUESTIONS = 60
REPOSITORY = Path(__file__).resolve().parents[1]
KB_SCRIPT = '''"""Runs the tool on the folder kb: py -3.12 tools/kb.py COMMAND ..."""
import os
import runpy
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
os.environ["KBLAYER_STATE"] = str(here.parent / "state")
sys.path.insert(0, str(here))
sys.argv[0] = "kblayer"
runpy.run_module("kblayer", run_name="__main__")
'''


# ---------------------------------------------------------------- batches

def questions_for(arm: str, questions: list[dict], limit: int | None = None) -> list[dict]:
    """The agentic arms run on the first 60 questions in hash order. ``limit`` takes fewer, for a trial."""
    chosen = questions[:AGENTIC_QUESTIONS] if arm in AGENTIC_ARMS else questions
    return chosen[:limit]


def batches(questions: list[dict]) -> list[list[dict]]:
    return [questions[i:i + BATCH_SIZE] for i in range(0, len(questions), BATCH_SIZE)]


def served_by(arm: str) -> str | None:
    """The arm whose passage file is shown. R-prompt shows exactly what R-bm25 shows."""
    if arm in AGENTIC_ARMS:
        return None
    return "R-bm25" if arm == "R-prompt" else arm


# ---------------------------------------------------------------- the text

def render_passage(number: int, passage: dict, with_note: bool) -> str:
    """A passage between two marks that carry a digest of its text, so the text cannot close them."""
    front = f"---\n{passage['front_matter']}\n---\n" if passage["front_matter"] else ""
    content = front + passage["text"]
    mark = sha256_text(content)[:12]
    lines = [f"Passage {number}, file `{passage['path']}`, lines {passage['lines']}",
             f"BEGIN PASSAGE {mark}", content, f"END PASSAGE {mark}"]
    if with_note:
        lines.append("Status note: " + passage["note"].replace("\n", " "))
    return "\n".join(lines)


def render_question(question: dict, passages: list[dict] | None, with_notes: bool, hint: dict | None = None) -> str:
    parts = [f"## {question['id']}", question["question"]]
    if passages is not None:
        parts += [render_passage(n, p, with_notes) for n, p in enumerate(passages, 1)]
        if not passages:
            parts.append("The search returned no passage.")
    if hint:
        parts.append("Version hint: " + json.dumps(hint, ensure_ascii=False))
    return "\n\n".join(parts)


def extra_for(arm: str, parts: dict[str, str]) -> str:
    """The one paragraph by which an arm's instructions may differ."""
    name = {"R-prompt": "prompt", "G-notes": "notes", "G-find": "notes_find", "A-gov": "tools"}.get(arm)
    return f"\n{parts[name]}\n" if name else ""


def brief(track: str, arm: str, batch: list[dict], served: dict[str, list[dict]] | None, *,
          undated: bool = False, single: bool = False, hints: dict[str, dict] | None = None) -> str:
    parts = read_json(TEMPLATES / "parts.json")
    rendered = [render_question(q, None if served is None else served[q["id"]], arm.startswith("G-"),
                                (hints or {}).get(q["id"])) for q in batch]
    template = Template((TEMPLATES / "brief.md").read_text(encoding="utf-8"))
    return template.substitute(
        source=parts["source_folder" if arm in AGENTIC_ARMS else "source_passage" if single else "source_passages"], 
        fields=parts["fields_H_undated" if undated else f"fields_{track}"],
        extra=extra_for(arm, parts), answer_form=parts[f"answer_{track}"], questions="\n\n".join(rendered))


# ---------------------------------------------------------------- workspaces of the agentic arms

def stage_workspace(folder: Path, track: str, split: str, arm: str) -> None:
    """A copy of the knowledge base; for A-gov also the tool and a finished scan of that copy."""
    for name in ("kb", "tools", "state"):
        if (folder / name).exists():
            shutil.rmtree(folder / name)
    shutil.copytree(kb_dir(track, split), folder / "kb")
    if arm == "A-gov":
        from bench.govern import require_layer
        from kblayer import pipeline

        require_layer()
        shutil.copytree(REPOSITORY / "kblayer", folder / "tools" / "kblayer",
                        ignore=shutil.ignore_patterns("__pycache__", "*.md"))
        (folder / "tools" / "kb.py").write_text(KB_SCRIPT, encoding="utf-8")
        result = pipeline.run(folder / "state", [folder / "kb"])
        if not result["ok"]:
            raise RuntimeError(f"scan of {folder}: {result['message']}")


# ---------------------------------------------------------------- writing

def write_arm(track: str, split: str, arm: str, runs_root: Path = RUNS, limit: int | None = None) -> dict:
    """Write every batch of an arm. A folder that already holds answers is never touched."""
    if arm not in arms_of(track, split):
        raise SystemExit(f"{arm} is not an arm of track {track}, split {split}")
    base = runs_root / track / split / arm
    if any(base.glob("batch-*/answers*.json")):
        raise SystemExit(f"{base} already holds answers; move them away before writing new briefs")
    for old in base.glob("batch-*"):        # an earlier writing may have had more batches
        shutil.rmtree(old)
    source = served_by(arm)
    served = read_json(served_path(track, split, source)) if source else None
    hints = read_json(hints_path(track, split)) if arm == "G-find" else None
    manifest = {"track": track, "split": split, "arm": arm, "batches": {}}
    for number, batch in enumerate(batches(questions_for(arm, load_questions(track, split), limit)), 1):
        folder = base / f"batch-{number:02d}"
        folder.mkdir(parents=True, exist_ok=True)
        text = brief(track, arm, batch, served, undated=is_undated(split), single=is_top1(split), hints=hints)
        (folder / "BRIEF.md").write_bytes(text.encode("utf-8"))
        if arm in AGENTIC_ARMS:
            stage_workspace(folder, track, split, arm)
        manifest["batches"][folder.name] = {"questions": [q["id"] for q in batch], "brief_sha256": sha256_text(text),
                                            "characters": len(text)}
    write_json(base / "manifest.json", manifest)
    return {"arm": arm, "batches": len(manifest["batches"]),
            "characters": sum(b["characters"] for b in manifest["batches"].values())}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--track", choices=TRACKS, required=True)
    parser.add_argument("--split", choices=ALL_SPLITS, required=True)
    parser.add_argument("--arm", choices=ARMS, nargs="+", required=True)
    parser.add_argument("--runs-root", type=Path, default=RUNS)
    parser.add_argument("--limit", type=int, help="only the first N questions, for a trial on development")
    args = parser.parse_args()
    if args.limit is not None and not (args.limit > 0 and args.split.startswith("dev")):
        parser.error("--limit is a positive number and for development splits only")
    for arm in args.arm:
        print(json.dumps(write_arm(args.track, args.split, arm, args.runs_root, args.limit)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
