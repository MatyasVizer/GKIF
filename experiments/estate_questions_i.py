"""Wording of the questions and task items for the ninth estate. See ``questions.py``."""

from __future__ import annotations

SEED = 20310117

WORDING = {
    "timeout.production": "After how long does the {name} abandon its work in production?",
    "timeout.staging": "After how long does the {name} abandon its work in staging?",
    "retries": "How many times does the {name} send a call again when it has failed? Answer 0 if it never does.",
    "port": "On which socket does the {name} answer?",
    "replicas.production": "How many instances of the {name} run in production?",
    "memory_limit": "What is the memory ceiling of one instance of the {name}?",
    "payload_limit": "What is the largest message the {name} accepts?",
    "rate_limit": "How many requests per minute does the edge admit to the {name} for one key?",
    "version": "Which build of the {name} is current?",
    "endpoint.create": "Which method and path add a new item to the {name}?",
    "endpoint.read": "Which method and path read one item back from the {name}?",
    "endpoint.cancel": "Which method and path withdraw an item from the {name}?",
    "owner": "Which group are the stewards of the {name}?",
    "error_code": "Which code does the {name} write to the log when its cut-off has passed?",
    "config_key": "What is the name of the setting that holds the cut-off of the {name}?",
    "dependencies": "Which of our other programs does the {name} reach out to? Give the whole list and nothing more.",
    "forbidden_caller": "Which program is not allowed to call the {name}?",
    "logbook_retention": "For how long are lift logbooks kept?",
    "evacuation_start": "How long after a lift stops with people on it must an evacuation begin at the latest?",
    "wind_hold": "How long a calm is needed before a lift restarts after a wind stop?",
    "radio_reply": "Within what time must a radio call from a lift station be answered?",
}

TASKS = [
    ("add", "The app should show how long the queue is at each lift, counted from the turnstiles. What must change, and where? "
            "Name the programs involved, the method and path that return one gate scan, the socket of the gate program, "
            "and everything the visitor app service reaches out to today.",
     ["zeppelin", "munter"],
     ["munter.endpoint.read", "munter.port", "zeppelin.dependencies"]),
    ("add", "Hire customers would like to add hire equipment to a pass order. What must change, and where? Name the programs, "
            "the method and path that make a pass order, everything the pass office reaches out to today, the socket of the "
            "hire counter and the group that looks after it.",
     ["bachmann", "constrictor"],
     ["bachmann.endpoint.create", "bachmann.dependencies", "constrictor.port", "constrictor.owner"]),
    ("add", "The patrol want the snow guns near a closed run switched off automatically. What must change, and where? Name the "
            "programs, the method and path that start a gun run, the group that are stewards of that program, and whether "
            "anything is barred from calling it.",
     ["prusik", "klemheist"],
     ["prusik.endpoint.create", "prusik.owner", "prusik.forbidden_caller", "klemheist.port"]),
    ("add", "A new six-seat chairlift will be opened, with far more chairs to follow. What must change, and where? Name the "
            "program that tracks them, its group, its current build, its socket and the number of instances in production.",
     ["carrick"],
     ["carrick.owner", "carrick.version", "carrick.port", "carrick.replicas.production"]),
    ("add", "A pass that admits its holder after dark for night skiing is wanted. What must change, and where? Name the program "
            "at the turnstiles, its memory ceiling, the throttle at the edge, its cut-off in production and the setting for it.",
     ["munter", "bachmann"],
     ["munter.memory_limit", "munter.rate_limit", "munter.timeout.production", "munter.config_key"]),
    ("add", "Storm warnings should also go to the loudspeakers at the stations. What must change, and where? Name the program "
            "that sends messages, its group, its socket, the method and path for a new message, and which program is barred "
            "from calling it.",
     ["sheepshank"],
     ["sheepshank.owner", "sheepshank.port", "sheepshank.endpoint.create", "sheepshank.forbidden_caller"]),
    ("error", ("bowline", "timeout", {"lift": "L7", "elapsed": "3900ms"}),
     ["bowline"],
     ["bowline.timeout.production", "bowline.config_key", "bowline.retries"]),
    ("error", ("bachmann", "timeout", {"order": "po-44120", "elapsed": "49s"}),
     ["bachmann", "sheepshank"],
     ["bachmann.timeout.production", "bachmann.retries", "bachmann.owner"]),
    ("error", ("prusik", "timeout", {"gun": "G-214", "elapsed": "131s"}),
     ["prusik"],
     ["prusik.timeout.staging", "prusik.config_key", "prusik.owner"]),
    ("error", ("clovehitch", "timeout", {"night": "2027-01-04", "elapsed": "905s"}),
     ["clovehitch", "prusik", "klemheist"],
     ["clovehitch.timeout.production", "clovehitch.config_key", "clovehitch.dependencies"]),
    ("error", ("zeppelin", "timeout", {"page": "today", "elapsed": "44s"}),
     ["zeppelin"],
     ["zeppelin.timeout.production", "zeppelin.config_key", "zeppelin.retries"]),
    ("error", ("constrictor", "second", {"size": "27.5", "rental": "r-9081"}),
     ["constrictor"],
     ["constrictor.endpoint.read", "constrictor.port", "constrictor.owner"]),
]
ERROR_ENVIRONMENT = {"prusik": "staging"}
ERROR_ASK = {
    "bowline": "the cut-off that applies, the name of its setting, and how often a failed call is sent again",
    "bachmann": "the cut-off that applies, how often a failed call is sent again, and the group to call",
    "prusik": "the cut-off that applies, the name of its setting, and the group to call",
    "clovehitch": "the cut-off that applies, the name of its setting, and every program it reaches out to",
    "zeppelin": "the cut-off that applies, the name of its setting, and how often a failed call is sent again",
    "constrictor": "the method and path with which the rental can be looked up, the socket it is served on, and the group to call",
}
