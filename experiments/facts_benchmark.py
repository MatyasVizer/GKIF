"""What ``kblayer facts`` can answer, without a language model.

    py -3.12 -m experiments.facts_benchmark --state STATE --estate experiments/estate_h [--out FILE]

For every fact question of an estate a fixed rule asks the layer for the service, the kind of fact and
the environment, and takes what the source files say. No agent chooses the call or words the answer,
so this is an upper bound of what the layer can give on these questions, not a score of an agent.
The comparison with the ledger is the one of ``experiments/score.py``.

Outcomes
    right       one value, and it is the ledger's
    offered     the right value stands among several (for endpoints and settings that is the normal
                case: the question describes one of them in words, and choosing is left to the agent)
    part        a list of calls that lacks some; the answer says that it may not be whole
    page only   no source file gives the value; a page does, and the answer calls it unconfirmed
    unclear     a bare number whose unit no file states; the answer says so
    wrong       values are given, the right one is not among them
    nothing     the kind is known to the layer and no value is given
    not a kind  the layer has no such kind of fact (error codes, company rules, forbidden callers)
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from experiments.label import use_estate  # noqa: E402
from experiments.questions import questions_path  # noqa: E402
from experiments.score import compare_answer  # noqa: E402
from kblayer import api, store, sysmap  # noqa: E402

OUTCOMES = ("right", "offered", "part", "page only", "unclear", "wrong", "nothing", "not a kind")
#: The kit's name of a fact -> the layer's kind.
KINDS = {"owner": "owner", "version": "version", "port": "port", "timeout": "timeout", "retries": "retries", "rate_limit": "rate",
         "payload_limit": "body", "memory_limit": "memory", "replicas": "replicas", "dependencies": "calls",
         "endpoint": "endpoints", "config_key": "setting", "forbidden_caller": "forbidden"}
#: Kinds of which a service has many, so that the right one among them is all that can be expected.
MANY = ("endpoints", "setting")


def given(conn, question: dict, environment: str | None) -> list[dict] | None:
    """The values the layer gives for a question, or None when it has no such kind of fact.

    Values that only pages state carry ``"page_only": True``.
    """
    service, key = question["ledger_id"].split(".")[:2]
    if key not in KINDS or key == "forbidden_caller":
        return None         # the ledger asks who must not call a service, the layer knows whom one must not call
    result = api.facts(conn, service, KINDS[key], environment)
    sources = [source for fact in result.get("facts", []) for source in fact["sources"]]
    return sources or [{**page, "page_only": True} for fact in result.get("only_pages_say", []) for page in fact["pages"]
                       if environment is None or page.get("environment") in (None, environment)]


def outcome(question: dict, sources: list[dict] | None) -> str:
    if sources is None:
        return "not a kind"
    if not sources:
        return "nothing"
    kind = question["ledger_id"].split(".")[1]
    if question["type"] == "service_list":
        named = {sysmap.canonical(str(source["value"])) for source in sources}
        accepted = {sysmap.canonical(name) for name in question["accepted"]}
        return "right" if named == accepted else "part" if named < accepted else "wrong"
    texts = [str(source.get("label" if kind == "config_key" else "value", "")) for source in sources]
    results = [compare_answer(question, text) for text in texts]
    hits = [result == "correct" for result in results]
    if not any(hits):
        return "unclear" if all(source.get("unsure") for source in sources) and "review" in results else "wrong"
    if all(source.get("page_only") for source in sources):
        return "page only"
    return "right" if all(hits) and KINDS[kind] not in MANY else "offered"


def measure(state: Path, estate: Path) -> dict:
    use_estate(estate)
    questions = [q for q in json.loads(questions_path(estate).read_text(encoding="utf-8"))["questions"] if q["kind"] == "fact"]
    ledger = json.loads((estate / "ledger.json").read_text(encoding="utf-8"))["facts"]
    environments = {fact["id"]: fact["scope"]["environment"] for fact in ledger}
    rows = []
    conn = store.open_index(state)
    try:
        for question in questions:
            sources = given(conn, question, environments[question["ledger_id"]])
            rows.append({"id": question["id"], "fact": question["ledger_id"], "changed": question["changed_by_change_set"],
                         "accepted": question["accepted"], "unit": question["unit"], "outcome": outcome(question, sources),
                         "given": [f"{s['value']} [{s.get('label', '')}] {s['at']}" for s in sources or []][:8]})
    finally:
        conn.close()
    by_kind: dict[str, Counter] = defaultdict(Counter)
    for row in rows:
        by_kind[row["fact"].split(".")[1] if row["fact"].split(".")[1] in KINDS else "other"][row["outcome"]] += 1
    count = lambda chosen: {name: sum(row["outcome"] == name for row in chosen) for name in OUTCOMES}   # noqa: E731
    return {"questions": len(rows), "all": count(rows), "changed_facts": count([row for row in rows if row["changed"]]),
            "by_kind": {kind: dict(found) for kind, found in sorted(by_kind.items())},
            "short": [row for row in rows if row["outcome"] in ("part", "page only", "unclear", "wrong", "nothing")], "rows": rows}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--estate", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = measure(args.state, args.estate)
    if args.out:
        args.out.write_bytes((json.dumps(result, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    print(json.dumps({name: value for name, value in result.items() if name != "rows"}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
