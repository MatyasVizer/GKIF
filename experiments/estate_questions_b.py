"""Wording of the questions and task items for the second estate. See ``questions.py``."""

from __future__ import annotations

SEED = 20261224

WORDING = {
    "timeout.production": "How long may a single request or job of the {name} take in production before it is cut off?",
    "timeout.staging": "What time limit applies to one request of the {name} in staging?",
    "retries": "How often does the {name} try a failed outgoing call again? Answer 0 if it does not.",
    "port": "On which port can the {name} be reached?",
    "replicas.production": "How many copies of the {name} do we run in production?",
    "memory_limit": "How much memory may one copy of the {name} use at most?",
    "payload_limit": "How large may the body of a request to the {name} be?",
    "rate_limit": "What is the rate limit of the {name}, in requests per minute?",
    "version": "Which release of the {name} is running?",
    "endpoint.create": "With which call (method and path) does one create something in the {name}?",
    "endpoint.read": "With which call (method and path) does one fetch a single item from the {name}?",
    "endpoint.cancel": "With which call (method and path) does one withdraw or end something in the {name}?",
    "owner": "Which crew is responsible for the {name}?",
    "error_code": "Which code appears in the log when the {name} exceeds its time limit?",
    "config_key": "What is the name of the setting that holds the time limit of the {name}?",
    "dependencies": "Which other services of ours does the {name} call? Give the complete list and nothing else.",
    "forbidden_caller": "Which service is not allowed to call the {name}?",
    "first_response": "How quickly does the person on duty have to answer a page?",
    "handover_length": "How long is a shift of the person on duty?",
    "backup_retention": "How long do we keep backups?",
    "freeze_length": "How long is the release freeze before an invoice run?",
}

TASKS = [
    ("add", "We want to let the office start an invoice run for a single household. What must change, and where? Name the "
            "services involved, the existing call that starts a run, the port and the setting name of the tariff lookup it "
            "relies on, and which service must not be the one that triggers it.",
     ["corvane", "brackle"],
     ["corvane.endpoint.create", "brackle.port", "brackle.config_key", "corvane.forbidden_caller"]),
    ("add", "Members should be able to see on the portal when the fitter will arrive. What must change, and where? Name the "
            "services, the existing call that returns the visit and its port, how many requests per minute that service "
            "accepts, and how long the portal waits in production before it gives up.",
     ["dunmere", "yarrick"],
     ["yarrick.endpoint.read", "yarrick.port", "yarrick.rate_limit", "dunmere.timeout.production"]),
    ("add", "We want to send members a letter when a payment could not be matched. What must change, and where? Say which "
            "services are involved, whether the matcher already calls the letter service, the call that makes a letter and "
            "its port, what happens when that call fails on the matcher's side, and the crew to talk to about letters.",
     ["wendle", "fenwright"],
     ["fenwright.endpoint.create", "fenwright.port", "wendle.retries", "fenwright.owner", "wendle.dependencies"]),
    ("add", "We want to show a member's consumption of the last ten years on the portal. What must change, and where? Say "
            "which service has the data, whether the portal may call it directly, which call returns an entry, and the crew "
            "that has to agree.",
     ["dunmere", "ostwick"],
     ["ostwick.forbidden_caller", "ostwick.endpoint.read", "ostwick.owner"]),
    ("add", "A closed valve should show up in the fitter's plan. What must change, and where? Name the services, the call "
            "that returns a valve order and its port, what to know about sending an order twice, and which services the "
            "planner calls today.",
     ["lathby", "yarrick"],
     ["lathby.endpoint.read", "lathby.port", "lathby.retries", "yarrick.dependencies"]),
    ("add", "We want to raise an alarm at once when a collector sends readings with a bad signature. What must change, and "
            "where? Say which service notices it, whether that service may call the alarm service, which service raises "
            "alarms about readings today, and the time limit of the noticing service in production.",
     ["tambrel", "mossop", "skerrow"],
     ["mossop.forbidden_caller", "tambrel.timeout.production"]),
    ("error", ("tambrel", "timeout", {"reading_id": "r-5520917", "collector": "k-204", "elapsed": "58s"}),
     ["tambrel", "ostwick"],
     ["tambrel.timeout.production", "tambrel.config_key", "ostwick.port"]),
    ("error", ("corvane", "timeout", {"run_id": "q3-02", "household": "h-77120", "upstream": "brackle", "elapsed": "104s"}),
     ["corvane", "brackle"],
     ["corvane.timeout.staging", "corvane.config_key", "brackle.port"]),
    ("error", ("dunmere", "timeout", {"page": "/visits", "elapsed": "17s", "upstream": "yarrick"}),
     ["dunmere", "yarrick"],
     ["dunmere.timeout.production", "dunmere.config_key", "yarrick.port"]),
    ("error", ("wendle", "timeout", {"batch_id": "b-1207", "elapsed": "118s", "left": "342"}),
     ["wendle"],
     ["wendle.timeout.production", "wendle.retries", "wendle.owner"]),
    ("error", ("fenwright", "timeout", {"letter_id": "l-90433", "elapsed": "61s", "template": "reminder-2"}),
     ["fenwright"],
     ["fenwright.timeout.production", "fenwright.retries", "fenwright.owner"]),
    ("error", ("ostwick", "second", {"entry_id": "e-3310087", "earlier_id": "e-3298114"}),
     ["ostwick", "tambrel"],
     ["ostwick.owner", "ostwick.port"]),
]
ERROR_ENVIRONMENT = {"corvane": "staging"}
ERROR_ASK = {
    "tambrel": "the time limit in force and the setting that holds it, and the port of the service that should have stored the reading",
    "corvane": "the time limit in force and the setting that holds it, and the port of the service it was waiting for",
    "dunmere": "the time limit in force and the setting that holds it, and the port of the service it was waiting for",
    "wendle": "the time limit in force, whether failed calls are tried again, and the crew to involve",
    "fenwright": "the time limit in force, whether failed calls are tried again, and the crew to involve",
    "ostwick": "which service writes readings into it, the port it is reached on, and the crew to involve",
}
