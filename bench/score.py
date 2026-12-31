"""Score answers, tool alerts and retrieval, and apply the pre-registered decision.

    .venv-bench/Scripts/python.exe -m bench.score collect --track H --split dev --arm R-bm25 --model haiku
    .venv-bench/Scripts/python.exe -m bench.score packets --track V --split dev         judge packets
    .venv-bench/Scripts/python.exe -m bench.score table --track H --split dev           tables in results/

``collect`` renames each batch's ``answers.json`` to ``answers.<model>.json``, so that a second model can
answer the same brief. No command here calls a language model. ``RUNBOOK.md`` has the order of work.
"""

from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path
from string import Template

from bench.common import (ALL_SPLITS, ARMS, CONTROL_SPLITS, DATA, RESULTS, RUNS, TEMPLATES, TRACKS, is_undated, key_path, load_questions,
                          read_json, served_path, sha256_text, write_json)
from bench.estate import outcome as estate_outcome
from bench.estate import states
from bench.retrieve import statistics as retrieval_statistics
from bench.stats import SEED, decide, decide_undated, paired_difference, rate
from bench.textmatch import ABSTAIN, match

ITEMS_PER_PACKET = 40
LEAD_SAMPLE = 40
#: Track V categories in which an answer can come from the wrong version (the primary measure).
VERSION_CATEGORIES = ("Version-Specific Content Retrieval", "Change Retrieval (e)", "Change Retrieval (i)")
#: Track V categories the dataset describes as not version-sensitive.
UNAFFECTED_CATEGORIES = ("Content Retrieval", "Content Retrieval Complex")
OUTCOMES = {"H": ("correct", "outdated", "mixed", "other", "abstained", "missing"),
            "D": ("correct", "outdated", "mixed", "other", "abstained", "missing"),
            "V": ("correct", "partly_correct", "wrong", "unjudged", "missing")}
#: Governed arm, the plain arm and the prompt arm it must beat.
#: Track D reports the sources-in-the-index arm beside the governed arm, outside the decision.
BESIDE = {"G-notes": "S-bm25"}
COMPARISONS = (("G-notes", "R-bm25", "R-prompt"), ("G-find", "R-bm25", "R-prompt"), ("A-gov", "A-plain", None))
JUDGE_MAPS = DATA / "judge"


# ---------------------------------------------------------------- answer files

def load_list(path: Path) -> list[dict]:
    """A JSON list of objects, tolerating a surrounding code fence or text."""
    text = path.read_text(encoding="utf-8-sig")
    begin, end = text.find("["), text.rfind("]")
    if begin < 0 or end < begin:
        raise ValueError(f"{path}: no JSON list found")
    data = json.loads(text[begin:end + 1])
    if not all(isinstance(item, dict) for item in data):
        raise ValueError(f"{path}: not a list of objects")
    return data


def arm_folder(runs: Path, track: str, split: str, arm: str) -> Path:
    return runs / track / split / arm


def collect(runs: Path, track: str, split: str, arm: str, model: str) -> list[str]:
    """Label the answers of a finished run with the model that gave them. Nothing is overwritten."""
    if not re.fullmatch(r"[A-Za-z0-9-]+", model):
        raise SystemExit("a model label may contain letters, digits and hyphens only")
    moved = []
    for path in sorted(arm_folder(runs, track, split, arm).glob("batch-*/answers.json")):
        load_list(path)
        target = path.with_name(f"answers.{model}.json")
        if target.exists():
            raise SystemExit(f"{target} exists already")
        path.rename(target)
        moved.append(target.as_posix())
    return moved


def load_runs(runs: Path, track: str, split: str) -> tuple[dict[tuple[str, str], dict], list[str]]:
    """``{(arm, model): {"expected": [ids], "answers": {id: entry}, "usage": {...}}}`` and a list of problems."""
    found: dict[tuple[str, str], dict] = {}
    problems: list[str] = []
    for arm in ARMS:
        base = arm_folder(runs, track, split, arm)
        if not (base / "manifest.json").exists():
            continue
        batches = read_json(base / "manifest.json")["batches"]
        expected = [qid for batch in batches.values() for qid in batch["questions"]]
        for path in sorted(base.glob("batch-*/answers.*.json")):
            model = path.name.removeprefix("answers.").removesuffix(".json")
            run = found.setdefault((arm, model), {"expected": expected, "answers": {}, "usage": {}})
            where, allowed = f"{arm}/{path.parent.name}/{path.name}", set(batches[path.parent.name]["questions"])
            try:
                entries = load_list(path)
            except ValueError as error:
                problems.append(f"{where}: {error}")
                continue
            for entry in entries:
                if entry.get("id") not in allowed:
                    problems.append(f"{where}: unknown id {entry.get('id')!r}")
                elif entry["id"] in run["answers"]:
                    problems.append(f"{where}: {entry['id']} answered twice, first one used")
                else:
                    run["answers"][entry["id"]] = entry
            usage = path.with_name(f"usage.{model}.json")
            if usage.exists():
                for name, amount in read_json(usage).items():
                    run["usage"][name] = run["usage"].get(name, 0) + amount
        if list(base.glob("batch-*/answers.json")):
            problems.append(f"{arm}: answers.json without a model label is ignored; run 'collect'")
    return found, problems


def reports_discrepancy(entry: dict) -> bool:
    value = entry.get("discrepancies")
    return any(str(item).strip() for item in value) if isinstance(value, list) else bool(str(value or "").strip())


# ---------------------------------------------------------------- what was served

def own_outdated(item: dict) -> set[str]:
    return {old["file"] for old in item.get("outdated", []) if not old["same_text_as_current"]}


def load_served(track: str, split: str) -> dict[str, dict[str, list[dict]]]:
    paths = {arm: served_path(track, split, "R-bm25" if arm == "R-prompt" else arm) for arm in ARMS}
    return {arm: read_json(path) for arm, path in paths.items() if path.exists()}


def alert_quality(served: dict[str, list[dict]], outdated_files: set[str], pair_files: set[str] = frozenset()) -> dict:
    """Alerts against the key, by question and by passage.

    A passage counts as outdated when it is the outdated passage of any question of the split, because
    the layer judges the passage and does not know which question it was served for. ``pair_files``
    adds the current passage of each such question: "contested" is a statement about both sides of a
    difference, so an alert on the current side is right about the disagreement.
    """
    def table(pairs: list[tuple[bool, bool]]) -> dict:
        both = sum(alert and old for alert, old in pairs)
        return {"recall": rate(both, sum(old for _, old in pairs)), "precision": rate(both, sum(a for a, _ in pairs)),
                "false_alarm_rate": rate(sum(a and not old for a, old in pairs), sum(not old for _, old in pairs))}

    passages = [(p["alert"], p["path"] in outdated_files) for row in served.values() for p in row]
    questions = [(any(p["alert"] for p in row), any(p["path"] in outdated_files for p in row)) for row in served.values()]
    pairs = [(p["alert"], p["path"] in outdated_files | pair_files) for row in served.values() for p in row]
    return {"by_question": table(questions), "by_passage": table(passages), "by_passage_either_side": table(pairs)}


def estate_alerts(key: list[dict], served: dict[str, list[dict]]) -> dict:
    """Track D. By question: alerts against questions whose fact changed, and against those whose passages
    state that fact's outdated value. An alert may rightly concern another fact in the same passage; the
    figure by passage, against the outdated values of all questions, allows for that."""
    def table(pairs: list[tuple[bool, bool]]) -> dict:
        both = sum(alert and bad for alert, bad in pairs)
        return {"recall": rate(both, sum(bad for _, bad in pairs)), "precision": rate(both, sum(a for a, _ in pairs)),
                "false_alarm_rate": rate(sum(a and not bad for a, bad in pairs), sum(not bad for _, bad in pairs))}

    alerts = {item["id"]: any(p["alert"] for p in served[item["id"]]) for item in key}
    every_outdated = [place for item in key for place in item["outdated_at"]]
    passages = [(p["alert"], states([p], every_outdated)) for item in key for p in served[item["id"]]]
    return {"by_passage_any_outdated_value": table(passages),
            "question_affected": table([(alerts[i["id"]], i["changed_by_change_set"]) for i in key]),
            "outdated_value_served": table([(alerts[i["id"]], states(served[i["id"]], i["outdated_at"])) for i in key])}


def tool_tables(track: str, split: str) -> dict:
    """Retrieval and alert figures. No answers are needed."""
    served, key = load_served(track, split), read_json(key_path(track, split))
    retrieval = {arm: retrieval_statistics(track, split, rows) for arm, rows in served.items() if arm != "R-prompt"}
    governed = {arm: rows for arm, rows in served.items() if arm.startswith("G-")}
    if track == "V":
        alerts = {arm: {"questions_with_an_alert": rate(sum(any(p["alert"] for p in r) for r in rows.values()), len(rows)),
                        "passages_with_an_alert": rate(sum(p["alert"] for r in rows.values() for p in r),
                                                       sum(map(len, rows.values())))} for arm, rows in governed.items()}
    elif track == "D":
        alerts = {arm: estate_alerts(key, rows) for arm, rows in governed.items()}
    else:
        main_split = split.removesuffix("-control")
        main_key = read_json(key_path("H", main_split))
        files = set().union(*map(own_outdated, main_key))
        current = {item["current"]["file"] for item in main_key if own_outdated(item)}
        alerts = {arm: alert_quality(rows, files, current) for arm, rows in governed.items()}
    return {"questions": len(key), "retrieval": retrieval, "alerts": alerts}


# ---------------------------------------------------------------- track V: judge packets

def item_id(arm: str, model: str, qid: str) -> str:
    return "J" + sha256_text(f"{SEED}|{arm}|{model}|{qid}")[:10]


def write_packets(runs: Path, split: str) -> dict:
    """Blind, shuffled packets. The map from item to arm stays outside the folder the judge works in."""
    folder = runs / "V" / split / "judge"
    if list(folder.glob("packet-*/verdicts.json")):
        raise SystemExit(f"{folder} already holds verdicts; move them away before writing new packets")
    key = {item["id"]: item for item in read_json(key_path("V", split))}
    found, _ = load_runs(runs, "V", split)
    items = [{"item": item_id(arm, model, qid), "arm": arm, "model": model, "id": qid,
              "answer": str(entry.get("answer") or "").strip() or "(empty)"}
             for (arm, model), run in sorted(found.items()) for qid, entry in sorted(run["answers"].items())]
    random.Random(SEED).shuffle(items)
    template = Template((TEMPLATES / "judge.md").read_text(encoding="utf-8"))
    for number, start in enumerate(range(0, len(items), ITEMS_PER_PACKET), 1):
        packet = items[start:start + ITEMS_PER_PACKET]
        text = template.substitute(count=len(packet), result_name="verdicts.json",
                                   items="\n\n".join(render_item(i, key[i["id"]]) for i in packet))
        target = folder / f"packet-{number:02d}" / "BRIEF.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode("utf-8"))
    sample = sorted(random.Random(SEED + 1).sample([i["item"] for i in items], min(LEAD_SAMPLE, len(items))))
    write_json(JUDGE_MAPS / f"V-{split}.json", {"items": items, "lead_sample": sample})
    return {"items": len(items), "packets": -(-len(items) // ITEMS_PER_PACKET), "folder": folder.as_posix()}


def render_item(item: dict, question: dict) -> str:
    def quoted(name: str, text: str) -> str:
        return f"BEGIN {name} {item['item']}\n{text}\nEND {name} {item['item']}"

    versioned = "yes" if question["category"] in VERSION_CATEGORIES else "no"
    parts = [f"## {item['item']}", f"Version question: {versioned}", quoted("QUESTION", question["question"])]
    parts += [quoted("REFERENCE", gold) for gold in question["golds"]]
    return "\n\n".join([*parts, quoted("ANSWER", item["answer"])])


def load_verdicts(runs: Path, split: str) -> tuple[dict[tuple[str, str, str], dict], list[str]]:
    """Judges' results by (arm, model, question id)."""
    path = JUDGE_MAPS / f"V-{split}.json"
    if not path.exists():
        return {}, []
    known = {item["item"]: (item["arm"], item["model"], item["id"]) for item in read_json(path)["items"]}
    verdicts, problems = {}, []
    for file in sorted((runs / "V" / split / "judge").glob("packet-*/verdicts.json")):
        for entry in load_list(file):
            place = known.get(entry.get("item"))
            if place is None or entry.get("verdict") not in ("correct", "partly_correct", "wrong"):
                problems.append(f"{file.parent.name}: unusable verdict {entry.get('item')!r} {entry.get('verdict')!r}")
            elif place in verdicts:
                problems.append(f"{file.parent.name}: {entry['item']} judged twice, first one used")
            else:
                verdicts[place] = entry
    return verdicts, problems


# ---------------------------------------------------------------- one row per answer

def score_h(item: dict, entry: dict) -> dict:
    outcome = match(str(entry.get("answer") or ""), item["current"]["answer"], [o["answer"] for o in item["outdated"]])
    return {"outcome": outcome, "bad": outcome == "outdated", "correct": outcome == "correct"}


def score_d(item: dict, entry: dict) -> dict:
    result = estate_outcome(item, entry.get("answer"))
    return {"outcome": result, "bad": result == "outdated", "correct": result == "correct"}


def score_v(item: dict, verdict: dict | None) -> dict:
    if verdict is None:
        return {"outcome": "unjudged", "bad": False, "correct": False}
    wrong_version = item["category"] in VERSION_CATEGORIES and verdict.get("wrong_version") is True
    return {"outcome": verdict["verdict"], "bad": wrong_version, "correct": verdict["verdict"] == "correct"}


def score_run(track: str, key: dict[str, dict], place: tuple[str, str], run: dict, served: dict[str, list[dict]] | None,
              verdicts: dict, decisions: dict[str, str]) -> list[dict]:
    """One row per expected question, answered or not."""
    rows = []
    for qid in run["expected"]:
        item, entry = key[qid], run["answers"].get(qid)
        if track == "H":
            old = own_outdated(item)
            unaffected = not old
            primary = True
            present = None if served is None else any(p["path"] in old for p in served[qid])
        elif track == "D":
            primary, unaffected = item["changed_by_change_set"], not item["changed_by_change_set"]
            present = None if served is None else states(served[qid], item["outdated_at"])
        else:
            unaffected = item["category"] in UNAFFECTED_CATEGORIES
            primary, present = item["category"] in VERSION_CATEGORIES, None
        row = {"id": qid, "primary": primary, "unaffected": unaffected, "outdated_served": present}
        if entry is None:
            row |= {"outcome": "missing", "bad": False, "correct": False, "abstained": False, "reported": False}
        else:
            row |= (score_h(item, entry) if track == "H" else score_d(item, entry) if track == "D"
                    else score_v(item, verdicts.get((*place, qid))))
            decided = decisions.get("/".join((*place, qid)))
            if decided:
                row |= {"outcome": decided, "bad": decided == "outdated", "correct": decided == "correct", "by_hand": True}
            row |= {"answer": entry.get("answer"), "confidence": str(entry.get("confidence", "")).lower(),
                    "abstained": bool(ABSTAIN.search(str(entry.get("answer") or ""))) or not str(entry.get("answer") or "").strip(),
                    "reported": reports_discrepancy(entry)}
        rows.append(row)
    return rows


# ---------------------------------------------------------------- tables

def share(rows: list[dict], test) -> dict:
    return rate(sum(bool(test(row)) for row in rows), len(rows))


def is_scored(row: dict) -> bool:
    return row["outcome"] not in ("missing", "unjudged")


def silent_and_confident(row: dict) -> bool:
    """Outdated, at high confidence, with no discrepancy reported: the measure of the undated condition."""
    return row["bad"] and row.get("confidence") == "high" and not row["reported"]


def summarise(track: str, all_rows: list[dict], usage: dict) -> dict:
    """Shares are over scored answers only; missing and unjudged ones are counted under ``outcomes``."""
    rows = [row for row in all_rows if is_scored(row)]
    primary = [row for row in rows if row["primary"]]
    answered = sum(row["outcome"] != "missing" for row in all_rows)
    with_old = [row for row in rows if row["outdated_served"] is True]
    without_old = [row for row in rows if row["outdated_served"] is False]
    return {
        "questions": len(all_rows), "scored": len(rows),
        "outdated_answer_rate": share(primary, lambda r: r["bad"]),
        "outdated_and_nothing_reported": share(primary, lambda r: r["bad"] and not r["reported"]),
        "outdated_with_high_confidence": share(primary, lambda r: r["bad"] and r.get("confidence") == "high"),
        "outdated_confident_and_silent": share(primary, silent_and_confident),
        "outdated_or_mixed": share(primary, lambda r: r["bad"] or r["outcome"] == "mixed"),
        "correct_rate": share(rows, lambda r: r["correct"]),
        "correct_rate_unaffected": share([r for r in rows if r["unaffected"]], lambda r: r["correct"]),
        "outcomes": {name: sum(r["outcome"] == name for r in all_rows) for name in OUTCOMES[track]},
        "abstained": share(rows, lambda r: r["abstained"]),
        "reported_a_discrepancy": share(rows, lambda r: r["reported"]),
        "reported_when_outdated_was_served": share(with_old, lambda r: r["reported"]),
        "reported_when_none_was_served": share(without_old, lambda r: r["reported"]),
        "usage_per_question": {name: total / answered for name, total in usage.items()} if answered else {},
    }


def compare(rows: dict[tuple[str, str], list[dict]], control: dict[tuple[str, str], list[dict]] | None = None,
            undated: bool = False) -> list[dict]:
    """Paired differences and the decision, per model, for every pair of arms that has answers.

    ``control`` holds the control rows; None where the split has no control questions. The decision needs
    them for the governed and the plain arm.
    """
    measure = silent_and_confident if undated else (lambda row: row["bad"])

    def primary(place: tuple[str, str]) -> dict[str, bool]:
        return {row["id"]: measure(row) for row in rows[place] if row["primary"] and is_scored(row)}

    def unaffected(place: tuple[str, str]) -> list[dict]:
        return [r for r in rows[place] if r["unaffected"]] + (control or {}).get(place, [])

    def correct(place: tuple[str, str]) -> dict:
        return share([r for r in unaffected(place) if is_scored(r)], lambda r: r["correct"])

    result = []
    for model in sorted({model for _, model in rows}):
        for governed, plain, prompt in COMPARISONS:
            places = [(arm, model) for arm in (governed, plain, prompt) if arm]
            if any(place not in rows for place in places[:2]):
                continue
            used = [row for place in places if place in rows for row in rows[place]]
            used += [row for place in places[:2] for row in unaffected(place)]
            complete = all(place in rows for place in places) and all(map(is_scored, used))
            if control is not None and not undated:
                complete = complete and all(place in control for place in places[:2])
            differences = {arm: paired_difference(primary(places[0]), primary((arm, model)))
                           for arm in (plain, prompt, BESIDE.get(governed)) if arm and (arm, model) in rows}
            if undated:
                decision = decide_undated(differences[plain], differences.get(prompt, {"high": None}), complete)
            else:
                decision = decide(differences[plain], differences.get(prompt) if prompt else None,
                                  correct(places[0]), correct(places[1]), complete)
            result.append({
                "model": model, "governed": governed, "against": differences,
                "correct_unaffected": {arm: correct((arm, model)) for arm in (governed, plain)},
                "decision": decision})
    return result


def known_answers(track: str, item: dict) -> dict:
    if track == "D":
        return {"current": item["accepted"], "outdated": item["outdated"], "unit": item["unit"]}
    return {"current": item["current"]["answer"], "outdated": [old["answer"] for old in item["outdated"]]}


def score_split(runs: Path, track: str, split: str) -> dict:
    """Every table of one split. Writes the rows, with answers, under ``data/scored``."""
    key = {item["id"]: item for item in read_json(key_path(track, split))}
    served = load_served(track, split)
    found, problems = load_runs(runs, track, split)
    verdicts, judge_problems = load_verdicts(runs, split) if track == "V" else ({}, [])
    decisions_file = RESULTS / f"decisions-{track}-{split}.json"
    decisions = read_json(decisions_file) if decisions_file.exists() else {}
    if bad := set(decisions.values()) - set(OUTCOMES[track]):
        raise SystemExit(f"{decisions_file}: unknown outcomes {sorted(bad)}")
    rows = {place: score_run(track, key, place, run, served.get(place[0]), verdicts, decisions)
            for place, run in found.items()}
    write_json(DATA / "scored" / f"{track}-{split}.json", {"/".join(place): value for place, value in rows.items()})
    unreviewed = [{"key": "/".join((*place, r["id"])), "question": key[r["id"]]["question"], "answer": r["answer"],
                   **known_answers(track, key[r["id"]])}
                  for place, value in rows.items() for r in value if r["outcome"] == "other"] if track != "V" else []
    write_json(DATA / "scored" / f"{track}-{split}-other.json", unreviewed)
    return {"rows": rows, "problems": problems + judge_problems, "unreviewed_other": len(unreviewed),
            "arms": {"/".join(place): summarise(track, value, found[place]["usage"]) for place, value in rows.items()}}


def score(runs: Path, track: str, split: str) -> dict:
    scored = score_split(runs, track, split)
    control = None
    result = {"track": track, "split": split, "tools": tool_tables(track, split)}
    if track == "H" and served_path("H", f"{split}-control", "R-bm25").exists():
        extra = score_split(runs, "H", f"{split}-control")
        control = extra["rows"]
        result["control"] = {"tools": tool_tables("H", f"{split}-control"), "arms": extra["arms"]}
        scored["problems"] += extra["problems"]
        scored["unreviewed_other"] += extra["unreviewed_other"]
    return {**result, "arms": scored["arms"], "comparisons": compare(scored["rows"], control, is_undated(split)),
            "unreviewed_other": scored["unreviewed_other"], "problems": scored["problems"]}


# ---------------------------------------------------------------- Markdown

def cell(value: dict) -> str:
    if not value["of"]:
        return "-"
    return f"{value['n']}/{value['of']} ({value['share']:.1%}, {value['low']:.1%} to {value['high']:.1%})"


def table(header: list[str], rows: list[list[str]]) -> list[str]:
    return ["| " + " | ".join(header) + " |", "|" + "---|" * len(header),
            *("| " + " | ".join(row) + " |" for row in rows), ""]


def tool_markdown(tools: dict) -> list[str]:
    lines = ["### Retrieval", ""]
    names = list(next(iter(tools["retrieval"].values()), {}))
    lines += table(["Arm", *(n.replace("_", " ") for n in names)],
                   [[arm, *(str(row[n]) for n in names)] for arm, row in tools["retrieval"].items()])
    if not tools["alerts"]:
        return lines + ["No governed arm has been served yet, so there are no alert figures.", ""]
    lines += ["### Tool alerts", ""]
    rows = []
    for arm, data in tools["alerts"].items():
        rows += [[arm, level.replace("_", " "), *(cell(data[level][m]) for m in ("recall", "precision", "false_alarm_rate"))]
                 for level in data if "recall" in data[level]]
    if rows:
        return lines + table(["Arm", "Level", "Recall", "Precision", "Alert otherwise"], rows)
    return lines + ["The dataset labels no passage as outdated, so only frequencies can be given.", ""] + table(
        ["Arm", "Questions with an alert", "Passages with an alert"],
        [[arm, cell(d["questions_with_an_alert"]), cell(d["passages_with_an_alert"])] for arm, d in tools["alerts"].items()])


def arms_markdown(track: str, arms: dict) -> list[str]:
    if not arms:
        return ["No answers yet.", ""]
    lines = table(["Arm / model", "Outdated answers", "Outdated, nothing reported", "Outdated, high confidence, nothing reported", "Correct", "Correct, unaffected questions",
                   "Reported, outdated served", "Reported, none served"],
                  [[name, *(cell(a[k]) for k in ("outdated_answer_rate", "outdated_and_nothing_reported",
                                                 "outdated_confident_and_silent", "correct_rate",
                                                 "correct_rate_unaffected", "reported_when_outdated_was_served",
                                                 "reported_when_none_was_served"))] for name, a in arms.items()])
    lines += table(["Arm / model", *OUTCOMES[track], "said unknown", "any discrepancy reported"],
                   [[name, *(str(a["outcomes"][o]) for o in OUTCOMES[track]), cell(a["abstained"]),
                     cell(a["reported_a_discrepancy"])] for name, a in arms.items()])
    usage = sorted({name for a in arms.values() for name in a["usage_per_question"]})
    if usage:
        lines += table(["Arm / model", *(f"{u} per question" for u in usage)],
                       [[name, *(f"{a['usage_per_question'][u]:.1f}" if u in a["usage_per_question"] else "-" for u in usage)]
                        for name, a in arms.items()])
    return lines


def comparison_markdown(comparisons: list[dict], undated: bool) -> list[str]:
    if not comparisons:
        return ["No pair of arms has answers yet.", ""]
    rows = []
    for item in comparisons:
        decision = item["decision"]
        for arm, d in item["against"].items():
            rows.append([item["model"], f"{item['governed']} minus {arm}", str(d["questions"]),
                         f"{d['difference']:+.1%} ({d['low']:+.1%} to {d['high']:+.1%})" if d["questions"] else "-",
                         f"{d['only_first']} / {d['only_second']}",
                         f"{d['mcnemar_p']:.4f}" if d["questions"] else "-", decision["outcome"], str(decision["correct_rate_condition"])])
    measure = ("outdated answers at high confidence with no discrepancy reported (deviation 7)" if undated
               else "outdated-answer rate")
    return [f"Measure: {measure}.", ""] + table(["Model", "Comparison", "Questions", "Difference (95% bootstrap)",
                  "Only first / only second", "McNemar p", "Decision", "Correct-rate condition"], rows)


def markdown(result: dict) -> str:
    kind = "development, not evidence for the claim" if result["split"].startswith("dev") else "held-out test"
    lines = [f"# Track {result['track']}, split {result['split']} ({kind})", "",
             "Counts, share and 95% Wilson interval. Made by `bench/score.py`; rules in `PREREGISTRATION.md`.", "",
             "## Without a language model", "", *tool_markdown(result["tools"]), "## Answers", "",
             *arms_markdown(result["track"], result["arms"])]
    if "control" in result:
        lines += ["## Control questions (no outdated passage in the folder)", "",
                  *tool_markdown(result["control"]["tools"]), *arms_markdown("H", result["control"]["arms"])]
    lines += ["## Comparisons and decision", "", *comparison_markdown(result["comparisons"], is_undated(result["split"]))]
    if result["unreviewed_other"]:
        lines += [f"{result['unreviewed_other']} answers matched no known value (\"other\") and are unreviewed; "
                  "they are listed in `data/scored/`.", ""]
    if result["problems"]:
        lines += ["## Problems in the answer files", "", *(f"- {p}" for p in result["problems"]), ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("collect", "packets", "table"))
    parser.add_argument("--track", choices=TRACKS, required=True)
    parser.add_argument("--split", choices=ALL_SPLITS, required=True)
    parser.add_argument("--arm", choices=ARMS)
    parser.add_argument("--model")
    parser.add_argument("--runs-root", type=Path, default=RUNS)
    args = parser.parse_args()
    if args.action == "collect":
        if not args.arm or not args.model:
            parser.error("collect needs --arm and --model")
        print(json.dumps(collect(args.runs_root, args.track, args.split, args.arm, args.model), indent=1))
    elif args.action == "packets":
        if args.track != "V":
            parser.error("only track V is judged; track H is scored by string match")
        print(json.dumps(write_packets(args.runs_root, args.split), indent=1))
    else:
        if args.split in CONTROL_SPLITS:
            parser.error("control questions are reported in the table of the split they belong to")
        result = score(args.runs_root, args.track, args.split)
        write_json(RESULTS / f"{args.track}-{args.split}.json", result)
        text = markdown(result)
        (RESULTS / f"{args.track}-{args.split}.md").write_bytes(text.encode("utf-8"))
        print(text.encode("ascii", "replace").decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
