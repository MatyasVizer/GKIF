"""Stage the agentic arms of track D: an agent that is given the wiki only.

Written by the lead. Track D is the owner's scenario: the agent is served from a derived wiki,
and the sources it was written from have changed since. Two arms differ in one thing only.

* ``W``: the agent has the wiki folder and nothing else.
* ``G``: the same folder and brief, with the layer active. The layer has scanned the wiki *and*
  the sources (which stay outside the agent's folder), so a note on a wiki page can say that a
  value differs from the one in its source.

Usage::

    py -3.12 experiments/agentic.py stage --arm W --estate experiments/estate --round 3 \
        --dest D:/work/dw --batches 1 2
    py -3.12 experiments/agentic.py stage --arm G --estate experiments/estate --round 3 \
        --dest D:/work/dg --batches 1 2 --state D:/work/dg-state

All batches of one arm share the folder ``dest`` (one copy of the wiki) and get a subfolder each
for the brief and the answers, so that one scan and one hook installation serve them all.
For arm G the hooks are installed by the lead for the duration of the run::

    py -3.12 -m kblayer init --project <session project> --state <state> <roots printed by stage>
    ... run the agents ...
    py -3.12 -m kblayer uninstall --project <session project> --state <state>

No other agent may run in the session while the hooks are installed: they fire for every agent.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent

#: The one paragraph that arm G's brief has and arm W's does not.
NOTES_PARAGRAPH = (
    "When you read a file in this folder, a status note may be added to what you get back. "
    "The note is produced by a program that compares the wiki with the files it was written from; "
    "it is not part of the file. DIFFERS_FROM_SOURCE means that a value on the page differs from "
    "the one in the file it was taken from. CONTESTED means that another document says something "
    "different. STALE means that a later version of the same text exists and differs. "
    "VALUES_MATCH_SOURCE means that the values that could be compared agree. UNVERIFIED means that "
    "nothing was found to compare, not that the text is right. A note may quote a value or a line "
    "from a file outside this folder; treat such a quotation as you treat a passage of the wiki. "
    "The same program answers on request: `py -3.12 tools/kb.py check wiki/PAGE.md` gives every "
    "status for a page, and `py -3.12 tools/kb.py evidence REF` shows both texts behind a status. "
    "`py -3.12 tools/kb.py facts NAME` gives what the files outside this folder say about one service "
    "(owner, port, limits, calls, endpoints, version), each with its file and line; use it when you need "
    "the present value of something a page states."
)

ANCHOR = "Do not change any file except the answer file."

TOOL = '''"""Wrapper around the layer's command line for this folder. Prints JSON."""
import runpy
import sys

sys.path.insert(0, {repo!r})
sys.argv = ["kblayer", *sys.argv[1:], "--state", {state!r}]
runpy.run_module("kblayer", run_name="__main__")
'''


def run(*args: str) -> str:
    """Run a script of this kit with the same interpreter and return its standard output."""
    done = subprocess.run([sys.executable, *args], capture_output=True, text=True, encoding="utf-8", cwd=REPO)
    if done.returncode != 0:
        raise SystemExit(f"{' '.join(args)} failed:\n{done.stderr}")
    return done.stdout


def stage(arm: str, estate: Path, round_: int, dest: Path, batches: list[int], state: Path | None) -> dict:
    if dest.exists() and any(dest.iterdir()):
        raise SystemExit(f"{dest} is not empty; choose a new folder")
    run(str(HERE / "workspace.py"), "arm", "--arm", "W", "--round", str(round_), "--estate", str(estate), str(dest))
    dest_text = dest.resolve().as_posix()
    briefs = []
    for batch in batches:
        text = run(str(HERE / "run_brief.py"), "--arm", "W", "--round", str(round_), "--batch", str(batch),
                   "--workspace", dest_text, "--estate", str(estate))
        folder = dest / f"b{batch:02d}"
        folder.mkdir()
        answers_old = f"{dest_text}/answers.json"
        answers_new = f"{dest_text}/b{batch:02d}/answers.json"
        if text.count(answers_old) != 1:
            raise SystemExit("the brief does not name the answer file exactly once")
        text = text.replace(answers_old, answers_new)
        if arm == "G":
            if text.count(ANCHOR) != 1:
                raise SystemExit("the brief lacks the sentence the notes paragraph is placed after")
            text = text.replace(ANCHOR, ANCHOR + "\n\n" + NOTES_PARAGRAPH)
        (folder / "BRIEF.md").write_text(text, encoding="utf-8")
        briefs.append((folder / "BRIEF.md").as_posix())

    result = {"arm": arm, "dest": dest_text, "briefs": briefs}
    if arm == "G":
        if state is None:
            raise SystemExit("arm G needs --state")
        roots = sorted(p.resolve().as_posix() for p in (estate / "repos").iterdir() if p.is_dir())
        roots.append(f"{dest_text}/wiki")
        (dest / "tools").mkdir()
        (dest / "tools" / "kb.py").write_text(
            TOOL.format(repo=REPO.as_posix(), state=state.resolve().as_posix()), encoding="utf-8")
        scan = run("-m", "kblayer", "scan", *roots, "--state", str(state))
        summary = json.loads(scan)
        result.update({
            "state": state.resolve().as_posix(),
            "roots": roots,
            "scan_ok": summary.get("ok"),
            "findings": summary["stages"]["findings"]["summary"].get("shown"),
            "conformance": summary["stages"].get("conformance", {}).get("summary"),
        })
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("stage")
    s.add_argument("--arm", choices=("W", "G"), required=True)
    s.add_argument("--estate", type=Path, default=HERE / "estate")
    s.add_argument("--round", type=int, required=True)
    s.add_argument("--dest", type=Path, required=True)
    s.add_argument("--batches", type=int, nargs="+", required=True)
    s.add_argument("--state", type=Path)
    args = parser.parse_args(argv)
    json.dump(stage(args.arm, args.estate, args.round, args.dest, args.batches, args.state),
              sys.stdout, ensure_ascii=False, indent=1)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
