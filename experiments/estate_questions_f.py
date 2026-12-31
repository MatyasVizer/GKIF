"""Wording of the questions and task items for the sixth estate. See ``questions.py``."""

from __future__ import annotations

SEED = 20270422

WORDING = {
    "timeout.production": "What is the time budget of the {name} for one piece of work in production?",
    "timeout.staging": "What is the time budget of the {name} for one piece of work in staging?",
    "retries": "How often does the {name} retry a call that failed? Answer 0 if it does not retry.",
    "port": "Which port does the {name} use?",
    "replicas.production": "How many replicas does the {name} have in production?",
    "memory_limit": "How much memory does one replica of the {name} get?",
    "payload_limit": "What is the largest request body that the {name} takes?",
    "rate_limit": "What is the quota of one client at the {name}, in requests per minute?",
    "version": "Which version of the {name} is in use?",
    "endpoint.create": "Which request (method and path) adds a new entry to the {name}?",
    "endpoint.read": "Which request (method and path) returns one entry of the {name}?",
    "endpoint.cancel": "Which request (method and path) withdraws an entry from the {name}?",
    "owner": "Which team is responsible for the {name}?",
    "error_code": "Which error code does the {name} log when its time budget is used up?",
    "config_key": "Which setting holds the time budget of the {name}?",
    "dependencies": "Which of the company's own services does the {name} call? List all of them and no others.",
    "forbidden_caller": "Which service may not call the {name}?",
    "bid_record_retention": "How long are bid records kept?",
    "secret_lifetime": "How long may a secret be used before it has to be replaced?",
    "quiet_period": "How long before a sale does the quiet period without releases begin?",
    "warm_up": "How long before a sale are the services warmed up?",
}

TASKS = [
    ("add", "Visitors should see the estimate of an object on the website before the catalogue is printed. What must change, and "
            "where? Say which service works out the estimates, whether the website may call it, the request that returns one "
            "estimate, the port it is served on, and the quota that such calls count against.",
     ["frontroom", "guideprice"],
     ["guideprice.forbidden_caller", "guideprice.endpoint.read", "guideprice.port", "guideprice.rate_limit"]),
    ("add", "The carrier should learn the size and weight of a lot from its catalogue entry. What must change, and where? Name "
            "the service that plans shipments and all services it calls today, the team that looks after it, and the request "
            "that returns a catalogue entry.",
     ["cratework", "lotbook"],
     ["cratework.dependencies", "cratework.owner", "lotbook.endpoint.read"]),
    ("add", "A buyer who has not paid for a month should not get a paddle for the next sale. What must change, and where? Name "
            "the service that knows the invoices and the one that admits bidders, the port of the latter, the request that "
            "returns an invoice, and the team that has to agree to the change at the register.",
     ["hammerbill", "paddleroll"],
     ["paddleroll.port", "hammerbill.endpoint.read", "paddleroll.owner"]),
    ("add", "Sellers want to hand in objects from home, with photographs of about 20 MiB. What must change, and where? Name the "
            "services involved, the largest body each of them takes, the request that records a consignment, and the time the "
            "service behind it has for this in production.",
     ["frontroom", "consigndesk"],
     ["frontroom.payload_limit", "consigndesk.payload_limit", "consigndesk.endpoint.create", "consigndesk.timeout.production"]),
    ("add", "Collectors should be told when bidding opens on a lot they are waiting for. What must change, and where? Say which "
            "service writes to collectors and which team looks after it, whether it may ask the bidding engine directly, and "
            "how often it retries a failed call.",
     ["wantlist", "gavel"],
     ["wantlist.owner", "gavel.forbidden_caller", "wantlist.retries"]),
    ("add", "What a seller owes us as a buyer should be taken off the payout. What must change, and where? Name the service that "
            "pays the sellers, all services it calls today, the request that starts a payout and its port, and how often it "
            "retries.",
     ["sellerpay", "hammerbill"],
     ["sellerpay.dependencies", "sellerpay.endpoint.create", "sellerpay.port", "sellerpay.retries"]),
    ("error", ("guideprice", "timeout", {"estimate": "e-20417", "elapsed": "61s"}),
     ["guideprice"],
     ["guideprice.timeout.production", "guideprice.config_key", "guideprice.owner"]),
    ("error", ("consigndesk", "timeout", {"consignment": "c-8830", "elapsed": "23s"}),
     ["consigndesk", "guideprice"],
     ["consigndesk.timeout.production", "consigndesk.config_key", "guideprice.port"]),
    ("error", ("hammerbill", "timeout", {"invoice": "h-55102", "elapsed": "52s"}),
     ["hammerbill", "paddleroll"],
     ["hammerbill.timeout.staging", "hammerbill.retries", "paddleroll.port"]),
    ("error", ("provena", "timeout", {"register": "north-sea", "elapsed": "236s"}),
     ["provena"],
     ["provena.timeout.production", "provena.retries", "provena.dependencies"]),
    ("error", ("frontroom", "timeout", {"view": "sale-calendar", "elapsed": "19s"}),
     ["frontroom", "lotbook"],
     ["frontroom.timeout.production", "frontroom.dependencies", "lotbook.port"]),
    ("error", ("cratework", "second", {"shipment": "s-3096", "material": "tortoiseshell"}),
     ["cratework"],
     ["cratework.endpoint.read", "cratework.port", "cratework.owner"]),
]
ERROR_ENVIRONMENT = {"hammerbill": "staging"}
ERROR_ASK = {
    "guideprice": "the time budget in force, the setting that holds it, and the team to involve",
    "consigndesk": "the time budget in force, the setting that holds it, and the port of the service that works out estimates",
    "hammerbill": "the time budget in force, the number of retries, and the port of the service that knows the bidders",
    "provena": "the time budget in force, the number of retries, and all services it calls",
    "frontroom": "the time budget in force, all services it calls, and the port of the one that holds the lots",
    "cratework": "the request and the port with which the shipment can be looked up, and the team to involve",
}
