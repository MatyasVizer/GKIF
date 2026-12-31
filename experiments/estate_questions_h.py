"""Wording of the questions and task items for the eighth estate. See ``questions.py``."""

from __future__ import annotations

SEED = 20290406

WORDING = {
    "timeout.production": "What is the max wait of the {name} in production?",
    "timeout.staging": "What is the max wait of the {name} in staging?",
    "retries": "How many retries is the {name} allowed after a call to another program has failed? Answer 0 if it is allowed none.",
    "port": "On which port can the {name} be reached?",
    "replicas.production": "How many copies of the {name} are there in production?",
    "memory_limit": "How much memory may one copy of the {name} use at most?",
    "payload_limit": "How large may the body of a request to the {name} be?",
    "rate_limit": "How many requests per minute does the edge let one key send to the {name}?",
    "version": "What is the current release number of the {name}?",
    "endpoint.create": "With which method and path does one add something new to the {name}?",
    "endpoint.read": "With which method and path does one fetch a single item from the {name}?",
    "endpoint.cancel": "With which method and path does one withdraw an item from the {name}?",
    "owner": "Which team is responsible for the {name}?",
    "error_code": "Which code does the {name} write to the log when its max wait is over?",
    "config_key": "Under what name is the max wait of the {name} set?",
    "dependencies": "Which of our other programs does the {name} call? Give the complete list and nothing besides.",
    "forbidden_caller": "Which program is barred from calling the {name}?",
    "recording_retention": "How long do we keep the recordings of our broadcasts?",
    "change_freeze": "How long before an outside broadcast does the change freeze begin?",
    "silence_alarm": "After how much silence does the alarm go off?",
    "studio_answer": "Within what time must the person on call answer a studio?",
}

TASKS = [
    ("add", "Listeners would like to see the composer of the song that is playing, right in the app. What must change, and "
            "where? Say which program holds the composers, whether the app backend may call it, the method and path that "
            "return one recording, and the port.",
     ["solano", "tramontana"],
     ["tramontana.forbidden_caller", "tramontana.endpoint.read", "tramontana.port"]),
    ("add", "The sales people want an advertisement to start by itself when a break begins, so airtime sales should place the "
            "cue. What must change, and where? Name the programs involved, everything that airtime sales calls today, the "
            "method and path for placing a cue, how many retries airtime sales is allowed after a failed call, and the port of "
            "the program that starts the cue.",
     ["levanter", "chinook"],
     ["levanter.dependencies", "chinook.endpoint.create", "levanter.retries", "chinook.port"]),
    ("add", "Transcripts should appear beside each podcast episode, with the names of the speakers. What must change, and "
            "where? Name the program that writes transcripts and the team responsible for it, the method and path that return "
            "one episode, and the largest body that may be sent with an episode.",
     ["harmattan", "ostro"],
     ["harmattan.owner", "ostro.endpoint.read", "ostro.payload_limit"]),
    ("add", "We want to send listeners a birthday greeting in the app. What must change, and where? Say which program knows "
            "the listeners, its port and its current release, the method and path that return one listener, and which "
            "program is barred from calling it.",
     ["zephyr", "solano"],
     ["zephyr.port", "zephyr.version", "zephyr.endpoint.read", "zephyr.forbidden_caller"]),
    ("add", "A sixth station is to be streamed from next month, which will bring many more requests. What must change, and "
            "where? Name the program that makes the streams and the team responsible for it, the memory one copy may use, "
            "the rate limit for one key, and the number of copies in production.",
     ["bora"],
     ["bora.owner", "bora.memory_limit", "bora.rate_limit", "bora.replicas.production"]),
    ("add", "Songs that are played in podcasts are to be reported to the collecting societies too. What must change, and where? "
            "Name the program that makes the report, everything it calls today, its max wait in production, and the setting "
            "for that.",
     ["pampero", "ostro"],
     ["pampero.dependencies", "pampero.timeout.production", "pampero.config_key"]),
    ("error", ("tramontana", "timeout", {"recording": "rc-50712", "elapsed": "18s"}),
     ["tramontana"],
     ["tramontana.timeout.production", "tramontana.config_key", "tramontana.owner"]),
    ("error", ("levanter", "timeout", {"booking": "ab-2291", "elapsed": "41s"}),
     ["levanter", "sirocco"],
     ["levanter.timeout.production", "levanter.retries", "sirocco.port"]),
    ("error", ("sirocco", "timeout", {"programme": "pg-8816", "elapsed": "58s"}),
     ["sirocco", "tramontana"],
     ["sirocco.timeout.staging", "sirocco.retries", "tramontana.port"]),
    ("error", ("ostro", "timeout", {"episode": "ep-1409", "elapsed": "395s"}),
     ["ostro"],
     ["ostro.timeout.production", "ostro.config_key", "ostro.dependencies"]),
    ("error", ("khamsin", "timeout", {"agency": "northwire", "elapsed": "112s"}),
     ["khamsin"],
     ["khamsin.timeout.production", "khamsin.config_key", "khamsin.owner"]),
    ("error", ("solano", "second", {"request": "sr-66031", "listener": "ls-908"}),
     ["solano", "zephyr"],
     ["solano.endpoint.read", "zephyr.port", "solano.owner"]),
]
ERROR_ENVIRONMENT = {"sirocco": "staging"}
ERROR_ASK = {
    "tramontana": "the max wait that applies, the name under which it is set, and the team to call",
    "levanter": "the max wait that applies, how many retries are allowed after a failed call, and the port of the programme schedule",
    "sirocco": "the max wait that applies, how many retries are allowed after a failed call, and the port of the program it was waiting for",
    "ostro": "the max wait that applies, the name under which it is set, and every program it calls",
    "khamsin": "the max wait that applies, the name under which it is set, and the team to call",
    "solano": "the method and path with which the song request can be looked up, the port of the program that knows the listener, "
              "and the team to call",
}
