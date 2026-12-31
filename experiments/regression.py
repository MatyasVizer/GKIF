"""All measurements that need no model, on the eight estates used for development, with a floor for each.

    py -3.12 -m experiments.regression [--estates a h] [--work DIR] [--out FILE] [--no-floors]

For every estate the layer scans the repositories and the wiki twice: with fixed rules only, and with the
saved lines of a reader (``readings/``). Then it is measured what becomes of every outdated line of the wiki
(``recall.py``: warned of, given to check, said to be unchecked, or **unnoticed**, which must become 0), how many
alarms are false, and what ``kb_facts`` and ``kb_find`` answer to the fact questions. The exit code is 1 when a figure
is worse than its floor in ``regression_floors.json``.

The estates were used to develop the rules. A pass says that nothing got worse, not that the layer works elsewhere.
For that there is estate I, which no rule was made for: ``--estates i``. It has no floor and is not part of the default
run. Read its totals only; whoever looks at which lines were missed turns it into a ninth development estate.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FLOORS = Path(__file__).resolve().with_name("regression_floors.json")
ESTATES = "abcdefgh"
#: Not used for any rule; measured on request only.
HELD_OUT = "i"
#: Figures of which less is better.
CEILINGS = ("unnoticed", "false_warned", "false_to_check", "wrong", "unreached")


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
    lines = json.loads(_run("-m", "experiments.recall", "--state", state, "--estate", home, "--out", place / "recall.json"))
    facts = json.loads(_run("-m", "experiments.facts_benchmark", "--state", state, "--estate", home))
    retrieval = {"find_gives_it": {}, "other_questions": 0, "other_unreached": 0}
    if labels.exists():
        retrieval = json.loads(_run("-m", "experiments.stage_report", "--state", state, "--estate", home, "--labels", labels,
                                    "--out", place / "stages.json"))["retrieval"]
    outcomes = lines["outcomes"]
    return {"outdated": lines["outdated"], "warned": outcomes["shown"], "to_check": outcomes["to check"],
            "not_checked": outcomes["not checked"], "unnoticed": lines["unnoticed"], "false_warned": lines["false_shown"],
            "false_to_check": lines["false_to_check"], "values": sum(lines["account"].values()),
            "open_values": lines["account"].get("not checked", 0), "questions": sum(facts["all"].values()) - facts["all"]["not a kind"],
            "answered": facts["all"]["right"] + facts["all"]["offered"], "wrong": facts["all"]["wrong"],
            "find_leads": retrieval["find_gives_it"].get("facts", 0), "others": retrieval["other_questions"],
            "unreached": retrieval["other_unreached"]}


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
    head = ("Estate", "Outdated lines", "Warned of", "To check", "Said to be unchecked", "Unnoticed", "False warnings", "Falsely to check", "Values not checked",
            "Facts answered", "Wrong", "find leads with it", "Other kinds not reached")
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for mode in ("rules", "reader"):
        rows = {name: row for name, row in results.items() if name.endswith(mode)}
        if not rows:
            continue
        total = {key: sum(row[key] for row in rows.values()) for key in next(iter(rows.values()))}
        for name, row in [*rows.items(), (f"all, {mode}", total)]:
            lines.append(f"| {name} | {row['outdated']} | {row['warned']} | {row['to_check']} | {row['not_checked']} | {row['unnoticed']} "
                         f"| {row['false_warned']} | {row['false_to_check']} | {row['open_values']}/{row['values']} | {row['answered']}/{row['questions']} | {row['wrong']} "
                         f"| {row['find_leads']} | {row['unreached']}/{row['others']} |")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--estates", nargs="*", default=list(ESTATES), choices=list(ESTATES + HELD_OUT))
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
