"""Prepare neutral folders for the language-model workers and bring their work back.

A worker that sees a path such as ``experiments/estate`` or the ledger beside its files is not a fair
test. This script copies only the permitted files into a folder outside this repository.

    py -3.12 experiments/workspace.py writer      DEST              originals, for round 0
    py -3.12 experiments/workspace.py maintainer  DEST              the present wiki only, for rounds 1 to 3
    py -3.12 experiments/workspace.py collect     DEST --round N    copy DEST/wiki back and snapshot it as rN
    py -3.12 experiments/workspace.py arm --arm L --round 3 DEST    files for one arm of the test

All of them take --estate FOLDER; the default is experiments/estate.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.estate_gen import ESTATE_DIR, data_of  # noqa: E402

HERE = Path(__file__).resolve().parent
REPOSITORY = HERE.parent
ARMS = ("O", "W", "V", "L", "T", "D")
KB_SCRIPT = '''"""Runs the layer on this folder: py -3.12 tools/kb.py COMMAND ..."""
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


def prepare_destination(dest: Path) -> Path:
    """The folder must be new or empty, and outside this repository."""
    dest = dest.resolve()
    if dest == REPOSITORY or REPOSITORY in dest.parents:
        raise SystemExit(f"{dest} is inside this repository. Choose a folder outside it.")
    if dest.exists() and any(dest.iterdir()):
        raise SystemExit(f"{dest} is not empty.")
    dest.mkdir(parents=True, exist_ok=True)
    return dest


def without_declared_sources(text: str) -> str:
    """Remove ``origin`` and ``derived_from`` from front matter, as in a wiki that never declared them."""
    match = re.match(r"---\r?\n(.*?\n)---\r?\n", text, re.S)
    if not match:
        return text
    kept, skipping = [], False
    for line in match[1].splitlines(keepends=True):
        if re.match(r"(origin|derived_from)\s*:", line):
            skipping = True
        elif not skipping or re.match(r"\w", line):
            skipping = False
            kept.append(line)
    return "---\n" + "".join(kept) + "---\n" + text[match.end():]


def stage_arm(arm: str, wiki: Path, dest: Path, strip_declared: bool, estate: Path = ESTATE_DIR) -> None:
    if arm != "W":
        shutil.copytree(estate / "repos", dest / "repos")
    if arm != "O":
        if not list(wiki.rglob("*.md")):
            raise SystemExit(f"No wiki pages in {wiki}")
        shutil.copytree(wiki, dest / "wiki")
        if strip_declared:
            for page in (dest / "wiki").rglob("*.md"):
                page.write_bytes(without_declared_sources(page.read_bytes().decode("utf-8-sig")).encode("utf-8"))
    if arm == "L":
        shutil.copytree(REPOSITORY / "kblayer", dest / "tools" / "kblayer", ignore=shutil.ignore_patterns("__pycache__"))
        (dest / "tools" / "kb.py").write_text(KB_SCRIPT, encoding="utf-8")
        print("Before the agents start, run in that folder: py -3.12 tools/kb.py scan repos wiki")


def collect(source: Path, round_number: int, estate: Path = ESTATE_DIR) -> int:
    """Replace the present wiki with the worker's result and keep a snapshot. Returns the page count."""
    pages = list((source / "wiki").rglob("*.md"))
    if not pages:
        raise SystemExit(f"No Markdown pages in {source / 'wiki'}")
    snapshot = estate / "wiki_rounds" / f"r{round_number}"
    if snapshot.exists():
        raise SystemExit(f"{snapshot} already exists. A round is not overwritten.")
    if (estate / "wiki").exists():
        shutil.rmtree(estate / "wiki")
    shutil.copytree(source / "wiki", estate / "wiki")
    shutil.copytree(source / "wiki", snapshot)
    return len(pages)


def worker_brief(name: str, dest: Path, estate: Path) -> str:
    """A pipeline brief with the workspace path and the company's particulars filled in."""
    data = data_of(estate)
    text = (HERE / "pipeline" / name).read_text(encoding="utf-8")
    for key, value in {"workspace": dest.as_posix(), "company": data.COMPANY,
                       "services": getattr(data, "SERVICE_COUNT", "ten"),
                       "repositories": getattr(data, "REPOSITORY_COUNT", "five"),
                       "shared_docs": getattr(data, "SHARED_DOCS", "platform-docs"),
                       "example_title": getattr(data, "EXAMPLE_TITLE", "Refund service")}.items():
        text = text.replace("{" + key + "}", value)
    return text


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("writer", "maintainer", "collect", "arm"))
    parser.add_argument("dest", type=Path)
    parser.add_argument("--round", type=int)
    parser.add_argument("--estate", type=Path, default=ESTATE_DIR)
    parser.add_argument("--arm", choices=ARMS)
    parser.add_argument("--strip-declared", action="store_true",
                        help="remove origin and derived_from from wiki pages; use it for all arms or for none")
    args = parser.parse_args()
    if args.action == "collect":
        if args.round is None:
            parser.error("collect needs --round")
        print(f"{collect(args.dest, args.round, args.estate)} pages kept as round {args.round}")
        return 0
    if args.action == "arm" and (args.arm is None or args.round is None):
        parser.error("arm needs --arm and --round")
    dest = prepare_destination(args.dest)
    if args.action == "arm":
        stage_arm(args.arm, args.estate / "wiki_rounds" / f"r{args.round}", dest, args.strip_declared, args.estate)
        return 0
    if args.action == "writer":
        shutil.copytree(args.estate / "repos", dest / "repos")
        (dest / "wiki").mkdir()
        brief = "round0_brief.md"
    else:
        shutil.copytree(args.estate / "wiki", dest / "wiki")
        brief = "roundN_brief.md"
    print(worker_brief(brief, dest, args.estate))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
