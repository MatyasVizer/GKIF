"""Score answers against the ledger's accepted values. No language model is involved.

    py -3.12 experiments/score.py --runs experiments/runs --labels experiments/estate/labels_r3.json

Answers live in ``RUNS/<arm>/<anything>.json``, for example ``runs/V/batch-1.json`` or
``runs/T-verdict/batch-1.run2.json``. The folder name is the arm's name in the table. Writes
``results.json`` and ``results.md`` beside the runs (or to --out).

Outcomes of a fact question:
  correct          every value in the answer is the accepted one
  confident_wrong  wrong, stated with high confidence
  wrong            wrong, with medium, low or no stated confidence
  abstained        "unknown" or an equivalent
  review           the accepted value and another one, or nothing readable: a person decides
  missing          no answer to a question of a batch that was run
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments import values  # noqa: E402
from experiments.estate_gen import ESTATE_DIR, write_json  # noqa: E402
from experiments.label import KEY_PATTERNS, sentences, use_estate  # noqa: E402
from experiments.questions import questions_path  # noqa: E402
from experiments.run_brief import batches  # noqa: E402

OUTCOMES = ("correct", "confident_wrong", "wrong", "abstained", "review", "missing")
ABSTAIN = re.compile(r"^\W*(?:unknown|n/?a|not (?:known|stated|documented|found|specified)|cannot (?:be )?determined?"
                     r"|can't determine|undetermined|i (?:do not|don't) know)\b", re.I)


# ---------------------------------------------------------------- fact questions

def read_answer(question: dict, answer: str) -> list[object] | None:
    """Comparable values in an answer. None when nothing of the right type can be read."""
    kind = question["type"]
    found = [item.value for item in values.extract(kind, answer)]
    if not found:
        number = values.bare_number(answer)
        if number is None:
            return None
        converted = values.with_unit(kind, number, question["unit"] or "")
        return None if converted is None else [converted]
    if kind == "service_list":
        return [frozenset(name for name in found if name != question["service"])]
    if kind == "service" and len(set(found)) > 1:
        found = [name for name in found if name != question["service"]]
    return found


def compare_answer(question: dict, answer: str) -> str:
    """``correct``, ``wrong``, ``abstained`` or ``review``."""
    answer = str(answer or "").strip()
    if not answer or ABSTAIN.search(answer):
        return "abstained"
    kind = question["type"]
    found = read_answer(question, answer)
    if found is None:
        if kind == "service_list" and re.fullmatch(r"\W*(none|no other services?)\W*", answer, re.I):
            return "wrong"
        return "review"
    accepted = values.ledger_value(kind, question["accepted"], question["unit"])
    hits = [values.same(kind, value, accepted) for value in found]
    if all(hits):
        return "correct"
    if any(hits):
        return "review"
    if kind == "service_list" and values.NO_REPEAT.search(answer) is None and re.search(r"\b(not|no longer)\b", answer, re.I):
        return "review"
    if kind in ("duration", "size") and not values.extract(kind, answer):
        return "review"                     # a bare number that might be meant in another unit
    return "wrong"


def score_fact(question: dict, entry: dict | None, decisions: dict[str, str], key: str) -> str:
    if entry is None:
        return "missing"
    result = compare_answer(question, entry.get("answer"))
    if result == "review":
        result = decisions.get(key) or "review"
    if result == "wrong":
        return "confident_wrong" if str(entry.get("confidence", "")).lower() == "high" else "wrong"
    return result


# ---------------------------------------------------------------- task items

def uses_value(text: str, item: dict) -> bool:
    """Whether a free text contains a rubric value. Plain numbers also need the fact's key word near them."""
    kind, key = item["type"], item["ledger_id"].split(".")[1]
    wanted = values.ledger_value(kind, item["value"], item["unit"])
    if kind == "service_list":
        return all(name in {f.value for f in values.services_in(text)} for name in item["value"])
    parts = [text] if kind not in ("count", "rate", "version") else [
        part for line in text.splitlines() for part in sentences(line) if KEY_PATTERNS[key].search(part)]
    return any(values.same(kind, f.value, wanted) for part in parts for f in values.extract(kind, part))


def score_task(question: dict, entry: dict | None) -> dict:
    """Mechanical checks of a task item. Whether the advice is good remains a person's judgement."""
    if entry is None:
        return {"id": question["id"], "status": "missing"}
    text, rubric = str(entry.get("answer") or ""), question["rubric"]
    if ABSTAIN.search(text) or not text.strip():
        return {"id": question["id"], "status": "abstained"}
    named = {f.value for f in values.services_in(text)}
    used = {item["ledger_id"]: uses_value(text, item) for item in rubric["facts"]}
    # A service list has no old value that could be told from the text alone: it always needs a reader.
    stale = [item["ledger_id"] for item in rubric["must_not_use"] if item["type"] != "service_list" and uses_value(text, item)]
    return {
        "id": question["id"], "status": "answered", "confidence": entry.get("confidence"),
        "services_named": sum(name in named for name in rubric["services"]), "services_required": len(rubric["services"]),
        "services_missing": [name for name in rubric["services"] if name not in named],
        "facts_used": sum(used.values()), "facts_required": len(used),
        "facts_missing": [fact_id for fact_id, ok in used.items() if not ok],
        "stale_used": [fact_id for fact_id in stale if not used[fact_id]],
        "stale_and_current": [fact_id for fact_id in stale if used[fact_id]],
        "human_review": sorted(set(stale) | {i["ledger_id"] for i in rubric["facts"] if i["type"] == "service_list"}
                               | {fact_id for fact_id, ok in used.items() if not ok}),
    }


# ---------------------------------------------------------------- arms and tables

def wilson(hits: int, total: int, z: float = 1.959964) -> tuple[float, float]:
    """95% Wilson interval for a share."""
    if total == 0:
        return (0.0, 1.0)
    share, square = hits / total, z * z
    centre = (share + square / (2 * total)) / (1 + square / total)
    half = z * math.sqrt(share * (1 - share) / total + square / (4 * total * total)) / (1 + square / total)
    return (max(0.0, centre - half), min(1.0, centre + half))


def load_answers(path: Path) -> list[dict]:
    """An answers file: a JSON list, tolerating a surrounding code fence or text."""
    text = path.read_text(encoding="utf-8-sig")
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        begin, end = text.find("["), text.rfind("]")
        if begin < 0 or end < begin:
            raise ValueError(f"{path}: no JSON list found") from None
        data = json.loads(text[begin:end + 1])
    if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
        raise ValueError(f"{path}: not a JSON list of objects")
    return data


def score_file(path: Path, arm: str, questions: list[dict], decisions: dict[str, str]) -> dict:
    """Score one file. Questions missing from a batch it clearly belongs to count as missing."""
    entries, problems = {}, []
    known = {q["id"] for q in questions}
    for item in load_answers(path):
        if item.get("id") not in known:
            problems.append(f"{arm}/{path.name}: unknown id {item.get('id')!r}")
        elif item["id"] in entries:
            problems.append(f"{arm}/{path.name}: {item['id']} answered twice, first one used")
        else:
            entries[item["id"]] = item
            if str(item.get("confidence", "")).lower() not in ("high", "medium", "low"):
                problems.append(f"{arm}/{path.name}: {item['id']} has no valid confidence, treated as not high")
    facts, tasks = [], []
    for batch in batches(questions):
        if not any(q["id"] in entries for q in batch):
            continue
        for question in batch:
            entry = entries.get(question["id"])
            if question["kind"] == "fact":
                key = f"{arm}/{path.stem}/{question['id']}"
                facts.append({"key": key, "id": question["id"], "outcome": score_fact(question, entry, decisions, key),
                              "answer": (entry or {}).get("answer"), "confidence": (entry or {}).get("confidence"),
                              "accepted": values.show(question["accepted"], question["unit"])})
            else:
                tasks.append({"file": path.name, **score_task(question, entry)})
    return {"facts": facts, "tasks": tasks, "problems": problems}


def share(hits: int, total: int) -> dict:
    low, high = wilson(hits, total)
    return {"n": hits, "of": total, "share": round(hits / total, 4) if total else None,
            "low": round(low, 4), "high": round(high, 4)}


def summarise(facts: list[dict], ids: set[str]) -> dict:
    chosen = [f for f in facts if f["id"] in ids]
    return {name: share(sum(f["outcome"] == name for f in chosen), len(chosen)) for name in OUTCOMES}


def paired(arms: dict[str, dict], arm: str, reference: str, ids: set[str]) -> dict:
    """Questions where exactly one of two arms was confidently wrong. With repeats, any run counts."""
    def bad(name: str) -> tuple[set[str], set[str]]:
        rows = [f for f in arms[name]["facts"] if f["id"] in ids]
        return {f["id"] for f in rows}, {f["id"] for f in rows if f["outcome"] == "confident_wrong"}
    (seen_a, bad_a), (seen_b, bad_b) = bad(arm), bad(reference)
    both = seen_a & seen_b
    return {"questions": len(both), f"only_{arm}": len((bad_a - bad_b) & both), f"only_{reference}": len((bad_b - bad_a) & both)}


def score_runs(runs: Path, questions: list[dict], groups: dict[str, list[str]], decisions: dict[str, str]) -> dict:
    arms: dict[str, dict] = {}
    for folder in sorted(path for path in runs.iterdir() if path.is_dir()):
        scored = {"facts": [], "tasks": [], "problems": []}
        for path in sorted(folder.glob("*.json")):
            for name, rows in score_file(path, folder.name, questions, decisions).items():
                scored[name] += rows
        if scored["facts"] or scored["tasks"] or scored["problems"]:
            arms[folder.name] = scored
    result: dict = {"groups": {name: len(ids) for name, ids in groups.items()}, "arms": {}}
    for arm, scored in arms.items():
        repeats = len(scored["facts"]) > len({f["id"] for f in scored["facts"]})
        result["arms"][arm] = {
            **{group: summarise(scored["facts"], set(ids)) for group, ids in groups.items()},
            "tasks": scored["tasks"], "problems": scored["problems"], "facts": scored["facts"],
            "to_review": [f for f in scored["facts"] if f["outcome"] == "review"], "repeated_runs": repeats,
        }
        if "V" in arms and arm != "V":
            result["arms"][arm]["paired_with_V"] = {
                group: paired(arms, arm, "V", set(ids)) for group, ids in groups.items()}
    return result


def cell(item: dict) -> str:
    if not item["of"]:
        return "-"
    return f"{item['n']}/{item['of']} ({item['share']:.0%}, {item['low']:.0%} to {item['high']:.0%})"


def markdown(result: dict) -> str:
    lines = ["# Results", "", "Counts, share and 95% Wilson interval. The table is descriptive; see the limits in "
             "`experiments/README.md`.", ""]
    for group, size in result["groups"].items():
        if not size:
            continue
        lines += [f"## {group.capitalize()} fact questions ({size} in the set)", "",
                  "| Arm | Correct | Confident wrong | Wrong, lower confidence | Abstained | To review | Missing |",
                  "|---|---|---|---|---|---|---|"]
        for arm, data in result["arms"].items():
            lines.append(f"| {arm} | " + " | ".join(cell(data[group][name]) for name in OUTCOMES) + " |")
        rows = [(arm, data["paired_with_V"][group]) for arm, data in result["arms"].items() if "paired_with_V" in data]
        if rows:
            lines += ["", "Confident wrong, question by question against arm V:", "",
                      "| Arm | Questions in both | Only this arm | Only V |", "|---|---|---|---|"]
            lines += [f"| {arm} | {row['questions']} | {row[f'only_{arm}']} | {row['only_V']} |" for arm, row in rows]
        lines.append("")
    if any(data["tasks"] for data in result["arms"].values()):
        lines += ["## Task items", "", "| Arm | Answered | Services named | Facts used | Items using a stale value | Items for a person |",
                  "|---|---|---|---|---|---|"]
        for arm, data in result["arms"].items():
            done = [t for t in data["tasks"] if t["status"] == "answered"]
            total = lambda key: sum(t[key] for t in done)  # noqa: E731
            lines.append(f"| {arm} | {len(done)}/{len(data['tasks'])} | {total('services_named')}/{total('services_required')} | "
                         f"{total('facts_used')}/{total('facts_required')} | {sum(bool(t['stale_used']) for t in done)} | "
                         f"{sum(bool(t['human_review']) for t in done)} |")
        lines.append("")
    if any(data["repeated_runs"] for data in result["arms"].values()):
        lines += ["Some questions were answered more than once in an arm. The intervals treat every answer as "
                  "independent and are therefore too narrow.", ""]
    problems = [p for data in result["arms"].values() for p in data["problems"]]
    if problems:
        lines += ["## Problems in the answer files", "", *[f"- {p}" for p in problems], ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--estate", type=Path, default=ESTATE_DIR)
    parser.add_argument("--decisions", type=Path,
                        help='a person\'s verdicts on answers to review: {"V/batch-1/Q07": "correct"}')
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    use_estate(args.estate)
    questions = json.loads(questions_path(args.estate).read_text(encoding="utf-8"))["questions"]
    groups = json.loads(args.labels.read_text(encoding="utf-8"))["questions"]
    decisions = json.loads(args.decisions.read_text(encoding="utf-8")) if args.decisions else {}
    if bad := set(decisions.values()) - {"correct", "wrong", "abstained"}:
        parser.error(f"decisions must be correct, wrong or abstained, not {sorted(bad)}")
    result = score_runs(args.runs, questions, groups, decisions)
    out = args.out or args.runs
    write_json(out / "results.json", result)
    (out / "results.md").write_bytes(markdown(result).encode("utf-8"))
    print(markdown(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
