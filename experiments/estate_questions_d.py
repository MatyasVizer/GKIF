"""Wording of the questions and task items for the fourth estate. See ``questions.py``."""

from __future__ import annotations

SEED = 20270219

WORDING = {
    "timeout.production": "What time limit applies in production to a single piece of work of the {name}?",
    "timeout.staging": "What time limit applies in staging to a single piece of work of the {name}?",
    "retries": "If an outgoing call fails, how many more times does the {name} send it? Answer 0 if it does not send it again.",
    "port": "Which port number belongs to the {name}?",
    "replicas.production": "How many replicas or instances of the {name} are there in production?",
    "memory_limit": "How much memory is one replica or instance of the {name} limited to?",
    "payload_limit": "What is the largest body a client may send to the {name}?",
    "rate_limit": "What number of requests per minute is a client of the {name} allowed?",
    "version": "Which version of the {name} is in use at present?",
    "endpoint.create": "Which request (method and path) adds a new item to the {name}?",
    "endpoint.read": "Which request (method and path) looks up one item in the {name}?",
    "endpoint.cancel": "Which request (method and path) cancels or removes an item in the {name}?",
    "owner": "Which squad looks after the {name}?",
    "error_code": "Which error code shows that the {name} has run over its time limit?",
    "config_key": "Under what name is the time limit of the {name} configured?",
    "dependencies": "Which other services of ours does the {name} need while it works? Give all of them and no others.",
    "forbidden_caller": "Which of our services may not call the {name}?",
    "status_update": "How often is the status page updated during an outage?",
    "access_grant": "After what time does a grant of access to production lapse?",
    "position_retention": "How long are the positions of the ships kept?",
    "canary_period": "How long does the canary period of a release last?",
}

TASKS = [
    ("add", "Drivers want to see on the website which lane they have been given. What must change, and where? Say which service "
            "knows the lane, whether the website may call it, the call that returns a lane assignment and its port, and which "
            "squad has to agree.",
     ["booking-site", "lane-allocator"],
     ["lane-allocator.forbidden_caller", "lane-allocator.endpoint.read", "lane-allocator.port", "lane-allocator.owner"]),
    ("add", "Passengers should get a text message when their ship moors somewhere else than planned. What must change, and where? "
            "Name the services, the call that sends a message and its port, the rate limit this traffic counts against, and the "
            "squad that looks after the service which decides on the mooring.",
     ["berth-planner", "notice-sender"],
     ["notice-sender.endpoint.create", "notice-sender.port", "notice-sender.rate_limit", "berth-planner.owner"]),
    ("add", "A sailing without enough crew should be taken out of the timetable automatically. What must change, and where? Name "
            "the services, the existing call that removes a sailing and its port, which services the crew planning needs today, "
            "and what it does when a call fails.",
     ["crew-roster", "timetable-api"],
     ["timetable-api.endpoint.cancel", "timetable-api.port", "crew-roster.dependencies", "crew-roster.retries"]),
    ("add", "The website should show the price of a crossing next to each departure, before anything is put in the basket. What "
            "must change, and where? Name the services, the call that works out a price and its port, how long that service may "
            "take in production, and which services the website needs today.",
     ["booking-site", "fare-api"],
     ["fare-api.endpoint.create", "fare-api.port", "fare-api.timeout.production", "booking-site.dependencies"]),
    ("add", "The measured weight of a lorry should end up in its reservation. What must change, and where? Say which service "
            "measures, whether it may write to the reservation itself, the port of the service it passes the weight to today, "
            "and how long one measurement may take in production.",
     ["weighbridge-reader", "lane-allocator", "reservation-api"],
     ["reservation-api.forbidden_caller", "lane-allocator.port", "weighbridge-reader.timeout.production"]),
    ("add", "Passengers with a dog should be able to upload its papers, about 4 MiB, while they book on the website. What must "
            "change, and where? Name the services involved, the body limit of each of them, and the existing call that makes a "
            "reservation with the port it is served on.",
     ["booking-site", "reservation-api"],
     ["booking-site.payload_limit", "reservation-api.payload_limit", "reservation-api.endpoint.create", "reservation-api.port"]),
    ("error", ("lane-allocator", "timeout", {"vehicle": "v-20418", "elapsed": "71s"}),
     ["lane-allocator", "timetable-api"],
     ["lane-allocator.timeout.production", "lane-allocator.config_key", "timetable-api.port"]),
    ("error", ("reservation-api", "timeout", {"hold": "h-77310", "sailing": "NK-0745", "elapsed": "19s"}),
     ["reservation-api", "fare-api"],
     ["reservation-api.timeout.production", "reservation-api.config_key", "fare-api.port"]),
    ("error", ("checkin-api", "timeout", {"gate": "west-2", "ticket": "t-901166", "elapsed": "23s"}),
     ["checkin-api", "reservation-api"],
     ["checkin-api.timeout.staging", "checkin-api.retries", "reservation-api.port"]),
    ("error", ("position-listener", "timeout", {"ship": "Astrid", "elapsed": "214s", "place": "Kvitskjer"}),
     ["position-listener"],
     ["position-listener.timeout.production", "position-listener.retries", "position-listener.owner"]),
    ("error", ("fare-api", "timeout", {"crossing": "north-3", "elapsed": "3100ms"}),
     ["fare-api"],
     ["fare-api.timeout.production", "fare-api.config_key", "fare-api.owner"]),
    ("error", ("notice-sender", "second", {"booking": "bk-55027"}),
     ["notice-sender", "reservation-api"],
     ["notice-sender.owner", "reservation-api.endpoint.read", "reservation-api.port"]),
]
ERROR_ENVIRONMENT = {"checkin-api": "staging"}
ERROR_ASK = {
    "lane-allocator": "the time limit in force and the setting that holds it, and the port of the service it asks about departures",
    "reservation-api": "the time limit in force and the setting that holds it, and the port of the service that supplies the price",
    "checkin-api": "the time limit in force, how many more times a failed call is sent, and the port of the service that knows the reservation",
    "position-listener": "the time limit in force, how many more times a failed call is sent, and the squad to involve",
    "fare-api": "the time limit in force and the setting that holds it, and the squad to involve",
    "notice-sender": "the call and the port with which the booking can be looked up, and the squad to involve",
}
