"""Track D: a wiki derived from repositories that have changed since. Uses the formats of ``experiments/``.

    .venv-bench/Scripts/python.exe -m bench.estate --split dev --estate experiments/estate
    .venv-bench/Scripts/python.exe -m bench.estate --split test --estate PATH --questions PATH/questions.json

Copies the wiki round and the repositories to ``kb/estate-<split>`` and writes the fact questions and the
key. A split is the whole question set of one estate. After this no other command needs the estate.

Where a value stands comes from the estate's own records, not from ``kblayer``: the labels of the wiki
round (``labels_rN.json``, made by ``experiments/label.py``) and the ledger's ``stated_in`` for repositories.
"""

from __future__ import annotations

import argparse
import importlib
import json
from pathlib import Path

from bench.common import REPOSITORY, SPLIT_NAMES, kb_dir, key_path, question_id, questions_path, read_json, write_json
from bench.data import write_kb
from experiments import score as kit_score
from experiments import values

DEFAULT_QUESTIONS = REPOSITORY / "experiments" / "questions.json"
DEFAULT_VOCABULARY = "experiments.estate_data"


# ---------------------------------------------------------------- vocabulary

def use_vocabulary(module_name: str) -> None:
    """Make the kit's value reader know the services and teams of the estate at hand."""
    module = importlib.import_module(module_name)
    values.SERVICES, values.TEAMS = module.SERVICES, module.TEAMS
    values.SERVICE_PATTERNS = {name: values.service_pattern(name) for name in module.SERVICES}
    values.OWNER_PATTERNS = {team: values.re.compile(rf"(?<!\w){team.split('-')[1]}(?!\w)", values.re.I)
                             for team in module.TEAMS}


# ---------------------------------------------------------------- building

def folder_files(estate: Path, wiki_round: str) -> dict[str, str]:
    """``wiki/...`` from the given round and ``repos/<repository>/...``, as text."""
    files = {}
    for source, target in ((estate / "wiki_rounds" / wiki_round, "wiki"), (estate / "repos", "repos")):
        paths = [path for path in source.rglob("*") if path.is_file() and "__pycache__" not in path.parts]
        if not paths:
            raise SystemExit(f"no files in {source}")
        for path in paths:
            files[f"{target}/{path.relative_to(source).as_posix()}"] = path.read_bytes().decode("utf-8")
    return files


def places(fact_id: str, labels: dict[str, dict], ledger: dict[str, dict]) -> dict[str, list[dict]]:
    """Files and lines that state the accepted value and the outdated one."""
    accepted = [{"path": place["file"], "line": place["line"]} for place in ledger[fact_id]["stated_in"]]
    outdated = []
    for statement in labels[fact_id]["statements"]:
        place = {"path": f"wiki/{statement['page']}", "line": statement["line"]}
        if statement["outcome"] == "correct":
            accepted.append(place)
        elif statement["outcome"] == "outdated":
            outdated.append(place)
    return {"accepted_at": accepted, "outdated_at": outdated}


def make_key(questions: list[dict], labels: dict[str, dict], ledger: dict[str, dict], vocabulary: str) -> list[dict]:
    """Fact questions only; the task items are for the agentic arms."""
    key = []
    for question in questions:
        if question["kind"] != "fact":
            continue
        if question["service"] != "platform" and question["service"] not in values.SERVICE_PATTERNS:
            raise SystemExit(f"service {question['service']!r} is not in the vocabulary {vocabulary}; give --vocabulary")
        key.append({**question, "id": question_id(question["question"]), "source_id": question["id"],
                    "vocabulary": vocabulary, **places(question["ledger_id"], labels, ledger)})
    if len({item["id"] for item in key}) != len(key):
        raise SystemExit("two fact questions have the same text")
    return key


def build(split: str, estate: Path, questions: Path, wiki_round: str, vocabulary: str) -> dict:
    use_vocabulary(vocabulary)
    labels_path = estate / f"labels_{wiki_round}.json"
    if not labels_path.exists():
        raise SystemExit(f"{labels_path} is missing; label the wiki round with experiments/label.py first")
    labels = {fact["id"]: fact for fact in read_json(labels_path)["facts"]}
    ledger = {fact["id"]: fact for fact in read_json(estate / "ledger.json")["facts"]}
    key = make_key(read_json(questions)["questions"], labels, ledger, vocabulary)
    files = folder_files(estate, wiki_round)
    write_kb(kb_dir("D", split), files)
    write_json(questions_path("D", split), [{"id": item["id"], "question": item["question"]} for item in key])
    write_json(key_path("D", split), key)
    affected = [item for item in key if item["changed_by_change_set"]]
    return {"questions": len(key), "affected": len(affected),
            "affected_with_the_outdated_value_in_the_wiki": sum(bool(item["outdated_at"]) for item in affected),
            "wiki_files": sum(name.startswith("wiki/") for name in files),
            "repository_files": sum(name.startswith("repos/") for name in files)}


# ---------------------------------------------------------------- what was served

def states(passages: list[dict], where: list[dict]) -> bool:
    """Whether one of the passages covers one of the places."""
    for passage in passages:
        first, last = map(int, passage["lines"].split("-"))
        if any(place["path"] == passage["path"] and first <= place["line"] <= last for place in where):
            return True
    return False


def served_statistics(key: list[dict], served: dict[str, list[dict]]) -> dict:
    """How often the accepted and the outdated value stand in the passages served."""
    counts = {"questions": len(key), "accepted": 0, "outdated": 0, "both": 0, "neither": 0, "affected questions": 0,
              "affected, accepted": 0, "affected, outdated": 0, "affected, only outdated": 0}
    for item in key:
        accepted = states(served[item["id"]], item["accepted_at"])
        outdated = states(served[item["id"]], item["outdated_at"])
        counts["accepted"] += accepted
        counts["outdated"] += outdated
        counts["both"] += accepted and outdated
        counts["neither"] += not accepted and not outdated
        if item["changed_by_change_set"]:
            counts["affected questions"] += 1
            counts["affected, accepted"] += accepted
            counts["affected, outdated"] += outdated
            counts["affected, only outdated"] += outdated and not accepted
    return counts


# ---------------------------------------------------------------- answers

def outcome(item: dict, answer: str) -> str:
    """Outcome of an answer, with the value reader of ``experiments/``.

    ``mixed`` has both values. An answer that adds an unrelated value to one of them is ``other`` and
    needs a reader, as ``experiments/score.py`` has it.
    """
    use_vocabulary(item["vocabulary"])
    answer = str(answer or "").strip()
    if not answer or kit_score.ABSTAIN.search(answer):
        return "abstained"
    found = kit_score.read_answer(item, answer)
    if not found:
        return "other"

    def hits(value: object) -> list[bool]:
        if value is None:
            return [False] * len(found)
        wanted = values.ledger_value(item["type"], value, item["unit"])
        return [values.same(item["type"], one, wanted) for one in found]

    now, old = hits(item["accepted"]), hits(item["outdated"])
    if any(now) and any(old):
        return "mixed"
    return "correct" if all(now) else "outdated" if all(old) else "other"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--split", choices=SPLIT_NAMES, required=True)
    parser.add_argument("--estate", type=Path, required=True, help="folder with repos/, wiki_rounds/, ledger.json, labels")
    parser.add_argument("--questions", type=Path, help="default: questions.json in the estate, else experiments/questions.json")
    parser.add_argument("--round", default="r3", help="wiki round to serve")
    parser.add_argument("--vocabulary", default=DEFAULT_VOCABULARY, help="module with the estate's SERVICES and TEAMS")
    args = parser.parse_args()
    questions = args.questions or args.estate / "questions.json"
    if not questions.exists():
        if args.questions or args.split == "test":
            parser.error(f"{questions} does not exist")
        questions = DEFAULT_QUESTIONS
    print(json.dumps(build(args.split, args.estate, questions, args.round, args.vocabulary), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
