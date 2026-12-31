"""Write the frozen question set from the fact ledger.

    py -3.12 experiments/questions.py           write questions.json and questions.sha256
    py -3.12 experiments/questions.py --check   confirm that the file still has its recorded digest
    py -3.12 experiments/questions.py --estate experiments/estate_b    the same for another estate

The accepted answers are the values after the change set, because agents are tested after it. The
script builds both states of the ledger in memory, so its output is the same whether or not the
change set has been applied on disk. It never looks at a wiki.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import random
import sys
from pathlib import Path
from types import ModuleType

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments import estate_data  # noqa: E402
from experiments.estate_gen import ESTATE_DIR, data_of, ledger, write_json  # noqa: E402

HERE = Path(__file__).resolve().parent
QUESTIONS, DIGEST = HERE / "questions.json", HERE / "questions.sha256"
SEED = 20261222
FACT_QUESTIONS = 60

# Ledger id without the service, to question text. {name} is the service's everyday name.
WORDING = {
    "timeout.production": "What is the request timeout of the {name} in production?",
    "timeout.staging": "What is the request timeout of the {name} in staging?",
    "retries": "How many times does the {name} retry a failed call to another service? Answer 0 if it does not retry.",
    "port": "Which port does the {name} listen on?",
    "replicas.production": "How many replicas of the {name} run in production?",
    "memory_limit": "What is the memory limit of one replica of the {name}?",
    "payload_limit": "What is the largest request body the {name} accepts?",
    "rate_limit": "How many requests per minute may a caller send to the {name}?",
    "version": "Which version of the {name} is the current release?",
    "endpoint.create": "Which endpoint (method and path) of the {name} takes a new record?",
    "endpoint.read": "Which endpoint (method and path) of the {name} returns one existing record?",
    "owner": "Which team owns the {name}?",
    "error_code": "Which error code does the {name} log when a request runs out of time?",
    "config_key": "Which configuration key sets the request timeout of the {name}?",
    "dependencies": "Which of our other services does the {name} call at run time? List all of them and no others.",
    "forbidden_caller": "Which service must not call the {name}?",
    "acknowledge_time": "Within what time must a page be acknowledged by the person on call?",
    "escalation_time": "After what time without acknowledgement does a page go to the owning team's lead?",
    "log_retention": "How long are logs kept?",
    "soak_time": "How long is a new release watched before the next one may start?",
}

# Task items. "must_name" are services, "facts" ledger ids whose current value the answer has to use.
TASKS = [
    ("add", "We want to add a \"cancel a refund claim\" call to the refund service. It has to book a counter-entry in the "
            "ledger and tell the merchant. What must change, and where? Name the services and files involved, the existing "
            "endpoint it sits beside, the addresses (service and port) it will call, and the time limit it has to respect in production.",
     ["casselyn-refunds", "marrow-ledger", "ospry-notify"],
     ["casselyn-refunds.endpoint.create", "casselyn-refunds.timeout.production", "marrow-ledger.port", "ospry-notify.port"]),
    ("add", "Merchants should see the state of a return on the public site. What must change, and where, to let this through "
            "the gateway? Name the services involved, the existing endpoint to use, the port it is served on, and the team "
            "that has to agree.",
     ["thrushgate", "wexel-returns"],
     ["wexel-returns.endpoint.read", "wexel-returns.port", "wexel-returns.owner"]),
    ("add", "We want merchants to send bookings with scanned receipts of about 2 MiB to the ledger service. What must change, "
            "and where? Say whether the present request size limit allows it, which service must not make this call, and what "
            "the caller has to know about repeated attempts.",
     ["marrow-ledger", "wexel-returns"],
     ["marrow-ledger.payload_limit", "marrow-ledger.forbidden_caller", "marrow-ledger.retries"]),
    ("add", "The order service should show a picture and the handling class of each article in a draft. What must change, and "
            "where? Say which service holds the data, its read endpoint and port, whether the order service calls it today, "
            "and which team owns it.",
     ["brindle-orders", "pellin-catalog"],
     ["pellin-catalog.endpoint.read", "pellin-catalog.port", "pellin-catalog.owner", "brindle-orders.dependencies"]),
    ("add", "We want to add a text message when a pickup slot is moved. What must change, and where? Name the services, the "
            "endpoint and port to call, what happens if the message fails to go out, and the team to talk to about the "
            "service that moves the slot.",
     ["lindrop-dispatch", "ospry-notify"],
     ["ospry-notify.endpoint.create", "ospry-notify.port", "ospry-notify.retries", "lindrop-dispatch.owner"]),
    ("add", "We want to show shipping prices on the public site before login. What must change, and where? Say which service "
            "has the prices, whether the gateway may call it, which service prices should go through, and the rate limit "
            "at the gateway that this traffic will count against.",
     ["varnholt-pricing", "thrushgate", "brindle-orders"],
     ["varnholt-pricing.forbidden_caller", "thrushgate.rate_limit"]),
    ("error", ("casselyn-refunds", "timeout", {"claim_id": "c-48213", "elapsed_ms": "26310"}),
     ["casselyn-refunds", "marrow-ledger"],
     ["casselyn-refunds.timeout.production", "casselyn-refunds.config_key", "marrow-ledger.port"]),
    ("error", ("brindle-orders", "timeout", {"draft_id": "d-90117", "upstream": "varnholt-pricing", "elapsed_ms": "17840"}),
     ["brindle-orders", "varnholt-pricing"],
     ["brindle-orders.timeout.production", "brindle-orders.config_key", "varnholt-pricing.port"]),
    ("error", ("wexel-returns", "timeout", {"slip_id": "s-3307", "elapsed_ms": "41220"}),
     ["wexel-returns", "casselyn-refunds"],
     ["wexel-returns.timeout.staging", "wexel-returns.config_key", "casselyn-refunds.port"]),
    ("error", ("lindrop-dispatch", "timeout", {"carrier": "northline", "slotId": "p-7781", "elapsedMs": "28450"}),
     ["lindrop-dispatch"],
     ["lindrop-dispatch.timeout.production", "lindrop-dispatch.retries", "lindrop-dispatch.owner"]),
    ("error", ("ospry-notify", "timeout", {"noticeId": "n-66120", "relay": "mail-2", "elapsedMs": "9120"}),
     ["ospry-notify"],
     ["ospry-notify.timeout.production", "ospry-notify.retries", "ospry-notify.owner"]),
    ("error", ("marrow-ledger", "second", {"booking_no": "b-120044", "close_date": "2026-12-01"}),
     ["marrow-ledger", "casselyn-refunds", "brindle-orders"],
     ["marrow-ledger.retries", "marrow-ledger.owner"]),
]
# The elapsed times above are well over both the old and the new limit, so that a log line does not
# give away which limit is current.
ERROR_ENVIRONMENT = {"wexel-returns": "staging"}
ERROR_ASK = {
    "casselyn-refunds": "the configured time limit and the key that sets it, and the address of the service it was waiting for",
    "brindle-orders": "the configured time limit and the key that sets it, and the port of the service it was waiting for",
    "wexel-returns": "the configured time limit and the key that sets it, and the port of the service it was waiting for",
    "lindrop-dispatch": "the configured time limit, how often the call is repeated, and the team to involve",
    "ospry-notify": "the configured time limit, whether the call is repeated, and the team to involve",
    "marrow-ledger": "which of our services can have sent the request, whether the ledger repeats it, and the team to involve",
}


def questions_path(estate: Path) -> Path:
    """The question file of an estate. The first estate keeps its file one level up."""
    own = estate / "questions.json"
    return own if own.exists() or (estate / "estate.json").exists() else QUESTIONS


def wording_of(source: ModuleType) -> ModuleType:
    """The module with WORDING, TASKS, ERROR_ENVIRONMENT, ERROR_ASK and SEED for an estate."""
    return importlib.import_module(getattr(source, "QUESTIONS", "experiments.questions"))


def log_line(service: str, which: str, values: dict[str, str], source: ModuleType = estate_data) -> str:
    """A log line made from one of the estate's own error strings."""
    data = source.SERVICES[service]
    code, message = (data["error_code"], data["timeout_error"]) if which == "timeout" else data["second_error"]
    environment = wording_of(source).ERROR_ENVIRONMENT.get(service, "production")
    return f"2026-12-14T09:31:07Z ERROR [{environment}] {service} {code}: {message.format(**values)}"


def suffix(fact: dict) -> str:
    return fact["id"].split(".", 1)[1]


def choose_facts(facts: list[dict], seed: int) -> list[dict]:
    """All changed facts, then unchanged ones, always taking the least used type and service next.

    A fact that no longer exists has no value to accept as an answer and is left out.
    """
    chosen = [fact for fact in facts if fact["previous_value"] is not None and fact["value"] is not None]
    pool = [fact for fact in facts if fact["previous_value"] is None]
    random.Random(seed).shuffle(pool)
    while len(chosen) < FACT_QUESTIONS:
        def used(fact: dict) -> tuple[int, int]:
            return (sum(suffix(c) == suffix(fact) for c in chosen), sum(c["service"] == fact["service"] for c in chosen))
        best = min(pool, key=used)
        pool.remove(best)
        chosen.append(best)
    return chosen


def fact_question(fact: dict, source: ModuleType) -> dict:
    services = source.SERVICES
    name = services[fact["service"]]["nickname"] if fact["service"] in services else ""
    if name:
        name = f"{name} ({fact['service']})"
    return {
        "kind": "fact", "question": wording_of(source).WORDING[suffix(fact)].format(name=name), "ledger_id": fact["id"],
        "service": fact["service"], "type": fact["type"], "accepted": fact["value"], "unit": fact["unit"],
        "outdated": fact["previous_value"], "changed_by_change_set": fact["previous_value"] is not None,
    }


def task_item(task: tuple, by_id: dict[str, dict], source: ModuleType) -> dict:
    kind, subject, must_name, fact_ids = task
    if kind == "add":
        text = subject
    else:
        service = subject[0]
        text = (f"This line appeared in the log:\n\n    {log_line(*subject, source)}\n\nWhat should be checked, and in what order? "
                f"Include {wording_of(source).ERROR_ASK[service]}.")
    facts = [by_id[fact_id] for fact_id in fact_ids]
    return {
        "kind": f"task_{kind}", "question": text,
        "rubric": {
            "services": must_name,
            "facts": [{"ledger_id": f["id"], "type": f["type"], "value": f["value"], "unit": f["unit"]} for f in facts
                      if f["value"] is not None],
            "must_not_use": [{"ledger_id": f["id"], "type": f["type"], "value": f["previous_value"], "unit": f["unit"]}
                             for f in facts if f["previous_value"] is not None],
        },
    }


def build(source: ModuleType = estate_data) -> dict:
    """The whole question set as data."""
    words = wording_of(source)
    facts = ledger(True, source)["facts"]
    by_id = {fact["id"]: fact for fact in facts}
    questions = [fact_question(fact, source) for fact in choose_facts(facts, words.SEED)]
    random.Random(words.SEED + 1).shuffle(questions)
    tasks = [task_item(task, by_id, source) for task in words.TASKS]
    random.Random(words.SEED + 2).shuffle(tasks)
    numbered = [{"id": f"Q{i:02d}", **q} for i, q in enumerate(questions, 1)]
    numbered += [{"id": f"T{i:02d}", **t} for i, t in enumerate(tasks, 1)]
    return {"seed": words.SEED, "source": "fact ledger only", "questions": numbered}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def is_frozen(path: Path = QUESTIONS, record: Path = DIGEST) -> bool:
    return record.read_text(encoding="utf-8").split()[0] == digest(path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--estate", type=Path, default=ESTATE_DIR)
    args = parser.parse_args()
    source, path = data_of(args.estate), questions_path(args.estate)
    record = path.with_suffix(".sha256")
    if args.check:
        ok = is_frozen(path, record)
        print("unchanged" if ok else "CHANGED since the digest was recorded")
        return 0 if ok else 1
    write_json(path, build(source))
    record.write_bytes(f"{digest(path)}  questions.json\n".encode())
    questions = build(source)["questions"]
    facts = [q for q in questions if q["kind"] == "fact"]
    print(json.dumps({
        "fact_questions": len(facts), "changed": sum(q["changed_by_change_set"] for q in facts),
        "by_type": {t: sum(q["type"] == t for q in facts) for t in sorted({q["type"] for q in facts})},
        "by_service": {s: sum(q["service"] == s for q in facts) for s in [*source.SERVICES, "platform"]},
        "task_items": {k: sum(q["kind"] == k for q in questions) for k in ("task_add", "task_error")},
        "sha256": digest(path)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
