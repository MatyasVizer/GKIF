"""Wording of the questions and task items for the third estate. See ``questions.py``."""

from __future__ import annotations

SEED = 20270108

WORDING = {
    "timeout.production": "After what time does the {name} abort a request or job in production?",
    "timeout.staging": "After what time does the {name} abort a request in staging?",
    "retries": "How many retries does the {name} make when an outgoing call fails? Answer 0 if it makes none.",
    "port": "What is the port number of the {name}?",
    "replicas.production": "With how many replicas does the {name} run in production?",
    "memory_limit": "What is the memory cap for one replica of the {name}?",
    "payload_limit": "What is the maximum size of a request body for the {name}?",
    "rate_limit": "How many requests per minute does the {name} accept before it throttles?",
    "version": "What is the current version of the {name}?",
    "endpoint.create": "Which HTTP method and path creates a new entry in the {name}?",
    "endpoint.read": "Which HTTP method and path retrieves one entry from the {name}?",
    "endpoint.cancel": "Which HTTP method and path cancels or closes an entry in the {name}?",
    "owner": "Which team is the owner of the {name}?",
    "error_code": "Which error code does the {name} write when it runs into its own timeout?",
    "config_key": "Which environment variable holds the timeout of the {name}?",
    "dependencies": "On which of our services does the {name} depend at run time? Name every one of them and no others.",
    "forbidden_caller": "Which service is barred from calling the {name}?",
    "page_reply": "Within what time does a page have to be acknowledged?",
    "rota_length": "How long does one turn on the support rota last?",
    "audit_retention": "How long is the audit trail kept?",
    "staging_soak": "How long must a release soak in staging before it is promoted?",
}

TASKS = [
    ("add", "Practices want to attach a photograph of about 10 MiB when they register a sample on the website. What must "
            "change, and where? Name the services involved, the request body limit of each of them, and the existing call "
            "that registers a sample with the port it is served on.",
     ["practice-portal", "sample-registration"],
     ["practice-portal.payload_limit", "sample-registration.payload_limit", "sample-registration.endpoint.create",
      "sample-registration.port"]),
    ("add", "Practices should see on the website when the van will come. What must change, and where? Name the services, the "
            "existing call that returns a pickup and its port, how long that service works on a request in production, and "
            "which services the website depends on today.",
     ["practice-portal", "courier-booking"],
     ["courier-booking.endpoint.read", "courier-booking.port", "courier-booking.timeout.production",
      "practice-portal.dependencies"]),
    ("add", "An instrument run should be held back when the reagent batch it used has expired. What must change, and where? "
            "Name the services, the call that returns a batch and its port, the team that owns the batch data, and the time "
            "limit in production within which the run has to be accepted.",
     ["analyser-bridge", "reagent-stock"],
     ["reagent-stock.endpoint.read", "reagent-stock.port", "reagent-stock.owner", "analyser-bridge.timeout.production"]),
    ("add", "The monthly statement should show the normal range beside each billed test. What must change, and where? Name the "
            "services, the call that returns a range and its port, which services billing depends on today, and how many "
            "retries billing makes when a call fails.",
     ["test-billing", "reference-ranges"],
     ["reference-ranges.endpoint.read", "reference-ranges.port", "test-billing.dependencies", "test-billing.retries"]),
    ("add", "Practices ask to see results on the website before a vet has signed them. What must change, and where? Say which "
            "service holds unsigned results, whether the website may call it, which call the website can use for finished "
            "reports today, and which team has to agree.",
     ["practice-portal", "result-store", "report-composer"],
     ["result-store.forbidden_caller", "report-composer.endpoint.read", "result-store.owner"]),
    ("add", "When a vet asks for a fresh sample during review, a van should be booked automatically. What must change, and "
            "where? Say which service must not book the van itself, the call that books one, what happens when a call to a "
            "carrier fails, and the environment variable that limits the time for one review step.",
     ["review-queue", "courier-booking"],
     ["courier-booking.forbidden_caller", "courier-booking.endpoint.create", "courier-booking.retries",
      "review-queue.config_key"]),
    ("error", ("analyser-bridge", "timeout", {"run_id": "run-88213", "instrument": "chem-04", "elapsed": "266s"}),
     ["analyser-bridge", "result-store"],
     ["analyser-bridge.timeout.production", "analyser-bridge.config_key", "result-store.port"]),
    ("error", ("sample-registration", "timeout", {"sample_id": "s-4401972", "upstream": "result-store", "elapsed": "39s"}),
     ["sample-registration", "result-store"],
     ["sample-registration.timeout.staging", "sample-registration.config_key", "result-store.port"]),
    ("error", ("report-composer", "timeout", {"report_id": "rep-30718", "elapsed": "131s", "section": "normal-spans"}),
     ["report-composer", "reference-ranges"],
     ["report-composer.timeout.production", "report-composer.config_key", "reference-ranges.port"]),
    ("error", ("courier-booking", "timeout", {"pickup_id": "pk-5590", "carrier": "coldline", "elapsed": "47s"}),
     ["courier-booking"],
     ["courier-booking.timeout.production", "courier-booking.retries", "courier-booking.owner"]),
    ("error", ("tube-tracker", "timeout", {"rack": "R-17", "elapsed": "84s", "unread": "23"}),
     ["tube-tracker"],
     ["tube-tracker.timeout.production", "tube-tracker.retries", "tube-tracker.owner"]),
    ("error", ("reagent-stock", "second", {"batch_id": "bt-2096", "shelf": "C3", "day": "2026-12-10"}),
     ["reagent-stock", "analyser-bridge"],
     ["reagent-stock.owner", "reagent-stock.port"]),
]
ERROR_ENVIRONMENT = {"sample-registration": "staging"}
ERROR_ASK = {
    "analyser-bridge": "the timeout that applies and the variable that sets it, and the port of the service that keeps the results",
    "sample-registration": "the timeout that applies and the variable that sets it, and the port of the service that did not reply",
    "report-composer": "the timeout that applies and the variable that sets it, and the port of the service that supplies the normal ranges",
    "courier-booking": "the timeout that applies, how many retries there are, and the team to call in",
    "tube-tracker": "the timeout that applies, how many retries there are, and the team to call in",
    "reagent-stock": "which service of ours asks it about batches, the port it is reached on, and the team to call in",
}
