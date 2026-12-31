"""Wording of the questions and task items for the seventh estate. See ``questions.py``."""

from __future__ import annotations

SEED = 20280117

WORDING = {
    "timeout.production": "How long does the {name} work on one job in production before it gives up?",
    "timeout.staging": "How long does the {name} work on one job in staging before it gives up?",
    "retries": "If a call by the {name} to another service fails, how many retries follow? Answer 0 if there are none.",
    "port": "What is the port number of the {name}?",
    "replicas.production": "In how many copies does the {name} run in production?",
    "memory_limit": "What is the memory limit of a single copy of the {name}?",
    "payload_limit": "Up to what size does the {name} accept the body of a request?",
    "rate_limit": "How many requests per minute may one client send to the {name} through the gateway?",
    "version": "Which release of the {name} is running at present?",
    "endpoint.create": "What is the request (method and path) for creating an entry in the {name}?",
    "endpoint.read": "What is the request (method and path) for reading one entry of the {name}?",
    "endpoint.cancel": "What is the request (method and path) for cancelling an entry in the {name}?",
    "owner": "Which squad looks after the {name}?",
    "error_code": "What error code appears in the log when the {name} has run out of time?",
    "config_key": "What is the name of the setting for the time limit of the {name}?",
    "dependencies": "Which other services of the company does the {name} call? Name every one of them and nothing else.",
    "forbidden_caller": "Which service must keep away from the {name} and never call it?",
    "batch_record_retention": "For how long are batch records stored?",
    "order_cut_off": "How long before the first bake is the order cut-off?",
    "trial_run": "How long does a new release run on trial at one bakery before the others get it?",
    "call_back": "Within what time must the engineer on standby call back?",
}

TASKS = [
    ("add", "Shopkeepers would like to see on their web pages which flour is in a loaf, straight from the recipe. What must "
            "change, and where? Say which service holds the recipes, whether the web pages may call it, the request that "
            "returns one recipe, its port, and the limit on requests per minute that applies there.",
     ["chapati", "lavash"],
     ["lavash.forbidden_caller", "lavash.endpoint.read", "lavash.port", "lavash.rate_limit"]),
    ("add", "The label on a bag should show the lot number of the flour. What must change, and where? Name the service that "
            "prints the labels and every service it calls today, the squad that looks after it, and the request that returns "
            "one delivery of ingredients.",
     ["challah", "stollen"],
     ["challah.dependencies", "challah.owner", "stollen.endpoint.read"]),
    ("add", "Drivers should be told before they leave how many crates each shop still has. What must change, and where? Name "
            "the service that plans the rounds and the one that counts the crates, the port of the latter, the request that "
            "creates a round, and the time the planning may take in production.",
     ["injera", "farinata"],
     ["farinata.port", "injera.endpoint.create", "injera.timeout.production"]),
    ("add", "Shops should be able to attach a photograph of about 4 MiB to an order, taken on the web pages. What must change, "
            "and where? Name the services involved, the largest body each of them accepts, the request that creates an order, "
            "and the memory limit of one copy of the service that keeps the orders.",
     ["chapati", "bannock"],
     ["chapati.payload_limit", "bannock.payload_limit", "bannock.endpoint.create", "bannock.memory_limit"]),
    ("add", "The forecast should take into account what is left on the shelves. What must change, and where? Say which squad "
            "looks after the forecast, whether it may ask the service that counts the ingredients, and which services it "
            "calls today.",
     ["ciabatta", "stollen"],
     ["ciabatta.owner", "stollen.forbidden_caller", "ciabatta.dependencies"]),
    ("add", "Shops should be charged for crates that do not come back. What must change, and where? Name the service that "
            "writes the statements, every service it calls today, the request that creates a statement and its port, and how "
            "many retries follow a failed call.",
     ["panettone", "farinata"],
     ["panettone.dependencies", "panettone.endpoint.create", "panettone.port", "panettone.retries"]),
    ("error", ("focaccia", "timeout", {"plan": "bp-7714", "elapsed": "133s"}),
     ["focaccia"],
     ["focaccia.timeout.production", "focaccia.config_key", "focaccia.owner"]),
    ("error", ("stollen", "timeout", {"delivery": "gi-20931", "elapsed": "37s"}),
     ["stollen", "lavash"],
     ["stollen.timeout.production", "stollen.config_key", "lavash.port"]),
    ("error", ("panettone", "timeout", {"statement": "st-4408", "elapsed": "66s"}),
     ["panettone", "bannock"],
     ["panettone.timeout.staging", "panettone.retries", "bannock.port"]),
    ("error", ("injera", "timeout", {"round": "dr-318", "elapsed": "49s"}),
     ["injera", "farinata"],
     ["injera.timeout.production", "injera.retries", "farinata.port"]),
    ("error", ("chapati", "timeout", {"part": "open-orders", "elapsed": "24s"}),
     ["chapati"],
     ["chapati.timeout.production", "chapati.dependencies", "chapati.config_key"]),
    ("error", ("challah", "second", {"label": "lb-90022", "recipe": "r-151"}),
     ["challah", "lavash"],
     ["challah.owner", "challah.endpoint.read", "lavash.endpoint.read"]),
]
ERROR_ENVIRONMENT = {"panettone": "staging"}
ERROR_ASK = {
    "focaccia": "the time limit that applies, the setting behind it, and the squad to involve",
    "stollen": "the time limit that applies, the setting behind it, and the port of the service that holds the recipes",
    "panettone": "the time limit that applies, how many retries follow a failed call, and the port of the service that keeps the orders",
    "injera": "the time limit that applies, how many retries follow a failed call, and the port of the service that counts the crates",
    "chapati": "the time limit that applies, the setting behind it, and every service it calls",
    "challah": "the requests with which the label and the recipe can be looked up, and the squad to involve",
}
