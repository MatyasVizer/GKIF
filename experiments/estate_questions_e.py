"""Wording of the questions and task items for the fifth estate. See ``questions.py``."""

from __future__ import annotations

SEED = 20270314

WORDING = {
    "timeout.production": "In production, after how long does the {name} give up on one piece of work?",
    "timeout.staging": "In staging, after how long does the {name} give up on one piece of work?",
    "retries": "How many retries does the {name} make after one of its calls has failed? Answer 0 if it makes none.",
    "port": "On which port can the {name} be reached?",
    "replicas.production": "How many instances of the {name} run in production?",
    "memory_limit": "How much memory may one instance of the {name} use?",
    "payload_limit": "How large may the body of a request to the {name} be at most?",
    "rate_limit": "How many requests per minute does the gateway let one client send to the {name}?",
    "version": "What is the live version of the {name}?",
    "endpoint.create": "With which request (method and path) does one create something new in the {name}?",
    "endpoint.read": "With which request (method and path) does one fetch a single entry from the {name}?",
    "endpoint.cancel": "With which request (method and path) does one end or withdraw an entry in the {name}?",
    "owner": "Which team owns the {name}?",
    "error_code": "Which error code does the {name} write when its time is up?",
    "config_key": "What is the setting called that holds the time limit of the {name}?",
    "dependencies": "Which of the company's other services does the {name} call? Give the complete list and nothing else.",
    "forbidden_caller": "Which service is forbidden to call the {name}?",
    "tablet_session": "How long does a session on a depot tablet last before one has to sign in again?",
    "backup_retention": "How long are database backups kept?",
    "rollback_window": "For how long after a release may it be rolled back without asking anybody?",
    "handover_overlap": "How long do the old and the new person on call overlap at a handover?",
}

TASKS = [
    ("add", "Customers want to see on the web pages when the lorry with their machine will arrive. What must change, and where? "
            "Say which service knows the trips, whether the web pages may call it, the request that returns one trip, the port "
            "it is served on, and the team that has to agree.",
     ["web-counter", "haulage-planner"],
     ["haulage-planner.forbidden_caller", "haulage-planner.endpoint.read", "haulage-planner.port", "haulage-planner.owner"]),
    ("add", "When a machine comes back damaged, part of the deposit should be kept. What must change, and where? Say whether the "
            "workshop may ask for this directly, which service holds the deposit and on which port, the request that reserves a "
            "deposit today, and the service through which it has to go.",
     ["workshop-queue", "deposit-box", "hire-desk"],
     ["deposit-box.forbidden_caller", "deposit-box.port", "deposit-box.endpoint.create"]),
    ("add", "The big screen in the yard should show how far the repair of a machine has got. What must change, and where? Name the "
            "services, the request that returns the state of a repair and its port, the number of requests per minute this "
            "traffic counts against, and the present port of the service behind the screen.",
     ["yard-board", "workshop-queue"],
     ["workshop-queue.endpoint.read", "workshop-queue.port", "workshop-queue.rate_limit", "yard-board.port"]),
    ("add", "Invoices should charge for the engine hours that were really used. What must change, and where? Name the service that "
            "collects the hours and the one that writes the invoices, the services the latter calls today, how many retries it "
            "makes, and the team that looks after it.",
     ["machine-pulse", "invoice-press"],
     ["invoice-press.dependencies", "invoice-press.retries", "invoice-press.owner"]),
    ("add", "Builders should be able to attach a site plan of about 5 MiB to an enquiry, and it should end up in the contract. What "
            "must change, and where? Name the services involved, the largest body each of them takes, and the request that "
            "creates a contract with the port it is served on.",
     ["web-counter", "hire-desk"],
     ["web-counter.payload_limit", "hire-desk.payload_limit", "hire-desk.endpoint.create", "hire-desk.port"]),
    ("add", "Price changes should be announced to customers with a running contract. What must change, and where? Name the service "
            "with the prices, the team that owns it, the request that adds a price, and how long the service with the contracts "
            "may take in production.",
     ["price-list", "hire-desk"],
     ["price-list.owner", "price-list.endpoint.create", "hire-desk.timeout.production"]),
    ("error", ("haulage-planner", "timeout", {"trip": "t-30982", "elapsed": "127s"}),
     ["haulage-planner", "yard-board"],
     ["haulage-planner.timeout.production", "haulage-planner.config_key", "yard-board.port"]),
    ("error", ("hire-desk", "timeout", {"contract": "k-558214", "elapsed": "22s"}),
     ["hire-desk", "price-list"],
     ["hire-desk.timeout.production", "hire-desk.config_key", "price-list.port"]),
    ("error", ("web-counter", "timeout", {"page": "excavators", "elapsed": "38s"}),
     ["web-counter", "hire-desk"],
     ["web-counter.timeout.staging", "web-counter.dependencies", "hire-desk.port"]),
    ("error", ("machine-pulse", "timeout", {"batch": "b-7741", "elapsed": "203s"}),
     ["machine-pulse"],
     ["machine-pulse.timeout.production", "machine-pulse.retries", "machine-pulse.owner"]),
    ("error", ("price-list", "timeout", {"price": "mini-digger-week", "elapsed": "2750ms"}),
     ["price-list"],
     ["price-list.timeout.production", "price-list.config_key", "price-list.owner"]),
    ("error", ("workshop-queue", "second", {"job": "j-61120", "part": "hyd-204"}),
     ["workshop-queue"],
     ["workshop-queue.endpoint.read", "workshop-queue.port", "workshop-queue.owner"]),
]
ERROR_ENVIRONMENT = {"web-counter": "staging"}
ERROR_ASK = {
    "haulage-planner": "the time limit in force, the name of its setting, and the port of the service that knows the yards",
    "hire-desk": "the time limit in force, the name of its setting, and the port of the service that knows the prices",
    "web-counter": "the time limit in force, all services it calls, and the port of the one that keeps the contracts",
    "machine-pulse": "the time limit in force, the number of retries, and the team to call",
    "price-list": "the time limit in force, the name of its setting, and the team to call",
    "workshop-queue": "the request and the port with which the state of the job can be fetched, and the team to call",
}
