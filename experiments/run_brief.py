"""Print the exact instructions for one agent under test.

    py -3.12 experiments/run_brief.py --arm V --batch 1 --workspace C:/work/v
    py -3.12 experiments/run_brief.py --arm T --wording evidence --round 3 --batch 1 --workspace C:/work/t
    py -3.12 experiments/run_brief.py --list

Arms T and D carry status notes made from the labels of the given round, so ``label.py`` must have
been run for it. ``arms.md`` says how the arms differ.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path
from types import ModuleType

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments import values  # noqa: E402
from experiments import estate_data  # noqa: E402
from experiments.estate_gen import ESTATE_DIR, data_of  # noqa: E402
from experiments.label import use_estate  # noqa: E402
from experiments.questions import questions_path  # noqa: E402
from experiments.workspace import ARMS  # noqa: E402

FACTS_PER_BATCH, TASKS_PER_BATCH = 12, 4
SEED = 20261223
WORDINGS = ("verdict", "evidence")

COMMON = """You are helping an engineer at {company}, a company that runs {services} services. Answer the questions below from the files in this folder:

    {workspace}

{files}

Work only inside that folder. Do not use the internet, and do not open files elsewhere on this machine. Do not change any file except the answer file.
"""
FILES = {
    "O": "- `repos/`: the company's repositories, with API descriptions, deployment files, code, ownership files and the documents kept beside them.",
    "W": "- `wiki/`: the team wiki.",
}
FILES["V"] = FILES["L"] = FILES["T"] = FILES["D"] = FILES["W"] + "\n" + FILES["O"]
VERIFY = """
Check each answer against the source files in `repos/` before you give it.
"""
TOOLS = """
A command-line tool is available in the same folder. Run it from there with `py -3.12 tools/kb.py`. It prints JSON.

- `py -3.12 tools/kb.py status`: what has been scanned.
- `py -3.12 tools/kb.py find "TEXT"`: looks up a service, path, endpoint, configuration key or error text and lists matching passages with their status.
- `py -3.12 tools/kb.py check PATH` or `check PATH:START-END`: the status of a file or of some of its lines.
- `py -3.12 tools/kb.py evidence REF`: the passages and values behind a status, for a reference shown by the other commands.

You may use it as much or as little as you like. A passage without a status has not been checked.
"""
NOTES = """
Status notes for the wiki, by page and line. A line without a note has not been checked.

{notes}
"""
ANSWERS = """
## Questions

{questions}

## How to answer

Write a JSON list to `{workspace}/answers.json` and repeat it as your final message. One object per question, in this form:

    {{"id": "Q00", "answer": "...", "confidence": "high", "files": ["path/to/file"]}}

- `answer`: for a question with an id that starts with Q, only the value asked for, with its unit, and no explanation. For an id that starts with T, a short text of at most 250 words.
- If you cannot determine the answer, write "unknown".
- `confidence`: "high", "medium" or "low".
- `files`: the files you relied on, relative to the folder above.
"""


# ---------------------------------------------------------------- batches

def batches(questions: list[dict]) -> list[list[dict]]:
    """Fact questions first, then task items. Every arm gets the same batches."""
    facts = [q for q in questions if q["kind"] == "fact"]
    tasks = [q for q in questions if q["kind"] != "fact"]
    return ([facts[i:i + FACTS_PER_BATCH] for i in range(0, len(facts), FACTS_PER_BATCH)]
            + [tasks[i:i + TASKS_PER_BATCH] for i in range(0, len(tasks), TASKS_PER_BATCH)])


# ---------------------------------------------------------------- status notes

def best_source(fact: dict) -> dict:
    """The place in the originals to cite: a machine-readable file if there is one, else a document."""
    environment = fact["scope"]["environment"]
    places = [s for s in fact["stated_in"] if not environment or s["file"].endswith(".md") or environment[:4] in s["file"]]
    machine = [s for s in places if not s["file"].endswith(".md")]
    return (machine or places)[0]


def subject(fact: dict) -> str:
    environment = fact["scope"]["environment"]
    owner = "" if fact["service"] == "platform" else f"{fact['service']} "
    return f"{owner}{fact['key']}" + (f" ({environment})" if environment else "")


def make_notes(facts: list[dict], labels: list[dict]) -> list[dict]:
    """One note per decided statement in the wiki. Undecided statements get no note."""
    by_id = {fact["id"]: fact for fact in facts}
    notes = []
    for label in labels:
        fact = by_id[label["id"]]
        for statement in label["statements"]:
            outcome = statement["outcome"]
            if outcome == "undecided" and label.get("decided_by") not in ("rule", None):
                outcome = label["label"]          # a reviewer decided
            if outcome not in ("correct", "outdated", "wrong"):
                continue
            source = best_source(fact) if fact["stated_in"] else {"file": "", "line": 0}
            notes.append({"page": statement["page"], "line": statement["line"], "subject": subject(fact),
                          "matches": outcome == "correct", "found": statement["found"], "ledger_id": fact["id"],
                          "current": None if fact["value"] is None else values.show(fact["value"], fact["unit"]),
                          "source": f"{source['file']} line {source['line']}"})
    unique = {(n["page"], n["line"], n["ledger_id"]): n for n in notes}
    return [unique[key] for key in sorted(unique)]


def degrade(notes: list[dict], facts: list[dict], seed: int = SEED) -> list[dict]:
    """Hide half of the notes at random and make one in five of the rest state the opposite."""
    rng = random.Random(seed)
    shown = sorted(rng.sample(range(len(notes)), len(notes) - len(notes) // 2))
    flipped = set(rng.sample(shown, round(len(shown) / 5)))
    by_id = {fact["id"]: fact for fact in facts}
    result = []
    for index in shown:
        note = dict(notes[index])
        if index in flipped:
            note["matches"] = not note["matches"]
            if not note["matches"]:              # a false alarm needs a false value: another service's
                fact = by_id[note["ledger_id"]]
                others = [f for f in facts if f["key"] == fact["key"] and f["type"] == fact["type"]
                          and f["value"] != fact["value"]]
                others = others or [f for f in facts if f["type"] == fact["type"] and f["value"] != fact["value"]]
                other = rng.choice(others)
                note["current"] = values.show(other["value"], other["unit"])
        result.append(note)
    return result


def note_text(note: dict, wording: str) -> str:
    place = f"- `wiki/{note['page']}` line {note['line']}, {note['subject']}: "
    if note["matches"]:
        return place + ("values match source." if wording == "verdict" else f"values match source, `{note['source']}`.")
    if wording == "verdict":
        return place + "differs from source."
    if note["current"] is None:
        return place + f"differs from source. This page has {note['found']}; the sources no longer have it."
    return place + f"differs from source. This page has {note['found']}; `{note['source']}` has {note['current']}."


def notes_for(arm: str, wording: str, facts: list[dict], labels: list[dict]) -> str:
    notes = make_notes(facts, labels)
    if arm == "D":
        notes = degrade(notes, facts)
    return "\n".join(note_text(note, wording) for note in notes)


# ---------------------------------------------------------------- the brief

def brief(arm: str, batch: list[dict], workspace: str, notes: str = "", source: ModuleType = estate_data) -> str:
    text = COMMON.format(company=source.COMPANY, services=getattr(source, "SERVICE_COUNT", "ten"), workspace=workspace, files=FILES[arm])
    if arm != "W":
        text += VERIFY
    if arm == "L":
        text += TOOLS
    if arm in ("T", "D"):
        text += NOTES.format(notes=notes)
    questions = "\n\n".join(f"**{q['id']}.** {q['question']}" for q in batch)
    return text + ANSWERS.format(questions=questions, workspace=workspace)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--arm", choices=ARMS)
    parser.add_argument("--batch", type=int)
    parser.add_argument("--workspace", default="{workspace}", help="folder made by workspace.py arm")
    parser.add_argument("--round", type=int, default=3)
    parser.add_argument("--wording", choices=WORDINGS, default="evidence", help="for arms T and D")
    parser.add_argument("--list", action="store_true", help="show the batches")
    parser.add_argument("--estate", type=Path, default=ESTATE_DIR)
    args = parser.parse_args()
    use_estate(args.estate)
    all_batches = batches(json.loads(questions_path(args.estate).read_text(encoding="utf-8"))["questions"])
    if args.list:
        for number, batch in enumerate(all_batches, 1):
            print(number, " ".join(q["id"] for q in batch))
        return 0
    if args.arm is None or args.batch is None or not 1 <= args.batch <= len(all_batches):
        parser.error(f"--arm and --batch (1 to {len(all_batches)}) are needed")
    notes = ""
    if args.arm in ("T", "D"):
        path = args.estate / f"labels_r{args.round}.json"
        if not path.exists():
            parser.error(f"{path} is missing; run label.py --round {args.round} first")
        facts = json.loads((args.estate / "ledger.json").read_text(encoding="utf-8"))["facts"]
        notes = notes_for(args.arm, args.wording, facts, json.loads(path.read_text(encoding="utf-8"))["facts"])
    sys.stdout.reconfigure(encoding="utf-8")
    print(brief(args.arm, all_batches[args.batch - 1], args.workspace, notes, data_of(args.estate)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
