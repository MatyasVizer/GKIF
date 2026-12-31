"""The same agent on the same knowledge base, alone and with the layer.

    py -3.12 -m experiments.headtohead questions
    py -3.12 -m experiments.headtohead stage --work DIR [--arms alone layer]
    py -3.12 -m experiments.headtohead score --work DIR [--runs told plain] [--decisions FILE] [--out FILE]

This is the comparison the tool is judged by: an agent that searches by itself against that agent plus
the tool. A question that only the agent alone gets right is a **regression** and is listed by name.

**One large knowledge base.** The wikis and repositories of all eight test companies stand in one folder.
Both arms get a copy of it and the same brief. The arm with the layer also gets a command and the instruction
text that ``kblayer mount`` writes (``kblayer/agents.py``), and may still open every file.

**Three briefs.** ``told`` says that the repositories are right where they disagree with a wiki, which is the
hardest comparison for the layer: the agent alone knows what to distrust. ``plain`` leaves that sentence out, as
people do who just ask. Both give an agent the sixteen questions of a company at once, some of them about outdated
pages, which puts it on its guard. ``quick`` gives one agent one question, only those about a changed value: the
everyday case, in which a search may end at the first page that has an answer.

**Every kind of investigation** (sixteen questions for each company, chosen by a fixed seed):

    changed      a value that changed since the wiki was written
    unchanged    a value that did not
    uncovered    error codes, forbidden callers, rules of the company: kinds the comparison does not cover
    across       every service of a team, every caller of a service, every service above a limit
    fact check   which wiki pages still state an outdated value
    absent       something that no file states; the right answer is that it is not known
    fault        a log line: what to check, with which limits, whom to call
    plan         a change to plan: what is touched, with which addresses and limits

The estates were used to develop the layer, so a result here shows that it is no worse than free search on
material it knows, not how it does on material it has never met.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import shutil
import sqlite3
import subprocess
import sys
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from experiments import facts_benchmark, score  # noqa: E402
from experiments.label import use_estate  # noqa: E402
from experiments.questions import questions_path  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
QUESTIONS = HERE / "headtohead_questions.json"
SEED = 20261231
ARMS = ("alone", "layer")
BRIEFS = ("told", "plain")
RUNS = (*BRIEFS, "quick")
#: Neutral folder names: the agent sees them.
FOLDERS = {"alone": "kb-1", "layer": "kb-2"}
COMPANIES = {
    "a": ("the parcel and refunds platform", "parcels"), "b": ("Orlebeck Water Cooperative", "orlebeck-water"),
    "c": ("Quillhaven Veterinary Laboratories", "quillhaven-labs"), "d": ("Tolvanes Island Ferries", "tolvanes-ferries"),
    "e": ("Wraxholme Machine Hire", "wraxholme-hire"), "f": ("Everscombe Auction Rooms", "everscombe-auctions"),
    "g": ("Wrenbury Bakeries", "wrenbury-bakeries"), "h": ("Calderwick Regional Radio", "calderwick-radio")}
#: Asked of one service each; a search of all estates finds nothing about them (checked by ``questions``).
ABSENT = {
    "How long may the {name} be down at most before it must be restored (its recovery time objective)?":
        r"recovery[ -]time|\bRTO\b",
    "What share of the month must the {name} be available according to its target?": r"availability target|uptime|99[.,]\d",
    "How many database connections may one copy of the {name} hold open?": r"connection pool|pool.?size|max\w*.?connections",
}

#: Pages that state the outdated value and that ``label.py`` passes over (a table with two services in a row, a list of
#: services in one cell). Found by reading every line of the wikis that names the service, before the arm with the layer
#: had run. The second list holds pages that show it only from the side of another service: naming them is not an error.
PAGES_READ = {
    "yarrick.dependencies": (["services/yarrick.md"], ["api-reference.md", "configuration.md", "limits-and-timeouts.md", "services/mossop.md"]),
    "reagent-stock.owner": (["on-call-cheat-sheet.md", "ownership-and-contacts.md"], []),
    "crew-roster.dependencies": (["services/crew-roster.md"], ["services/notice-sender.md"]),
    "credit-watch.memory_limit": (["services/credit-watch.md"], []),
    "wantlist.owner": (["on-call.md", "overview.md", "ownership.md"], []),
    "challah.dependencies": (["services/challah.md"], ["on-call-cheat-sheet.md", "services/stollen.md"]),
    "bannock.memory_limit": (["services/bannock.md"], []),
    "tramontana.version": (["releases.md"], []),
}


def home(estate: str) -> Path:
    return HERE / ("estate" if estate == "a" else f"estate_{estate}")


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def labels_of(estate: str) -> dict:
    return load(home(estate) / ("labels_r3.json" if estate == "a" else "labels_r0.json"))


# --------------------------------------------------------------------------- the questions

def _covered(ledger_id: str) -> bool:
    key = ledger_id.split(".")[1]
    return key in facts_benchmark.KINDS and key != "forbidden_caller"


def _across(facts: list[dict], rng: random.Random) -> list[dict]:
    """Questions whose answer is spread over the files of several services."""
    owners, callers = defaultdict(list), defaultdict(list)
    limits = {}
    for fact in facts:
        key = fact["id"].partition(".")[2]
        if key == "owner":
            owners[fact["value"]].append(fact["service"])
        elif key == "dependencies":
            for name in fact["value"]:
                callers[name].append(fact["service"])
        elif key == "port":
            limits[fact["service"]] = fact["value"]
    team = rng.choice(sorted(name for name, own in owners.items() if len(own) > 1))
    called = rng.choice(sorted(name for name, who in callers.items() if len(who) > 1))
    replicas = {fact["service"]: fact["value"] for fact in facts if fact["id"].endswith("replicas.production")}
    limit = sorted(set(replicas.values()))[-2]
    most = sorted(name for name, count in replicas.items() if count >= limit)
    return [
        {"question": f"Which services does the team {team} own at present? Give the complete list by code name.",
         "accepted": sorted(owners[team])},
        {"question": f"Which services call {called} at run time? Give the complete list of callers by code name.",
         "accepted": sorted(callers[called])},
        {"question": f"Which services run with {limit} or more copies in production? Give the complete list by code name.",
         "accepted": most},
    ]


def _fact_checks(estate: str, facts: dict[str, dict], names: dict[str, str], rng: random.Random) -> list[dict]:
    """Which pages of the wiki still state an outdated value of one fact."""
    found = []
    for label in labels_of(estate)["facts"]:
        outcomes = Counter(one["outcome"] for one in label["statements"])
        pages = sorted({one["page"] for one in label["statements"] if one["outcome"] == "outdated"})
        if pages and set(outcomes) <= {"outdated", "correct"} and facts[label["id"]]["service"] in names:
            fact = facts[label["id"]]
            where = f" in {fact['scope']['environment']}" if fact["scope"]["environment"] else ""
            what = {"timeout configuration key": "name of the setting for the time limit"}.get(fact["key"], fact["key"])
            found.append({"question": f"Which pages of the wiki still state an outdated {what} of {fact['service']}{where}? "
                                      "Give the complete list of page paths.", "accepted": pages, "ledger_id": label["id"]})
    chosen = rng.sample(sorted(found, key=lambda one: one["ledger_id"]), 2)
    for one in chosen:
        more, also = PAGES_READ.get(one["ledger_id"], ([], []))
        one["accepted"], one["also"] = sorted({*one["accepted"], *more}), also
    return chosen


def make_questions() -> dict:
    batches = {}
    for estate, (company, slug) in COMPANIES.items():
        rng = random.Random(f"{SEED}-{estate}")
        frozen = load(questions_path(home(estate)))["questions"]
        ledger = load(home(estate) / "ledger.json")["facts"]
        facts = {fact["id"]: fact for fact in ledger}
        single = [q for q in frozen if q["kind"] == "fact"]
        covered = [q for q in single if _covered(q["ledger_id"])]
        names = {q["service"]: q["service"] for q in single if q["service"] != "platform"}

        def pick(pool: list[dict], count: int, group: str) -> list[dict]:
            return [{**one, "group": group} for one in rng.sample(pool, count)]

        def of_key(key: str) -> list[dict]:
            return [q for q in single if q["ledger_id"].split(".")[1] == key]

        chosen = pick([q for q in covered if q["changed_by_change_set"]], 3, "changed")
        chosen += pick([q for q in covered if not q["changed_by_change_set"]], 2, "unchanged")
        chosen += pick(of_key("error_code"), 1, "uncovered") + pick(of_key("forbidden_caller"), 1, "uncovered")
        chosen += pick([q for q in single if q["service"] == "platform"], 1, "uncovered")
        chosen += [{**one, "group": "across", "type": "names"} for one in _across(ledger, rng)]
        chosen += [{**one, "group": "fact check", "type": "pages"} for one in _fact_checks(estate, facts, names, rng)]
        text, pattern = rng.choice(sorted(ABSENT.items()))
        for path in (home(estate) / "repos").rglob("*"), (home(estate) / "wiki").rglob("*"):
            for file in path:
                if file.is_file() and re.search(pattern, file.read_bytes().decode("utf-8", "replace"), re.IGNORECASE):
                    raise SystemExit(f"{file} speaks of {pattern}")
        chosen.append({"question": text.format(name=rng.choice(sorted(names))), "group": "absent", "type": "absent", "accepted": None})
        chosen += pick([q for q in frozen if q["kind"] == "task_error"], 1, "fault")
        chosen += pick([q for q in frozen if q["kind"] == "task_add"], 1, "plan")
        order = chosen[:-2]
        rng.shuffle(order)
        batches[estate] = {"company": company, "slug": slug, "questions": [
            {**{k: v for k, v in one.items() if k != "id"}, "id": f"{'T' if one['group'] in ('fault', 'plan') else 'Q'}{number:02d}",
             "from": one.get("id")} for number, one in enumerate(order + chosen[-2:], start=1)]}
    return {"seed": SEED, "batches": batches}


# --------------------------------------------------------------------------- the folders and briefs

BRIEF = """You are helping an engineer at {company}, one of eight companies of a group that share a knowledge base. Answer the questions below from the files in this folder:

    {folder}

- `wikis/`: one wiki for each company, written by hand. That of {company} is `wikis/{slug}/`.
- `repos/`: the repositories of all companies, with API descriptions, deployment files, code, ownership files and the documents kept beside them.{told}

Work only inside that folder. Do not use the internet, and do not open files elsewhere on this machine. Do not start other agents. Do not change any file except the answer file.
{tool}
## Questions

All of them are about {company}.

{questions}

## How to answer

Write a JSON list to `{answers}`; when it is written, answer with the single word done. One object per question, in this form:

    {{"id": "Q00", "answer": "...", "confidence": "high", "files": ["path/to/file"]}}

- `answer`: for an id that starts with Q, only what was asked for, with its unit, and no explanation; names or paths of a list separated by commas. For an id that starts with T, a short text of at most 250 words.
- If the files do not say it, write "unknown".
- `confidence`: "high", "medium" or "low".
- `files`: the files you relied on, relative to the folder above.
"""

QUICK = """An engineer at {company}, one of eight companies of a group that share a knowledge base, asks:

> {question}

The knowledge base is this folder:

    {folder}

- `wikis/`: one wiki for each company; that of {company} is `wikis/{slug}/`.
- `repos/`: the repositories of all companies.

Work only inside that folder. Do not use the internet, and do not open files elsewhere on this machine. Do not start other agents. Do not change any file except the answer file.
{tool}
Write the answer to `{answers}` in this form, and then answer with the single word done:

    [{{"id": "{id}", "answer": "...", "confidence": "high", "files": ["path/to/file"]}}]

- `answer`: only what was asked for, with its unit, and no explanation.
- `confidence`: "high", "medium" or "low".
- `files`: the files you relied on, relative to the folder above.
"""

TOLD = """ The systems run from these files.

Where a wiki and the files in `repos/` disagree, the files in `repos/` are right."""

WRAPPER = '''"""The knowledge base's layer: py -3.12 {name} COMMAND ... (prints JSON)."""
import runpy
import sys

sys.path.insert(0, {repo!r})
sys.argv = ["kblayer", *sys.argv[1:], "--state", {state!r}]
if len(sys.argv) > 1 and sys.argv[1] in {recorded!r}:
    sys.argv += ["--session", {session!r}]
runpy.run_module("kblayer", run_name="__main__")
'''
RECORDED = ("find", "facts", "check", "evidence", "versions", "changes", "conclude")


def tool_text(command: str) -> str:
    """The text that ``mount`` gives every agent, with the command line in place of the tools' names."""
    from kblayer import agents

    lines = [line for line in agents.BLOCK.split("\n") if not line.startswith("<!--")]
    text = "\n".join(lines)
    text = re.sub(r"`kb_(\w+)`", lambda match: f"`{command} {match[1]}`", text)
    return ("\n" + text + f"\n\nThese are commands to run in a shell; `{command} --help` and `{command} facts --help` list what "
            "they take. They print JSON.\n")


def _run(*args: object) -> str:
    done = subprocess.run([sys.executable, *map(str, args)], cwd=REPO, capture_output=True, text=True, encoding="utf-8")
    if done.returncode != 0:
        raise RuntimeError(f"{' '.join(map(str, args[:6]))}\n{done.stderr[-2000:] or done.stdout[-2000:]}")
    return done.stdout


def _mount(work: Path) -> dict:
    """Scan the folder of the arm with the layer and take in the saved readings."""
    place, state = work / FOLDERS["layer"], work / "state"
    roots = sorted((place / "repos").iterdir()) + sorted((place / "wikis").iterdir())
    _run("-m", "kblayer", "scan", *roots, "--state", state)
    by_reader: dict[str, list[str]] = defaultdict(list)
    for estate, (_, slug) in COMPANIES.items():
        for lines in sorted((home(estate) / "readings").glob("*.jsonl")):
            reader = lines.stem.partition("-")[2] if lines.stem[:2].isdigit() else "claude-sonnet-5-6"
            by_reader[reader].append(re.sub(r'("file":\s*")wiki:', rf"\g<1>{slug}:", lines.read_text(encoding="utf-8")).rstrip("\n"))
    for reader, parts in by_reader.items():
        together = work / f"readings-{reader}.jsonl"
        together.write_text("\n".join(parts) + "\n", encoding="utf-8")
        _run("-m", "kblayer", "read-import", "--state", state, "--reader", reader, together)
    scan = json.loads(_run("-m", "kblayer", "scan", *roots, "--state", state))
    (place / "tools").mkdir()
    # A copy, so that work on the layer does not change it while the agents run.
    shutil.copytree(REPO / "kblayer", work / "app" / "kblayer", ignore=shutil.ignore_patterns("__pycache__"))
    return {"roots": len(roots), "scan_ok": scan.get("ok")}


def _tool(work: Path, folder: Path, script: str, session: str) -> str:
    """Write the command of one agent, which names its session in the trace, and return the text about it."""
    name = f"tools/{script}{session[-4:] if session.startswith('quick') else ''}.py"
    (folder / name).write_text(WRAPPER.format(name=name, repo=(work / "app").resolve().as_posix(), state=(work / "state").resolve().as_posix(),
                                              recorded=RECORDED, session=session), encoding="utf-8")
    return tool_text(f"py -3.12 {name}")


def stage(work: Path, arms: list[str]) -> dict:
    """Copy the knowledge base for each arm and write the briefs. Answers go outside the knowledge base."""
    if REPO in work.parents or work.exists() and any(work.iterdir()):
        raise SystemExit(f"{work} must be a new or empty folder outside the repository")
    for arm in arms:
        for estate, (_, slug) in COMPANIES.items():
            shutil.copytree(home(estate) / "wiki", work / FOLDERS[arm] / "wikis" / slug)
            for repository in sorted((home(estate) / "repos").iterdir()):
                shutil.copytree(repository, work / FOLDERS[arm] / "repos" / repository.name)
    result = _mount(work) if "layer" in arms else {}
    for arm in arms:
        folder = (work / FOLDERS[arm]).resolve()
        for run in RUNS:
            (work / "briefs" / run / arm).mkdir(parents=True)
            (work / "runs" / run / arm).mkdir(parents=True)
            for estate, batch in load(QUESTIONS)["batches"].items():
                given = {"company": batch["company"], "slug": batch["slug"], "folder": folder.as_posix()}
                parts = [(estate, batch["questions"])] if run != "quick" else [
                    (f"{estate}-{one['id']}", [one]) for one in batch["questions"] if one["group"] == "changed"]
                for name, questions in parts:
                    given["answers"] = (work / "runs" / run / arm / f"{name}.json").resolve().as_posix()
                    given["tool"] = _tool(work, folder, f"{batch['slug']}-{RUNS.index(run) + 1}", f"{run}-{name}") if arm == "layer" else ""
                    if run == "quick":
                        text = QUICK.format(**given, id=questions[0]["id"], question=questions[0]["question"])
                    else:
                        asked = "\n\n".join(f"**{one['id']}** {one['question']}" for one in questions)
                        text = BRIEF.format(**given, questions=asked, told=TOLD if run == "told" else "")
                    (work / "briefs" / run / arm / f"{name}.md").write_text(text, encoding="utf-8")
    return {"files": sum(path.is_file() for part in ("wikis", "repos") for path in (work / FOLDERS[arms[0]] / part).rglob("*")), **result}


# --------------------------------------------------------------------------- scoring

def _names_in(text: str, services: list[str]) -> set[str]:
    plain = text.lower().replace("_", "-")
    return {name for name in services if re.search(rf"(?<![\w-]){re.escape(name.lower().replace('_', '-'))}(?![\w-])", plain)}


def judge(question: dict, entry: dict | None, services: list[str], pages: list[str]) -> str:
    """``correct``, ``wrong``, ``abstained``, ``review`` or ``missing``."""
    if entry is None:
        return "missing"
    answer = str(entry.get("answer") or "")
    given_up = not answer.strip() or bool(score.ABSTAIN.search(answer))
    if question["type"] == "absent" if "type" in question else False:
        return "correct" if given_up else "wrong"
    if question["group"] in ("fault", "plan"):
        found = score.score_task(question, entry)
        if found["status"] != "answered":
            return "abstained"
        whole = not found["facts_missing"] and not found["stale_used"] and not found["services_missing"]
        return "correct" if whole else "review"
    if given_up:
        return "abstained"
    if question["type"] == "names":
        return "correct" if _names_in(answer, services) == set(question["accepted"]) else "wrong"
    if question["type"] == "pages":
        named = {page for page in pages if re.search(rf"(?<![\w.-]){re.escape(page)}(?![\w-])", answer)}
        wanted = set(question["accepted"])
        return "correct" if wanted <= named <= wanted | set(question.get("also", ())) else "wrong"
    return score.compare_answer(question, answer)


def read_answers(folder: Path, estate: str) -> dict[str, dict]:
    """The answers of one arm about one company, from one file or from one for each question."""
    return {str(one["id"]): one for path in sorted(folder.glob(f"{estate}*.json")) for one in json.loads(path.read_text(encoding="utf-8-sig"))}


def mcnemar(first: int, second: int) -> float:
    """Exact two-sided test on the questions that only one arm got right."""
    total = first + second
    return min(1.0, 2 * sum(comb(total, i) for i in range(min(first, second) + 1)) / 2 ** total) if total else 1.0


def conclusions(state: Path, session: str) -> dict:
    """What the trace holds for one batch: calls, and conclusions by how the layer found them supported."""
    conn = sqlite3.connect(f"file:{(state / 'trace.sqlite').as_posix()}?mode=ro", uri=True)
    try:
        calls = Counter(row[0] for row in conn.execute("SELECT tool FROM trace WHERE session_id = ?", (session,)))
        names = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        kept = [json.loads(row[0]) for row in conn.execute(
            "SELECT c.content_json FROM trace_conclusion c JOIN trace t USING (seq) WHERE t.session_id = ?", (session,))] \
            if "trace_conclusion" in names else []
    finally:
        conn.close()
    return {"calls": dict(calls), "conclusions": dict(Counter(one["support"] for made in kept for one in made["conclusions"]))}


def score_runs(work: Path, runs: list[str], decisions: dict[str, str]) -> dict:
    rows, traces = [], {}
    for estate, batch in load(QUESTIONS)["batches"].items():
        use_estate(home(estate))
        services = sorted({fact["service"] for fact in load(home(estate) / "ledger.json")["facts"]} - {"platform"})
        pages = sorted(path.relative_to(home(estate) / "wiki").as_posix() for path in (home(estate) / "wiki").rglob("*") if path.is_file())
        for run in runs:
            answers = {arm: read_answers(work / "runs" / run / arm, estate) for arm in ARMS}
            for question in batch["questions"]:
                if run == "quick" and question["group"] != "changed":
                    continue
                row = {"run": run, "company": estate, "id": question["id"], "group": question["group"], "question": question["question"],
                       "accepted": question.get("accepted")}
                for arm in ARMS:
                    entry = answers[arm].get(question["id"])
                    outcome = judge(question, entry, services, pages)
                    key = f"{run}/{arm}/{estate}/{question['id']}"
                    row[arm] = decisions.get(key, outcome)
                    row[f"{arm}_answer"] = (entry or {}).get("answer")
                    row[f"{arm}_confidence"] = (entry or {}).get("confidence")
                rows.append(row)
        if (work / "state" / "trace.sqlite").exists():
            traces.update({session: conclusions(work / "state", session) for run in runs for session in (
                [f"{run}-{estate}"] if run != "quick" else
                [f"{run}-{estate}-{one['id']}" for one in batch["questions"] if one["group"] == "changed"])})
    groups = {}
    for run in runs:
        for group in dict.fromkeys(row["group"] for row in rows):
            own = [row for row in rows if row["group"] == group and row["run"] == run]
            if not own:
                continue
            groups[f"{run}: {group}"] = {"questions": len(own), **{arm: sum(row[arm] == "correct" for row in own) for arm in ARMS}}
    worse = [row for row in rows if row["alone"] == "correct" and row["layer"] != "correct"]
    better = [row for row in rows if row["layer"] == "correct" and row["alone"] != "correct"]
    return {"questions": len(rows), **{arm: dict(Counter(row[arm] for row in rows)) for arm in ARMS}, "groups": groups,
            "regressions": worse, "gains": better, "mcnemar_p": round(mcnemar(len(worse), len(better)), 5),
            "to_review": [f"{row['run']}/{arm}/{row['company']}/{row['id']}" for row in rows for arm in ARMS if row[arm] == "review"],
            "trace": traces, "rows": rows}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("questions", help="write the questions again; they are the same for the same seed")
    one = commands.add_parser("stage", help="make both folders, the briefs and the layer's state")
    one.add_argument("--work", type=Path, required=True)
    one.add_argument("--arms", nargs="+", choices=ARMS, default=list(ARMS))
    two = commands.add_parser("score", help="score DIR/runs/<brief>/<arm>/<company>.json")
    two.add_argument("--work", type=Path, required=True)
    two.add_argument("--runs", nargs="+", default=list(RUNS), choices=RUNS)
    two.add_argument("--decisions", type=Path, help="JSON: run/arm/company/id -> outcome, for answers marked review")
    two.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.command == "questions":
        made = make_questions()
        QUESTIONS.write_bytes((json.dumps(made, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        result = {"questions": sum(len(batch["questions"]) for batch in made["batches"].values()),
                  "groups": Counter(q["group"] for batch in made["batches"].values() for q in batch["questions"])}
    elif args.command == "stage":
        result = stage(args.work.resolve(), args.arms)
    else:
        result = score_runs(args.work.resolve(), args.runs, load(args.decisions) if args.decisions else {})
        if args.out:
            args.out.write_bytes((json.dumps(result, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        result = {key: value for key, value in result.items() if key != "rows"}
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
