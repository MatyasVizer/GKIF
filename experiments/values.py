"""Reading and comparing the kinds of value that the fact ledger contains.

Used by the labeller and the scorer. It knows the estate's own vocabulary (service names, team
names) and is written for this experiment only. It deliberately shares no code with ``kblayer``:
if both used one extractor, a mistake in it would hide itself.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from types import ModuleType

from experiments import estate_data
from experiments.estate_data import SERVICES, TEAMS

WORDS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
         "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30}
NUMBER = r"(?<![\w.,\-])(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?|" + "|".join(WORDS) + r")"
# Between a number and its unit. A number written as a word needs a space or hyphen: "ones" is not "one s".
GAP = r"(?:(?<=\d)[\s\-]?|(?<=[a-zA-Z])[\s\-])"

DURATION_UNITS = {
    1: ("ms", "msec", "msecs", "millis", "millisecond", "milliseconds"),
    1000: ("s", "sec", "secs", "second", "seconds"),
    60_000: ("m", "min", "mins", "minute", "minutes"),
    3_600_000: ("h", "hr", "hrs", "hour", "hours"),
    86_400_000: ("d", "day", "days"),
    604_800_000: ("week", "weeks"),
}
# The estate only uses binary sizes, so "512 MB", "512M" and "512 MiB" are read as the same size.
SIZE_UNITS = {
    1: ("b", "byte", "bytes"), 1024: ("k", "ki", "kb", "kib"), 1024**2: ("m", "mi", "mb", "mib", "megabytes"),
    1024**3: ("g", "gi", "gb", "gib", "gigabytes"),
}


def _unit_table(units: dict[int, tuple[str, ...]]) -> tuple[dict[str, int], str]:
    table = {name: factor for factor, names in units.items() for name in names}
    return table, "|".join(sorted(table, key=len, reverse=True))


DURATION_TABLE, DURATION_NAMES = _unit_table(DURATION_UNITS)
SIZE_TABLE, SIZE_NAMES = _unit_table(SIZE_UNITS)
DURATION = re.compile(NUMBER + GAP + rf"({DURATION_NAMES})\b", re.I)
SIZE = re.compile(NUMBER + GAP + rf"({SIZE_NAMES})\b", re.I)
PLAIN_NUMBER = re.compile(NUMBER + r"(?![\w\-]|\.\d)", re.I)
RATE = re.compile(NUMBER + r"\s*(?:(?:requests?|reqs?|calls?)\s*)?(?:per|a|an|each|every|/)\s*(second|sec|s|minute|min|m|hour|h)\b"
                  r"|" + NUMBER + r"\s*(rpm|rps)\b", re.I)
NO_REPEAT = re.compile(r"\b(?:does not|doesn't|do not|don't|never|will not|won't|must not) (?:automatically )?(?:retry|retries|repeat)\b"
                       r"|\b(?:does not|doesn't|do not|never|will not|won't) (?:try|tries) again\b"
                       r"|\bnever retries\b|\b(?:no|zero|without(?: any)?) (?:automatic )?(?:retries|retry|repeats)\b"
                       r"|\bnot (?:retried|repeated)\b|\bretr(?:y|ies)(?: count)?:? (?:none|off|disabled)\b", re.I)
PORT = re.compile(r"(?<![-\w.,])(?!(?:19|20)\d\d\b)(\d{4,5})(?![-\w]|[.,]\d)")
VERSION = re.compile(r"(?<![\w.])v?(\d+\.\d+(?:\.\d+)?)(?![\w]|\.\d)", re.I)
ENDPOINT = re.compile(r"(?:\b(GET|POST|PUT|PATCH|DELETE)\b[\s`*]*)?(?<![\w.:/])(/(?:api/)?v\d+/[\w\-/{}:]*[\w}])")
IDENTIFIER = re.compile(r"\b([A-Z]{3}-\d{4}|[A-Z]{3}-E\d{2}|[A-Z]{2,}(?:_[A-Z]+)+)\b", re.I)


@dataclass(frozen=True)
class Found:
    """A value read from text, in comparable form, with its position."""

    value: object
    start: int
    end: int


def _number(text: str) -> float:
    return float(WORDS[text.lower()]) if text.lower() in WORDS else float(text.replace(",", ""))


def service_pattern(service: str) -> re.Pattern[str]:
    """Matches a service by full name, first name or the name used in conversation."""
    if "aliases" in SERVICES[service]:
        spoken = "|".join([re.escape(service), *SERVICES[service]["aliases"]])
        return re.compile(rf"(?<!\w)(?:{spoken})(?!\w)", re.I)
    first = service.split("-")[0]
    nickname = SERVICES[service]["nickname"]
    names = [re.escape(service), rf"{first}(?:[ \-]{service.split('-')[1]})?" if "-" in service else first,
             re.escape(nickname)]
    if nickname == "catalogue service":
        names.append("catalog service")
    if nickname == "edge gateway":
        names.append("gateway")
    return re.compile(r"(?<![\w])(?:" + "|".join(names) + r")(?!\w)", re.I)


SERVICE_PATTERNS = {service: service_pattern(service) for service in SERVICES}


def owner_pattern(team: str, data: ModuleType = estate_data) -> re.Pattern[str]:
    """Matches a team by the second word of its name, or by its whole name and its ``TEAM_ALIASES`` if it has any."""
    aliases = getattr(data, "TEAM_ALIASES", {}).get(team)
    words = "|".join(map(re.escape, [team, *aliases])) if aliases else team.split("-")[1]
    return re.compile(rf"(?<!\w)(?:{words})(?!\w)", re.I)


FIRST_IDENTIFIER = IDENTIFIER
OWNER_PATTERNS = {team: owner_pattern(team) for team in TEAMS}
DATA: ModuleType = estate_data


def use(data: ModuleType) -> None:
    """Read texts with the service and team names of another estate from now on.

    An estate whose codes and settings look different gives their form in ``IDENTIFIER_SHAPE``.
    """
    global DATA, SERVICES, TEAMS, SERVICE_PATTERNS, OWNER_PATTERNS, IDENTIFIER
    IDENTIFIER = re.compile(data.IDENTIFIER_SHAPE) if hasattr(data, "IDENTIFIER_SHAPE") else FIRST_IDENTIFIER
    DATA, SERVICES, TEAMS = data, data.SERVICES, data.TEAMS
    SERVICE_PATTERNS = {service: service_pattern(service) for service in SERVICES}
    OWNER_PATTERNS = {team: owner_pattern(team, data) for team in TEAMS}


def services_in(text: str) -> list[Found]:
    """Services named in the text, in order. Addresses such as ``CASSELYN_REFUNDS_URL`` do not count."""
    found = [Found(service, hit.start(), hit.end())
             for service, pattern in SERVICE_PATTERNS.items() for hit in pattern.finditer(text)]
    return sorted(found, key=lambda item: item.start)


def endpoint_value(method: str | None, path: str) -> tuple[str | None, str]:
    path = re.sub(r"\{[^}]*\}|:\w+", "{}", path).rstrip("/").lower()
    return (method.upper() if method else None, path)


def extract(kind: str, text: str) -> list[Found]:
    """Every value of the given ledger type that the text states with its own unit or shape."""
    if kind == "duration":
        found = [Found(_number(h[1]) * DURATION_TABLE[h[2].lower()], h.start(), h.end()) for h in DURATION.finditer(text)]
        found += [Found(30_000.0, h.start(), h.end()) for h in re.finditer(r"\bhalf a minute\b", text, re.I)]
        return sorted(found, key=lambda item: item.start)
    if kind == "size":
        return [Found(_number(h[1]) * SIZE_TABLE[h[2].lower()], h.start(), h.end()) for h in SIZE.finditer(text)]
    if kind == "rate":
        found = []
        for hit in RATE.finditer(text):
            unit = (hit[2] or hit[4]).lower()
            factor = 60 if unit in ("second", "sec", "s", "rps") else 1 / 60 if unit in ("hour", "h") else 1
            found.append(Found(_number(hit[1] or hit[3]) * factor, hit.start(), hit.end()))
        return found
    if kind == "count":
        return _counts(text)
    if kind == "port":
        return [Found(int(h[1]), h.start(), h.end()) for h in PORT.finditer(text)]
    if kind == "version":
        return [Found(h[1], h.start(), h.end()) for h in VERSION.finditer(text)]
    if kind == "endpoint":
        return [Found(endpoint_value(h[1], h[2]), h.start(), h.end()) for h in ENDPOINT.finditer(text)]
    if kind == "identifier":
        return [Found(h[1].upper(), h.start(), h.end()) for h in IDENTIFIER.finditer(text)]
    if kind == "owner":
        return [Found(team, h.start(), h.end()) for team, p in OWNER_PATTERNS.items() for h in p.finditer(text)]
    if kind in ("service", "service_list"):
        return services_in(text)
    raise ValueError(f"unknown type {kind}")


def _counts(text: str) -> list[Found]:
    """Whole numbers that carry no unit of time or size, plus "does not retry" as zero."""
    taken = [(f.start, f.end) for kind in ("duration", "size", "rate", "version") for f in extract(kind, text)]
    zero = [Found(0.0, h.start(), h.end()) for h in NO_REPEAT.finditer(text)]
    taken += [(f.start, f.end) for f in zero]
    twice = [Found({"once": 1.0, "twice": 2.0}[h[0].lower()], h.start(), h.end())
             for h in re.finditer(r"\b(?:once|twice)\b", text, re.I)]
    plain = [Found(_number(h[1]), h.start(), h.end()) for h in PLAIN_NUMBER.finditer(text)
             if not any(start <= h.start() < end for start, end in taken)]
    return sorted(zero + twice + plain, key=lambda item: item.start)


def bare_number(text: str) -> float | None:
    """The number, if the text is nothing but a number."""
    hit = re.fullmatch(r"[\s`*~]*" + NUMBER + r"[\s`*.]*", text, re.I)
    return _number(hit[1]) if hit else None


def with_unit(kind: str, number: float, unit: str) -> float | None:
    """A bare number read in a given unit ("s", "MiB", "requests per minute")."""
    table = {"duration": DURATION_TABLE, "size": SIZE_TABLE}.get(kind)
    if kind == "rate":
        return number
    return number * table[unit.lower()] if table and unit and unit.lower() in table else None


def ledger_value(kind: str, value: object, unit: str | None) -> object:
    """A ledger value in the same comparable form that ``extract`` produces."""
    if kind == "duration":
        return float(value) * DURATION_TABLE[unit]
    if kind == "size":
        return float(value) * SIZE_TABLE[unit.lower()]
    if kind in ("rate", "count"):
        return float(value)
    if kind == "endpoint":
        return endpoint_value(*str(value).split(" ", 1))
    if kind == "service_list":
        return frozenset(value)
    if kind == "identifier":
        return str(value).upper()      # as extract() does, so codes in small letters compare too
    return value


def same(kind: str, a: object, b: object) -> bool:
    """Whether two comparable values state the same thing. A missing HTTP method is not a difference."""
    if kind == "endpoint":
        return a[1] == b[1] and (a[0] is None or b[0] is None or a[0] == b[0])
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) < 1e-6 * max(1.0, abs(a))
    return a == b


def show(value: object, unit: str | None = None) -> str:
    """A ledger value as a person would write it."""
    text = ", ".join(value) if isinstance(value, (list, tuple, frozenset)) else str(value)
    return f"{text} {unit}" if unit else text
