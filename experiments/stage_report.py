"""At which stage a missing answer or a missed difference was lost. Needs no model.

    py -3.12 -m experiments.stage_report --state STATE --estate experiments/estate_h [--labels FILE] [--out FILE]

**Detection.** For every wiki statement that the labels mark outdated and no shown finding covers, the
first stage that failed:

    ingestion       no source file that states the present value was captured, or the page was not
    source reading  the map does not hold the present value for the service: ``service unknown``,
                    ``no value`` or ``another value``
    page reading    the map holds it, and the page's statement was not recognised on that line
    comparison      both sides are known and the two were not compared; the layer's reason is given
    display         the difference was found and is hidden; the layer's reason is given

**Retrieval.** For every fact question of a kind the layer has: does the map hold the value (``facts`` with the
right arguments), does ``find`` give it for the question as it is worded, and does the overlay hold it? For the
questions of other kinds (error codes, forbidden callers, company rules): does any line that ``find`` returns hold the
answer? A plain text search would find those, so a miss there is a place where the layer is worse than no layer.

The order of the stages is the order in which the layer works, so a loss is charged to the earliest one.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from experiments import detector_eval, facts_benchmark  # noqa: E402
from experiments.label import use_estate  # noqa: E402
from experiments.questions import questions_path  # noqa: E402
from experiments.score import compare_answer  # noqa: E402
from kblayer import api, conformance, overlay, store  # noqa: E402

STAGES = ("ingestion", "source reading", "page reading", "comparison", "display")


class _Tracer:
    def __init__(self, conn: sqlite3.Connection, estate: Path) -> None:
        self.conn, self.estate = conn, estate
        self.facts = {fact["id"]: fact for fact in json.loads((estate / "ledger.json").read_text(encoding="utf-8"))["facts"]}
        self.captured = {(row["label"], row["path"]) for row in conn.execute(
            "SELECT r.label, i.path FROM item i JOIN root r USING (root_id) WHERE i.state = 'captured' AND i.scan_id = "
            "(SELECT MAX(scan_id) FROM scan WHERE finished_at IS NOT NULL)")}
        limit, conformance.MAX_UNDECIDED = conformance.MAX_UNDECIDED, 1_000_000
        try:
            undecided = conformance.run(conn)["undecided"]
            conn.rollback()
        finally:
            conformance.MAX_UNDECIDED = limit
        self.reasons: dict[tuple[str, int], list[tuple[str, str]]] = defaultdict(list)
        for one in undecided:
            self.reasons[one["path"], one["line"]].append((one["check"], one["reason"]))
        self.hidden: dict[tuple[str, int], list[str]] = defaultdict(list)
        for row in conn.execute("SELECT detail_json FROM finding WHERE display = 0 AND detector LIKE 'conformance.%'"):
            detail = json.loads(row["detail_json"])
            self.hidden[detail["left_at"]["path"], detail["left_at"]["line"]].append(detail["hidden_because"])

    def sources(self, fact: dict) -> list[tuple[str, str]]:
        """(root, path) of the machine-readable or program files that state the present value."""
        places = [Path(one["file"]).parts[1:] for one in fact["stated_in"]]
        return sorted({(parts[0], "/".join(parts[1:])) for parts in places if not parts[-1].endswith(".md")})

    def lost_at(self, statement: dict) -> tuple[str, str, str]:
        """(stage, why, the format of the source file) of a missed statement."""
        fact = self.facts[statement["fact_id"]]
        sources = self.sources(fact)
        form = Path(sources[0][1]).name if sources else ""
        form = (Path(form).suffix or form) if form else "none in the ledger"
        if ("wiki", statement["page"]) not in self.captured or sources and not any(one in self.captured for one in sources):
            return "ingestion", "not captured", form
        question = {"ledger_id": fact["id"], "type": fact["type"], "accepted": fact["value"], "unit": fact["unit"], "service": fact["service"]}
        held = facts_benchmark.given(self.conn, question, fact["scope"]["environment"])
        if held is None:
            return "source reading", "not a kind of the layer", form
        held = [one for one in held if not one.get("page_only")]
        if not held:
            known = self.conn.execute("SELECT 1 FROM map_node WHERE type = 'service' AND norm = ?", (fact["service"].replace("_", "-"),)).fetchone()
            return "source reading", "no value" if known else "service unknown", form
        if fact["value"] is not None and facts_benchmark.outcome(question, held) not in ("right", "offered"):
            return "source reading", "another or an incomplete value", form
        place = statement["page"], statement["line"]
        if self.hidden[place]:
            return "display", self.hidden[place][0], form
        if self.reasons[place]:
            return "comparison", self.reasons[place][0][1], form
        return "page reading", "no statement recognised on the line", form


def detection(conn: sqlite3.Connection, state: Path, estate: Path, labels: Path) -> dict:
    tracer = _Tracer(conn, estate)
    statements = [one for one in detector_eval.load_statements(labels) if one["outcome"] == "outdated"]
    findings = detector_eval.load_findings(state, "wiki")
    rows = []
    for one in statements:
        if not any(detector_eval.covers(finding, one) for finding in findings):
            stage, why, form = tracer.lost_at(one)
            rows.append({**one, "stage": stage, "why": why, "source_format": form})
    return {"outdated": len(statements), "caught": len(statements) - len(rows),
            "lost_at": {stage: sum(row["stage"] == stage for row in rows) for stage in STAGES},
            "why": Counter(f"{row['stage']}: {row['why']}" for row in rows).most_common(),
            "source_formats": Counter(row["source_format"] for row in rows if row["stage"] == "source reading").most_common(), "lost": rows}


def _holds(question: dict, sources: list[dict]) -> bool:
    return facts_benchmark.outcome(question, sources) in ("right", "offered") if sources else False


def _found(conn: sqlite3.Connection, question: dict) -> str:
    """Where ``find`` gives the value for the question as it is worded: 'facts', 'text' or ''."""
    result = api.find(conn, question["question"], limit=5)
    offered = [source for fact in (result.get("service_facts") or {}).get("facts", []) for source in fact["sources"]]
    key = "label" if question["ledger_id"].split(".")[1] == "config_key" else "value"
    if question["type"] == "service_list":
        if _holds(question, [source for fact in (result.get("service_facts") or {}).get("facts", []) if fact["kind"] == "calls"
                             for source in fact["sources"]]):
            return "facts"
    elif any(compare_answer(question, str(source.get(key, ""))) == "correct" for source in offered):
        return "facts"
    texts = [text for hit in result["hits"] for text in (hit["text"], (hit.get("following") or {}).get("text", ""))]
    return "text" if any(compare_answer(question, line) in ("correct", "review") and _names(question, line)
                         for text in texts for line in text.split("\n") if line.strip()) else ""


def _reached(conn: sqlite3.Connection, question: dict) -> bool:
    """Whether the answer to a question of another kind stands on a line that ``find`` returns."""
    result = api.find(conn, question["question"], limit=10)
    lines = [line for hit in result["hits"] for text in (hit["text"], (hit.get("following") or {}).get("text", "")) for line in text.split("\n")]
    lines += [f"{source.get('value', '')} {source.get('text', '')}" for fact in (result.get("service_facts") or {}).get("facts", [])
              for source in fact["sources"]]
    return any(compare_answer(question, line) in ("correct", "review") and _names(question, line) for line in lines if line.strip())


def _names(question: dict, line: str) -> bool:
    accepted = question["accepted"]
    return all(str(one) in line for one in (accepted if isinstance(accepted, list) else [accepted]))


def retrieval(conn: sqlite3.Connection, estate: Path) -> dict:
    questions = [q for q in json.loads(questions_path(estate).read_text(encoding="utf-8"))["questions"] if q["kind"] == "fact"]
    scopes = {fact["id"]: fact["scope"]["environment"] for fact in json.loads((estate / "ledger.json").read_text(encoding="utf-8"))["facts"]}
    with tempfile.TemporaryDirectory() as folder:
        overlay.write(conn, Path(folder) / "overlay")
        written = json.loads((Path(folder) / "overlay" / overlay.MANIFEST).read_text(encoding="utf-8"))
    on_pages: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for one in written["facts"]:
        on_pages[one["service"].removeprefix("service:"), one["kind"]].append(one)
    rows, others, unreached = [], 0, []
    for question in questions:
        held = facts_benchmark.given(conn, question, scopes[question["ledger_id"]])
        if held is None:
            others += 1
            if not _reached(conn, question):
                unreached.append({"fact": question["ledger_id"], "question": question["question"]})
            continue
        service, key = question["ledger_id"].split(".")[:2]
        shown = [one for one in on_pages[service.replace("_", "-"), facts_benchmark.KINDS[key]]
                 if scopes[question["ledger_id"]] is None or scopes[question["ledger_id"]] in (one.get("environment") or scopes[question["ledger_id"]])]
        rows.append({"fact": question["ledger_id"], "question": question["question"], "changed": question["changed_by_change_set"],
                     "held": _holds(question, held), "overlay": _holds(question, shown), "find": _found(conn, question)})
    held = [row for row in rows if row["held"]]
    return {"other_questions": others, "other_unreached": len(unreached), "other_misses": unreached, "questions": len(rows), "held": len(held), "in_overlay": sum(row["overlay"] for row in held),
            "find_gives_it": Counter(row["find"] or "no" for row in held),
            "find_misses": [row for row in held if not row["find"]], "overlay_misses": [row for row in held if not row["overlay"]]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--estate", type=Path, required=True)
    parser.add_argument("--labels", type=Path, help="default: labels_r0.json of the estate")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    use_estate(args.estate)
    conn = store.open_index(args.state)
    try:
        result = {"detection": detection(conn, args.state, args.estate, args.labels or args.estate / "labels_r0.json"),
                  "retrieval": retrieval(conn, args.estate)}
    finally:
        conn.close()
    if args.out:
        args.out.write_bytes((json.dumps(result, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    print(json.dumps({"detection": {k: v for k, v in result["detection"].items() if k != "lost"},
                      "retrieval": {k: v for k, v in result["retrieval"].items() if not k.endswith("misses")}}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
