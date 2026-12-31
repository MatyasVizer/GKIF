"""All measurements that need no model, on all eight estates, with a floor for each.

    py -3.12 -m experiments.regression [--estates a h] [--work DIR] [--out FILE] [--no-floors]

For every estate the layer scans the repositories and the wiki twice: with fixed rules only, and with the
saved lines of a reader (``readings/``). Then it is measured how many outdated statements carry a shown
finding, how many findings are shown at all, what ``kb_facts`` and ``kb_find`` answer to the fact questions, and at
which stage the rest was lost. The exit code is 1 when a figure is worse than its floor in ``regression_floors.json``.

The estates were used to develop the rules. A pass says that nothing got worse, not that the layer works elsewhere.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FLOORS = Path(__file__).resolve().with_name("regression_floors.json")
ESTATES = "abcdefgh"
#: Figures of which less is better.
CEILINGS = ("wrong", "shown", "unreached")


def folder(estate: str) -> Path:
    return REPO / "experiments" / ("estate" if estate == "a" else f"estate_{estate}")


def _run(*args: object) -> str:
    done = subprocess.run([sys.executable, *map(str, args)], cwd=REPO, capture_output=True, text=True, encoding="utf-8")
    if done.returncode != 0:
        raise RuntimeError(f"{' '.join(map(str, args[:6]))}\n{done.stderr[-2000:] or done.stdout[-2000:]}")
    return done.stdout


def measure(estate: str, with_reader: bool, work: Path) -> dict:
    home = folder(estate)
    place = work / f"{estate}-{'reader' if with_reader else 'rules'}"
    state = place / "state"
    shutil.rmtree(place, ignore_errors=True)
    roots = sorted(path for path in (home / "repos").iterdir() if path.is_dir()) + [home / "wiki"]
    _run("-m", "kblayer", "scan", *roots, "--state", state)
    if with_reader:
        for lines in sorted((home / "readings").glob("*.jsonl")):
            reader = lines.stem.partition("-")[2] if lines.stem[:2].isdigit() else "claude-sonnet-5-6"
            _run("-m", "kblayer", "read-import", "--state", state, "--reader", reader, lines)
        _run("-m", "kblayer", "scan", *roots, "--state", state)
    labels = home / ("labels_r3.json" if estate == "a" else "labels_r0.json")
    found = json.loads(_run("-m", "experiments.detector_eval", "--state", state, "--labels", labels, "--bad", "outdated"))
    facts = json.loads(_run("-m", "experiments.facts_benchmark", "--state", state, "--estate", home))
    stages = json.loads(_run("-m", "experiments.stage_report", "--state", state, "--estate", home, "--labels", labels, "--out", place / "stages.json"))
    asked = stages["retrieval"]["find_gives_it"]
    return {"outdated": found["recall"]["of"], "caught": found["recall"]["caught"], "shown": found["shown_findings"],
            "on_correct": found["false_alarms"], "questions": sum(facts["all"].values()) - facts["all"]["not a kind"],
            "answered": facts["all"]["right"] + facts["all"]["offered"], "wrong": facts["all"]["wrong"],
            "find_leads": asked.get("facts", 0), "others": stages["retrieval"]["other_questions"],
            "unreached": stages["retrieval"]["other_unreached"], "lost_at": stages["detection"]["lost_at"]}


def compare(results: dict[str, dict], floors: dict[str, dict]) -> list[str]:
    """What is worse than its floor."""
    worse = []
    for name, limits in floors.items():
        for figure, limit in limits.items():
            if name not in results:
                continue
            value = results[name][figure]
            if value > limit if figure in CEILINGS else value < limit:
                worse.append(f"{name}: {figure} is {value}, {'at most' if figure in CEILINGS else 'at least'} {limit} is needed")
    return worse


def table(results: dict[str, dict]) -> str:
    head = ("Estate", "Outdated caught", "Shown", "On correct lines", "Facts answered", "Wrong", "find leads with it", "Other kinds not reached", "Lost at")
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for mode in ("rules", "reader"):
        rows = {name: row for name, row in results.items() if name.endswith(mode)}
        if not rows:
            continue
        total = {key: sum(row[key] for row in rows.values()) for key in next(iter(rows.values())) if key != "lost_at"}
        total["lost_at"] = dict(sum((Counter(row["lost_at"]) for row in rows.values()), Counter()))
        for name, row in [*rows.items(), (f"all, {mode}", total)]:
            lost = ", ".join(f"{stage} {count}" for stage, count in row["lost_at"].items() if count) or "-"
            lines.append(f"| {name} | {row['caught']}/{row['outdated']} | {row['shown']} | {row['on_correct']} | {row['answered']}/{row['questions']} "
                         f"| {row['wrong']} | {row['find_leads']} | {row['unreached']}/{row['others']} | {lost} |")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--estates", nargs="*", default=list(ESTATES), choices=list(ESTATES))
    parser.add_argument("--work", type=Path, help="keep the states here; default: a temporary folder")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--no-floors", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temporary:
        work = (args.work or Path(temporary)).resolve()
        jobs = [(estate, with_reader) for with_reader in (False, True) for estate in args.estates]
        with ThreadPoolExecutor(args.workers) as pool:
            measured = list(pool.map(lambda job: measure(*job, work), jobs))
    results = {f"{estate}-{'reader' if with_reader else 'rules'}": row for (estate, with_reader), row in zip(jobs, measured)}
    if args.out:
        args.out.write_bytes((json.dumps(results, indent=1) + "\n").encode("utf-8"))
    print(table(results))
    worse = [] if args.no_floors or not FLOORS.exists() else compare(results, json.loads(FLOORS.read_text(encoding="utf-8")))
    print("\n" + ("\n".join(["Worse than the floor:", *worse]) if worse else "No figure is below its floor." if not args.no_floors else ""))
    return 1 if worse else 0


if __name__ == "__main__":
    raise SystemExit(main())
