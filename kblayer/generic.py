"""The generic reader: facts from structured files whose purpose is not known.

The readers in ``sysmap.py`` know particular files (Kubernetes objects, Compose, charts). This
one knows none. It takes the trees of ``records.py`` and asks of every value the same three
questions, all answered from structure and vocabulary, never from a name in the code.

1. Which service is it about?
    record      a mapping whose naming key (``name``, ``service``, ``id``) holds a service known
                from anywhere else: a folder, a manifest, a catalogue, another record. The name
                may carry words for its purpose: ``payroll-rate``, ``payroll-settings``.
    key         a mapping keyed by services: ``payroll: {port: 8080}``, ``ports: {payroll: 8080}``.
    target      a block that sends requests to one service only, and names no other.
    reference   a record with a name of its own to which the records of one service only refer.
    file        a file, or a folder around it, that carries the service's name.
    The nearest one counts. A record about another service inside a file of one service says how
    that service deals with the other, so its values belong to neither.
2. What kind of fact is it?
    The words of its key (``VOCABULARY``), with the key above it when the key alone says little
    (``replicas: {count: 3}``), and a value of the right shape. Units come from the value, the
    key (``_ms``, ``PerMinute``) or a neighbouring key (``average`` beside ``period``).
3. Where does it apply?
    The environment named by a key above it, a key beside it, the file or a folder.

What stays doubtful is recorded with the reason (``Fact.doubt``) and never shown as a finding:
a key below a heading with an unknown word, a word for a group of people whose values do not
recur, a count that may include the first attempt. Whether several facts agree is decided where
they are used (``conformance.py``).

A small file can state where a kind of fact lives; see ``declared.py``.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field, replace
from fractions import Fraction

from kblayer import appformats, records, redact, sysmap, yamlite
from kblayer.yamlite import Node

DETECTOR = "generic"
#: The same for facts whose place an organisation has declared.
DECLARED = "declared"
#: The same for facts that an assisted reader proposed and whose text was found (``readings.py``).
PROPOSED = "proposed"
NodeKey = tuple[str, str]
NOWHERE: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Fact:
    """Something a file says about one service."""

    service: NodeKey
    kind: str                   # a key of VOCABULARY, or "owner", "dependency", "forbidden"
    text: str                   # as shown; for a dependency the other service's canonical name
    norm: str
    root_id: int
    path: str
    line: int
    key: str                    # as written in the file
    environment: frozenset[str] = NOWHERE
    doubt: str = ""             # why it is no ground for a finding
    witness: str = ""           # dependency: "list" (someone lists all calls) or "address" (single ones)
    origin: str = DETECTOR
    reading: str = ""           # origin "proposed": the reading it comes from (``readings.Reading.ident``)


# --------------------------------------------------------------------------- vocabulary

_TIME = r"(?:_(?:MS|MSEC|MILLIS|MILLISECONDS|S|SEC|SECS|SECONDS|MIN|MINS|MINUTES))?"
_BYTES = r"(?:_(?:BYTES|KB|KIB|MB|MIB|GB|GIB|MEGABYTES))?"
_ANY = r"(?:[A-Z0-9]+_)*"

#: Kind -> the keys that name it, in the form of ``sysmap.key_words``. The whole key must match.
VOCABULARY: dict[str, re.Pattern[str]] = {kind: re.compile(pattern) for kind, pattern in {
    "timeout": rf"{_ANY}(?:TIME_?OUTS?|DEADLINE|TIME_LIMITS?)"
               rf"(?:_(?:REQUEST|RESPONSE|OVERALL|TOTAL|DEFAULT|HTTP|SERVER|VALUE|MAX|LIMIT))?{_TIME}",
    "retries": rf"{_ANY}(?:MAX_)?RETR(?:Y|IES)(?:_(?:COUNT|LIMIT|MAX|MAXIMUM|NUMBER|VALUE|ATTEMPTS))?"
               r"|(?:MAX_)?ATTEMPTS",
    "replicas": r"(?:NUM_|NUMBER_OF_|DESIRED_)?(?:REPLICAS?|INSTANCES?|COPIES|TASKS?)"
                r"(?:_(?:COUNT|DESIRED|NUMBER|VALUE|TOTAL|DEFAULT))|(?:NUM_|NUMBER_OF_|DESIRED_)?"
                r"(?:REPLICAS|INSTANCES|COPIES)|DESIRED_COUNT|(?:GROUP|SCALE|SCALING)_COUNT",
    "memory_limit": rf"(?:MAX_|CONTAINER_|LIMITS?_)?(?:MEMORY|MEM|RAM)(?:_(?:LIMIT|MAX|MAXIMUM|SIZE))?{_BYTES}",
    "rate": r"(?:REQUEST_|CLIENT_|API_|MAX_)*(?:RATE_?LIMITS?|THROTTLE|THROTTLING|REQUESTS|REQS|CALLS|"
            r"(?:LIMIT_)?RP[SMH]|LIMIT_REQ(?:_ZONE)?|QUOTA)(?:_(?:RATE|REQUESTS|AVERAGE|LIMIT|MAX|VALUE|COUNT|RP[SMH]))?"
            r"(?:_PER_(?:UNIT|S|SEC|SECOND|M|MIN|MINUTE|H|HOUR))?(?:_LIMIT)?",
    "max_body": rf"(?:CLIENT_|PROXY_|HTTP_|SERVER_)*(?:MAX_(?:HTTP_)?(?:REQUEST_|CLIENT_)?(?:BODY|PAYLOAD|REQUEST|CONTENT)"
                rf"(?:_(?:SIZE|LENGTH))?(?:_LIMIT)?|(?:REQUEST_)?(?:BODY|PAYLOAD)(?:_SIZE|_LIMIT|_MAX)+"
                rf"|MAX_BODY_SIZE|REQUEST_SIZE_LIMIT|LIMIT_REQUEST_BODY){_BYTES}",
    "version": r"(?:APP_|IMAGE_|SERVICE_|PACKAGE_|DEPLOYED_|CURRENT_|SOFTWARE_|PROJECT_|NEW_)?(?:VERSION|TAG)|RELEASE",
    "port": r"(?:(?:CONTAINER|SERVER|HTTP|APP|APPLICATION|LISTEN|LISTENING|SERVICE|TARGET|BIND|INTERNAL|MAIN)_)*"
            r"PORTS?(?:_NUMBER)?|LISTEN(?:_ADDR(?:ESS)?)?|BIND(?:_ADDR(?:ESS)?)?|HTTP_ADDR",
}.items()}
#: Keys that say little alone; they are read together with the key above them.
_BARE = re.compile(
    r"VALUE|COUNT|MAX|MAXIMUM|LIMIT|AMOUNT|TOTAL|SIZE|DEFAULT|NUMBER|DESIRED|AVERAGE|REQUESTS?|RESPONSE|RATE"
    r"|ATTEMPTS|TAG|SECONDS|MS|MILLISECONDS|MINUTES|PER_(?:SECOND|MINUTE|HOUR|UNIT)|OVERALL|HTTP|SERVER"
    r"|CONTAINER|APP|MAIN|SERVICE|BYTES|MB|MAX_(?:SIZE|BYTES)|REQUESTS_PER_(?:UNIT|SECOND|MINUTE|HOUR)|RP[SMH]")
#: Words that make a value about something else than the service's own operation.
_ELSEWHERE = frozenset(
    "db database sql postgres mysql mongo pool connect connection idle cache redis session lock shutdown drain "
    "probe probes liveness readiness startup livenessprobe readinessprobe startupprobe health healthcheck healthchecks check checks keepalive "
    "keep smtp kafka queue tls ssl dns metrics admin debug management sidecar init heap jvm schema chart "
    "requires require requirements uses needs egress outbound remote client clients upstream upstreams downstream downstreams dependency dependencies burst min minimum test tests "
    "cpu reservation reservations stop start grace interval backoff delay log logs node progress termination rollout".split())
#: Words of headings that only group settings.
_GROUPING = frozenset(
    "spec config configs configuration setting settings option options param params parameter parameters properties "
    "values value default defaults limit limits resource resources deploy deployment deployments service services "
    "server servers app apps application applications component components http https web container containers image images "
    "package packages project projects program programs process runtime environment environments env variable "
    "variables vars literals data template templates metadata label labels annotation annotations task tasks job jobs group groups "
    "operation operations ops ownership owner owners network networking edge gateway proxy ingress traffic policy "
    "policies rate timeouts timeout retries retry scaling scale replicas memory version versions release releases port ports main "
    "info detail details meta general common module modules resource local locals unit install buffering body request "
    "requests max size throttling quota workload workloads system systems this x self definition definitions location "
    "middleware middlewares plugin plugins route routes catalog catalogue registry inventory items list all stack middlewares ansible build "
    "container_definitions microservice microservices entry entries record records children base overlay".split())
#: Words that a name may carry besides the service: "payroll-rate-limit", "payroll-settings".
_PURPOSE = frozenset(
    "rate limit limits ratelimit body size timeout timeouts retry retries setting settings config configs conf cfg env vars "
    "variables values middleware middlewares route router routes service svc deployment deploy app application "
    "http https server backend upstream pool cluster zone policy unit container task job main internal external "
    "public edge ingress hpa autoscaler buffering proxy group target limiter throttle quota requests req configmap cm file files data".split())

_OWNER_WORD = (r"OWNERS?|OWNED_BY|OWNERSHIP|TEAMS?|SQUADS?|CREWS?|TRIBES?|GUILDS?|CHAPTERS?|MAINTAINERS?|MAINTAINED_BY"
               r"|STEWARDS?|CUSTODIANS?|GROUPS?|DEPARTMENTS?|DEPT|UNITS?|RESPONSIBLE(?:_TEAM)?|ACCOUNTABLE")
_OWNER_KEY = re.compile(
    rf"(?:(?:SERVICE|CODE|OWNING|OWNER|OWNED_BY|OWNERSHIP|RESPONSIBLE|PRODUCT|TECH|DEV|ENGINEERING|PRIMARY)_)*"
    rf"(?P<word>{_OWNER_WORD})(?:_(?:NAME|ID|SLUG|HANDLE))?")
#: These say by themselves who owns; other words must have values that recur.
_PLAIN_OWNER = re.compile(r"OWNERS?|OWNED_BY|TEAMS?|SQUADS?")
_OWNER_PART = re.compile(r"NAME|ID|SLUG|HANDLE|TEAM|VALUE")
_NO_OWNER = frozenset("root nobody www-data nginx postgres mysql admin administrator none tbd todo unknown n/a true false".split())
_OWNER_NAME = re.compile(r"@?[A-Za-z][\w.&' /-]{1,60}")
#: Words of a contact that is a desk for questions and not a team that owns.
_NOT_A_TEAM = re.compile(r"\b(?:api|support|help|helpdesk|developers?|docs?|documentation|contact|sales)\b", re.IGNORECASE)
_OWNS = re.compile(r"(?:SERVICES?|OWNS|OWNED|COMPONENTS|SYSTEMS|APPLICATIONS|APPS|MODULES|PROGRAMS|WORKLOADS"
                   r"|RESPONSIBLE_FOR|MAINTAINS|OWNED_SERVICES|LOOKS_AFTER)")

_CALLS = re.compile(
    r"(?:SERVICE_|RUNTIME_|HARD_|SOFT_|DIRECT_|INTERNAL_)*(?:CALLS(?:_TO|_SERVICES)?|DEPENDS_ON|DEPENDS|DEPENDENCIES"
    r"|DEPENDENCY|UPSTREAMS?(?:_SERVICES)?|USES|CONSUMES|NEEDS|REQUIRES|TALKS_TO|INVOKES|RELIES_ON|REQUIRED_SERVICES)")
_FORBIDDEN = re.compile(r"(?:^|_)(?:NOT|NEVER|FORBIDDEN|DENIED|DENY|DISALLOWED|PROHIBITED|BLOCKED)(?:_|$)")
_CALLER_KEYS = ("CALLER", "FROM", "CONSUMER", "SOURCE", "CLIENT")
_CALLEE_KEYS = ("CALLEE", "CALLS", "TO", "PROVIDER", "TARGET", "CALLED")

#: Keys that name the thing a record is about, the plainest first.
_SERVICE_KEYS = ("SERVICE", "COMPONENT", "APPLICATION", "APP", "WORKLOAD", "MICROSERVICE", "PROGRAM",
                 "SERVICE_NAME", "APP_NAME", "COMPONENT_NAME", "APPLICATION_NAME", "SERVICE_ID")
_NAME_KEYS = ("NAME", "ID", "SLUG", "ZONE", "SERVER_NAME", "CONTAINER_NAME", "SYSTEM", "MODULE", "JOB", "KEY")
#: Keys whose value says where a block sends requests.
_TARGET_KEYS = re.compile(r"PROXY_PASS|REVERSE_PROXY|BACKEND|UPSTREAM|FORWARD_TO|TARGET|DESTINATION|SERVICE|URL|URI|SERVER"
                          r"|HOST|ADDRESS|DEFAULT_BACKEND|USE_BACKEND|SERVICE_URL|UPSTREAM_URL|BACKEND_URL")
#: A collection under one of these is a list of services.
_SERVICE_COLLECTION = re.compile(r"(?:MICRO)?SERVICES?|COMPONENTS?|APPLICATIONS?|APPS?|WORKLOADS?|PROGRAMS?|SYSTEMS?"
                                 r"|SERVICE_(?:CATALOG|CATALOGUE|REGISTRY|LIST|INVENTORY)|CATALOG|CATALOGUE|REGISTRY")
_IDENTIFIER = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:[-_ .][A-Za-z0-9]+){0,6}")
_ENV_NAME = re.compile(r"[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*")
_ENV_SECTION = re.compile(r"(?:EXTRA_|CONTAINER_|TASK_)?(?:ENV|ENVIRONMENT|ENV_?VARS|VARIABLES|ENVIRONMENT_VARIABLES|LITERALS|VARS)")
_COMMAND = re.compile(r"EXEC(?:_START|_CMD)?|EXECSTART|COMMAND|CMD|ARGS|ARGUMENTS|ENTRYPOINT|WEB|RUN|START_COMMAND")
_NO_CALL = re.compile(r"(?:^|_)(?:ORIGINS?|CORS|REDIRECT|CALLBACK|ALLOW(?:ED)?|PUBLIC|DOCS?|DOCUMENTATION|REFERER|HOMEPAGE|LINK"
                      r"|SERVER_NAME|IMAGE|REPOSITORY|REPO|ISSUES|DASHBOARD|WEBHOOK|MATCH|HOSTNAME|DENY|DENIED|FORBIDDEN|SCHEMA)(?:_|$)")
_PUBLIC_ENDING = re.compile(r"(?:com|net|org|io|dev|app|cloud|info|biz|eu|de|uk|us|co)$")
_ADDRESS = re.compile(
    r"(?P<scheme>[a-z][a-z0-9+.-]*://)?(?:[^/@\s]*@)?(?P<host>[A-Za-z][A-Za-z0-9_-]*)"
    r"(?P<domain>(?:\.[A-Za-z0-9_-]+)*)(?::(?P<port>\d{2,5}))?(?:/\S*)?")
_LOCAL = re.compile(r"(?:[a-z][a-z0-9+.-]*://)?(?:127\.0\.0\.1|localhost|0\.0\.0\.0|\[::1?\]|\*)?:(\d{2,5})/?")

_DURATION = re.compile(
    r"(\d+(?:\.\d+)?)\s*(ms|msec|millis|milliseconds?|s|secs?|seconds?|m|mins?|minutes?|h|hours?)(?![A-Za-z])", re.IGNORECASE)
_SIZE = re.compile(r"(\d+(?:\.\d+)?)\s*([kmgt])?(i)?(?:b|bytes?)?", re.IGNORECASE)
_RATE = re.compile(
    r"(\d+(?:[_,]\d{3})*)\s*(?:requests?|reqs?|calls?|r)?\s*(?:/|-|per\s+|an?\s+)\s*(s|sec|second|m|min|minute|h|hour)"
    r"|(\d+)\s*(rps|rpm|rph)", re.IGNORECASE)
_VERSION = re.compile(r"v?(\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.+-]+)?)")
_MILLISECONDS = {"ms": 1, "s": 1000, "m": 60_000, "h": 3_600_000}
_SECONDS = {"s": 1, "m": 60, "h": 3600}


#: Files that build a package and state its version.
_BUILD_FILE = re.compile(
    r"(?:^|/)(?:build\.gradle(?:\.kts)?|gradle\.properties|cargo\.toml|composer\.json|setup\.cfg)$")
#: Files and folders that set up tools, tests or examples. What they say is not about a service.
_TOOLING = re.compile(
    r"(?:^|/)(?:\.git(?:hub|lab)|ci|tests?|__tests__|testdata|fixtures|examples?|e2e|benchmarks?|wrapper"
    r"|dashboards?|node_modules|vendor)/|(?:^|[/._-])(?:wrapper|[a-z]*lint|tsconfig|prettier|jest|pytest|tox|sonar"
    r"|renovate|dependabot|webpack|babel|vite|cypress|playwright|checkstyle|mypy|mkdocs|codecov|alembic|logback"
    r"|log4j2?)(?:[._-][^/]*)?$", re.IGNORECASE)


def _is_tooling(path: str) -> bool:
    """Whether a file sets up a tool, a test or an example. An ownership file is none."""
    return _TOOLING.search(path) is not None


def words_of(key: str) -> str:
    """A key in comparable form. The domain before a slash is dropped: ``acme.io/squad``."""
    return sysmap.key_words(key.rsplit("/", 1)[-1])


def classify(leaf: str, parent: str = "") -> str:
    """The kind of fact that a key names, or ''. ``parent`` helps when the key says little."""
    options = [leaf, f"{parent}_{leaf}"] if parent and _BARE.fullmatch(leaf) else [leaf]
    for key in reversed(options):
        for kind, pattern in VOCABULARY.items():
            if pattern.fullmatch(key):
                return kind
    return ""


# --------------------------------------------------------------------------- values with units

def _unit_of(key: str) -> str:
    """The unit at the end of a key: "ms" for ``TIMEOUT_MS``."""
    last = key.rsplit("_", 1)[-1]
    for unit, names in {"ms": "MS MSEC MILLIS MILLISECONDS", "s": "S SEC SECS SECONDS", "m": "MIN MINS MINUTES",
                        "bytes": "BYTES", "k": "KB KIB", "M": "MB MIB MEGABYTES", "g": "GB GIB"}.items():
        if last in names.split():
            return unit
    return ""


def _milliseconds(text: str, unit: str = "") -> Fraction | None:
    """``1m30s``, ``1500 ms`` or a bare number in the given unit."""
    text = text.strip()
    if re.fullmatch(r"\d+(?:\.\d+)?", text):
        return Fraction(text) * _MILLISECONDS[unit] if unit in _MILLISECONDS else None
    if match := re.fullmatch(r"PT(?:(\d+)M)?(?:(\d+)S)?", text):
        return Fraction(int(match[1] or 0) * 60_000 + int(match[2] or 0) * 1000) or None
    parts = _DURATION.findall(text)
    if not parts or _DURATION.sub("", text).strip():
        return None
    return sum((Fraction(number) * _MILLISECONDS[_short(name)] for number, name in parts), Fraction(0))


def _short(unit: str) -> str:
    """``ms``, ``s``, ``m`` or ``h`` for any spelling of a unit of time."""
    unit = unit.lower()
    return "ms" if unit.startswith(("ms", "milli")) else unit[0]


def _bytes(text: str, unit: str = "") -> int | None:
    """A size in bytes; ``K``, ``M`` and ``G`` are binary, as programs and proxies count them."""
    match = _SIZE.fullmatch(text.strip())
    if match is None:
        return None
    letter = (match[2] or "").lower()
    if not letter and not re.search(r"b", text, re.IGNORECASE):
        if not unit:
            return None
        letter = "" if unit == "bytes" else unit.lower()
    size = Fraction(match[1]) * 1024 ** " kmgt".index(letter or " ")
    return int(size) if size.denominator == 1 else None


def _period_seconds(text: str, key: str) -> Fraction | None:
    """The length of ``period: 1m``, ``window_seconds: 60``, ``per: minute`` or ``unit: MINUTE``."""
    if match := re.fullmatch(r"(?:per[ _-]?)?(second|minute|hour|sec|min|s|m|h)s?", text.strip(), re.IGNORECASE):
        return Fraction(_SECONDS[match[1][0].lower()])
    found = _milliseconds(text, _unit_of(key))
    return found / 1000 if found else None


def _rate(text: str, key: str, beside: Fraction | None) -> tuple[str, str] | None:
    """(shown, setting) with a plain time unit, as ``sysmap.SETTINGS`` names them."""
    match = _RATE.fullmatch(text.strip())
    if match:
        number = Fraction(re.sub(r"[_,]", "", match[1] or match[3]))
        seconds = Fraction(_SECONDS[(match[2] or match[4][-1])[0].lower()])
    elif re.fullmatch(r"\d+(?:_\d{3})*", text.strip()):
        number = Fraction(text.strip().replace("_", ""))
        named = re.search(r"_PER_(S|M|H)(?!ONTH)[A-Z]*(?:_|$)|RP([SMH])(?:_|$)", "_" + key)
        seconds = Fraction(_SECONDS[(named[1] or named[2]).lower()]) if named else beside
    else:
        return None
    if not seconds:
        return None
    for name, length in (("second", 1), ("minute", 60), ("hour", 3600)):
        amount = number * length / seconds
        if amount.denominator == 1 and (seconds == length or name != "second"):
            return str(amount), f"requests_per_{name}"
    return None


def read_value(kind: str, leaf: str, text: str, parent: str = "", unit: str = "",
               period: Fraction | None = None, path: str = "") -> tuple[str, str, str] | None:
    """(shown, norm, doubt) for a value of the right shape. For a rate, norm is the setting.

    ``unit`` and ``period`` are what stands beside the value; the keys come first.
    """
    unit = _unit_of(leaf) or _unit_of(parent) or unit
    if kind == "timeout":
        length = _milliseconds(text, unit)
        if not length:
            return None
        shown = f"{length / 1000} s" if length % 1000 == 0 else f"{float(length):g} ms"
        return shown, str(length), ""
    if kind in ("memory_limit", "max_body"):
        size = _bytes(text, unit)
        if size is None and kind == "memory_limit" and re.fullmatch(r"\d{2,6}", text):
            return f"{text} MiB", str(int(text) * 1024**2), "the file gives no unit"
        return (text if not text.isdigit() else f"{size} bytes", str(size), "") if size else None
    if kind == "rate":
        found = _rate(text, f"{parent}_{leaf}", period)
        return (*found, "") if found else None
    if kind == "version":
        match = _VERSION.fullmatch(text)
        if match is None or text.upper().endswith("-SNAPSHOT"):
            return None
        is_first = match[1] in ("0.0.0", "0.0.1", "0.1.0", "1.0.0") and _BUILD_FILE.search(path.lower())
        return text, match[1], "build tools write this version and many services never change it" if is_first else ""
    if kind == "port":
        match = re.fullmatch(r"\d{2,5}", text) or _LOCAL.fullmatch(text)
        port = match[match.lastindex or 0] if match else ""
        doubt = "80 and 443 are usually the ports of a proxy" if port in ("80", "443") else ""
        return (port, port, doubt) if port and int(port) < 65536 else None
    if not re.fullmatch(r"\d{1,4}", text):
        return None
    return text, str(int(text)), "the number may count the first attempt" if "ATTEMPTS" in leaf else ""


# --------------------------------------------------------------------------- names

class Names:
    """Finds the service that a name in a file means."""

    def __init__(self, services: Iterable[str]) -> None:
        self.known = {name for name in services if name}

    def exact(self, text: str) -> str:
        """The service with exactly this name, or ''."""
        name = sysmap.canonical(text)
        return name if name in self.known else ""

    def resolve(self, text: str) -> str:
        """The service of a name that may carry a path, a port, a domain or words for its purpose."""
        text = text.strip().removesuffix(".service")
        text = re.sub(r"^[a-z][a-z0-9+.-]*://", "", text)
        for candidate in (text, re.split(r"[:@]", text.rsplit("/", 1)[-1])[0]):
            if self.exact(candidate):
                return self.exact(candidate)
        short = re.split(r"[:@]", text.rsplit("/", 1)[-1])[0]
        return self._without_purpose(short) or self.exact(short.split(".", 1)[0])

    def _without_purpose(self, text: str) -> str:
        words = [word for word in re.split(r"[-_. ]+", text.lower()) if word]
        if len(words) > 12:
            return ""
        found = set()
        for size in range(len(words) - 1, 0, -1):
            for start in range(len(words) - size + 1):
                name = "-".join(words[start:start + size])
                rest = words[:start] + words[start + size:]
                if name in self.known and name not in sysmap.GENERIC_NAMES and all(
                        word in _PURPOSE or word.isdigit() or sysmap.environment_word(word) for word in rest):
                    found.add(name)
            if found:
                break
        return found.pop() if len(found) == 1 else ""

    def prefix_of(self, key: str) -> tuple[str, str]:
        """(service, rest) of a key such as ``payroll_port``."""
        words = sysmap.key_words(key).split("_")
        for size in range(len(words) - 1, 0, -1):
            name = "-".join(words[:size]).lower()
            if name in self.known and name not in sysmap.GENERIC_NAMES:
                return name, "_".join(words[size:])
        return "", ""

    def is_other(self, text: str) -> bool:
        """Whether a name says that a record is about something else than the service around it."""
        words = [word for word in re.split(r"[-_. /:]+", text.lower()) if word]
        return not all(word in _PURPOSE or word in _GROUPING or word in sysmap.GENERIC_NAMES or word == "app"
                       or word.isdigit() or sysmap.environment_word(word) for word in words)


# --------------------------------------------------------------------------- reading

@dataclass(frozen=True)
class _Around:
    """What the structure above a value says."""

    subject: str = ""                   # the service it is about
    caller: str = ""                    # the service whose file this is: it holds the addresses
    path: tuple[str, ...] = ()          # keys since the subject was named, as ``words_of``
    above: str = ""                     # the key above the subject's record
    environment: frozenset[str] = NOWHERE

    @property
    def parent(self) -> str:
        return self.path[-1] if self.path else self.above

    def under(self, key: str) -> _Around:
        return replace(self, path=(*self.path, words_of(key)))


@dataclass
class _File:
    file: object                        # sysmap._File
    documents: list[Node]
    is_registry: bool = False


@dataclass
class _Owned:
    """Who a record names under a word for a group of people."""

    fact: Fact
    word: str


@dataclass
class Reader:
    """Reads every structured file of a scan. ``facts`` is the map that is being built."""

    facts: object                       # sysmap._Facts
    names: Names
    found: list[Fact] = field(default_factory=list)
    owned: list[_Owned] = field(default_factory=list)
    teams: set[str] = field(default_factory=set)            # names listed as teams
    scaled: set[str] = field(default_factory=set)           # services whose size is not fixed
    constants: bool = False                                 # the file is a settings module
    users: dict[tuple[int, str], set[str]] = field(default_factory=lambda: defaultdict(set))

    def read(self, files: list) -> list[Fact]:
        """All facts, those in doubt included."""
        readable = [entry for entry in map(self._load, files) if entry]
        #: Lines that a specific reader has read as a configuration key -> whose key it is.
        self.read_lines = {(root, path, line): holder[1] if holder[0] == "service" else ""
                           for _, holder, root, path, line in self.facts.values}
        self.spoken = self._spoken()
        for entry in readable:
            self.file = entry.file
            for document in entry.documents:
                self._collect_users(document, entry.file.root_id, "")
        for entry in readable:
            self.file = entry.file
            self.constants = appformats.is_constants(entry.file.path)
            around = self._around_file(entry)
            self.calls_are_listed = False
            self.silent: list[tuple[str, Node, str]] = []
            for document in entry.documents:
                self._value("", document, around, None)
            if self.calls_are_listed:
                for service, node, key in self.silent:
                    self._add(service, "dependency", "", "", node.line, key, _Around(), witness="list")
        # Application formats whose meaning is fixed (appformats.py).
        contacts: list[Fact] = []
        for file in files:
            self.file = file
            if not _is_tooling(file.path):
                appformats.direct(self, file)
                self._contact(file, contacts)
        self._decide_owners()
        self._decide_contacts(contacts)
        return self._finished()

    @staticmethod
    def nowhere() -> _Around:
        return _Around()

    # ---- the contact of an API description

    def _contact(self, file, contacts: list[Fact]) -> None:
        """``info.contact.name`` of an OpenAPI file: who is to be asked, not surely who owns."""
        if file.kind != "source" or not file.path.lower().endswith((".yaml", ".yml", ".json")) \
                or not _is_api_description(file.text):
            return
        try:
            documents = records.read(file.path, file.text.removeprefix("\ufeff"))
        except (ValueError, RecursionError):
            return                              # reported by the reader of API descriptions
        for document in documents:
            info = document.get("info") if document.kind == "map" else None
            contact = info.get("contact") if info is not None and info.kind == "map" else None
            given = contact.scalar("name") if contact is not None and contact.kind == "map" else None
            if given is None:
                continue
            service = sysmap._service_of_spec(document, file, self.facts)
            title = info.scalar("title")
            name = service[1] if service else self._exact(title.text) if title is not None else ""
            text = given.text.strip()
            team = re.fullmatch(r"(?:(?:the )?)([\w&' -]{2,40}?) (?:team|squad|crew|guild|tribe)", text, re.IGNORECASE)
            doubt = "" if team and not _NOT_A_TEAM.search(team[1]) else "a contact of an API need not be its owner"
            owner = team[1] if team and not doubt else text
            if ("service", name) in self.facts.names and _OWNER_NAME.fullmatch(owner) and owner.lower() not in _NO_OWNER:
                contacts.append(Fact(("service", name), "owner", owner, owner.lower(), file.root_id, file.path,
                                     given.line, "info.contact.name", NOWHERE, doubt))

    def _decide_contacts(self, contacts: list[Fact]) -> None:
        """A contact counts only when nothing else names an owner of the service."""
        stated = {edge.src for edge in self.facts.edges if edge.relation == "owned_by"}
        stated |= {fact.service for fact in self.found if fact.kind == "owner"}
        for fact in contacts:
            if fact.service in stated:
                fact = replace(fact, doubt=fact.doubt or "another source names an owner")
            self.found.append(fact)

    def _resolve(self, text: str) -> str:
        """The service that a name means; a manifest may have given it another name of its own."""
        alias = self.facts.aliases.get((self.file.root_id, sysmap.canonical(text)))
        return alias[1] if alias else self.names.resolve(text)

    def _exact(self, text: str) -> str:
        """The service with exactly this name, or the one that a manifest calls so."""
        alias = self.facts.aliases.get((self.file.root_id, sysmap.canonical(text)))
        return alias[1] if alias else self.names.exact(text)

    def _load(self, file) -> _File | None:
        self.file = file
        if (file.root_id, file.path) in self.facts.claimed:
            return None                 # read whole by ``infra``
        if file.name in sysmap.PACKAGE_FILES or _is_tooling(file.path):
            return None                 # what packages say about versions needs their reader
        try:
            documents = appformats.documents(self, file)       # application formats
            if documents is None:
                if not records.format_of(file.path) or _is_api_description(file.text):
                    return None
                if file.kind == "code" and not re.search(r"\.(?:tf|hcl|gradle|gradle\.kts)$", file.path.lower()):
                    return None
                documents = records.read(file.path, file.text)
        except (ValueError, RecursionError) as error:
            if file.kind == "source":
                self.facts.refuse(file, str(error) or "nested too deeply")
            return None
        entry = _File(file, documents)
        named: set[str] = set()
        for document in documents:
            self._services_in(document, named)
        entry.is_registry = len(named) >= max(3, len(self.names.known) // 2) and len(named) > 2
        return entry

    def _services_in(self, node: Node, named: set[str]) -> None:
        """Services that name records or keys of a file."""
        own = self._record_name(node)[0]
        if own:
            named.add(own)
        for key, value in node.entries:
            if value.kind != "scalar" and self._exact(key.text):
                named.add(self._exact(key.text))
            self._services_in(value, named)
        for item in node.items:
            self._services_in(item, named)

    def _spoken(self) -> set[tuple[str, str, int, str]]:
        """(service, kind, root, path) for which a specific reader has read the file already."""
        spoken = {(service[1], "rate" if name.startswith("requests_per_") else name, root, path)
                  for service, name, root, path, _ in self.facts.settings}
        kinds = {"owned_by": "owner", "listens_on": "port", "publishes_port": "port"}
        self.spoken_lines = {(root, path, line) for _, _, root, path, line in self.facts.settings}
        self.spoken_calls = {(edge.src[1], edge.root_id, edge.path, edge.line)
                             for edge in self.facts.edges if edge.relation == "depends_on"}
        return spoken | {(edge.src[1], kinds[edge.relation], edge.root_id, edge.path)
                         for edge in self.facts.edges if edge.relation in kinds}

    # ---- which service

    def _around_file(self, entry: _File) -> _Around:
        """What the path says about everything in a file."""
        file = entry.file
        environment = sysmap.path_environments(file.path)
        name = records.TEMPLATE_SUFFIX.sub("", file.path.rsplit("/", 1)[-1])
        stem = "-".join(name.split(".")[:-1]) if "." in name.strip(".") else name
        if file.name in sysmap.PACKAGE_FILES or words_of(stem) in ("PACKAGE", "CARGO", "COMPOSER"):
            stem = ""
        by_name = self.names.resolve(stem) if stem else ""
        by_folder = self._of_folder(file)
        if by_name and by_folder and by_name != by_folder:
            return _Around(caller=by_folder, environment=environment)
        found = by_name or by_folder
        if not found and not entry.is_registry:
            owner = self.facts.owning_service(file)
            found = owner[1] if owner else ""
        return _Around(subject=found, caller=found, environment=environment)

    def _of_folder(self, file) -> str:
        parts = file.path.split("/")[:-1]
        while parts:
            known = self.facts.service_folders.get((file.root_id, "/".join(parts)))
            if known is not None:
                return known[1]
            name = self._exact(parts[-1])
            if name and name not in sysmap.GENERIC_NAMES:
                return name
            parts.pop()
        return ""

    def _record_name(self, node: Node) -> tuple[str, str]:
        """(service, other name) of a mapping by its naming keys; '' for what it does not give."""
        if node.kind != "map":
            return "", ""
        given = {words_of(key.text): value for key, value in reversed(node.entries)
                 if value.kind == "scalar" and value.text and not records.is_filled_in(value.text)}
        metadata = node.get("metadata")
        if metadata is not None and metadata.scalar("name") is not None:
            given = {"NAME": metadata.scalar("name")}
        plain = {self._resolve(given[key].text) for key in _SERVICE_KEYS if key in given} - {""}
        named = {self._resolve(given[key].text) for key in _NAME_KEYS if key in given} - {""}
        found = plain | named
        if len(found) == 1:
            return found.pop(), ""
        if found:
            return "", "several services"
        for key in (*_SERVICE_KEYS, "NAME", "ID"):
            if key in given and self.names.is_other(given[key].text):
                return "", given[key].text
        return "", ""

    def _collect_users(self, node: Node, root_id: int, subject: str) -> None:
        """Which services' records mention a name: it may be the name of a record of its own."""
        subject = self._record_name(node)[0] or subject
        for key, value in node.entries:
            self._collect_users(value, root_id, self._exact(key.text) or subject)
        for item in node.items:
            self._collect_users(item, root_id, subject)
        if subject and node.kind == "scalar" and re.fullmatch(r"[A-Za-z]\w*(?:[-.]\w+)+", node.text):
            self.users[root_id, node.text].add(subject)

    def _enter(self, node: Node, around: _Around) -> _Around:
        """The surroundings of what a mapping holds, after its own name and environment."""
        service, other = self._record_name(node)
        if other and not service and _is_pair(node):
            other = ""
        if other and not service:
            users = self.users.get((self.file.root_id, other), set())
            service = next(iter(users)) if len(users) == 1 and not around.subject else ""
        if not service and not other and not around.subject and not around.caller:
            service = self._only_target(node)
        environment = around.environment
        for key, value in node.entries:
            if value.kind == "scalar" and words_of(key.text) in ("ENVIRONMENT", "ENV", "STAGE", "TIER"):
                word = sysmap.environment_word(value.text)
                environment = frozenset({word}) if word else environment
        around = replace(around, environment=environment)
        if service:
            return self._about(service, around)
        return replace(around, subject="") if other else around

    def _about(self, service: str, around: _Around) -> _Around:
        """Entering the record of a service."""
        if around.caller and service != around.caller:
            return replace(around, subject="", path=(), above=around.parent)
        if service == around.subject:
            return replace(around, path=(), above=around.parent) if not around.path else around
        return replace(around, subject=service, path=(), above=around.parent)

    def _only_target(self, node: Node) -> str:
        """The one service to which everything in a block is sent."""
        targets: set[str] = set()

        def visit(inner: Node) -> None:
            for key, value in inner.entries:
                if value.kind == "scalar" and _TARGET_KEYS.fullmatch(words_of(key.text)):
                    text = re.sub(r"^[a-z][a-z0-9+.-]*://", "", value.text)
                    name = self.names.resolve(text.split("/", 1)[0]) if text else ""
                    if name:
                        targets.add(name)
                elif value.kind == "map" and _TARGET_KEYS.fullmatch(words_of(key.text)):
                    targets.update({self._record_name(value)[0]} - {""})
                visit(value)
            for item in inner.items:
                visit(item)

        if any(value.kind == "scalar" for _, value in node.entries):
            visit(node)
        return next(iter(targets)) if len(targets) == 1 else ""

    # ---- walking

    def _value(self, key: str, node: Node, around: _Around, beside: Node | None) -> None:
        """One value below ``key``; ``around.path`` does not hold the key yet."""
        if node.kind == "map":
            self._map(node, self._enter(node, around.under(key) if key else around))
        elif node.kind == "seq":
            inner = around.under(key) if key else around
            if key:
                self._listing(key, node, around)
            if _COMMAND.fullmatch(words_of(key)) and all(item.kind == "scalar" for item in node.items):
                line = " ".join(item.text for item in node.items)
                self._words(key, records.scalar(line, node.line), around)
                return
            for item in node.items:
                if item.kind == "map":
                    self._map(item, self._enter(item, inner))
                elif item.kind == "seq":
                    self._value("", item, inner, None)
                else:
                    self._words(key, item, around)
        elif not node.is_null and redact.MARKER not in node.text:
            if node.style in ("literal", "folded") and "\n" in node.text.strip():
                self._embedded(key, node, around)
            elif not records.is_filled_in(node.text):
                self._words(key, node, around)
                self._attribute(key, node, around, beside)

    def _embedded(self, key: str, node: Node, around: _Around) -> None:
        """A whole file kept as the value of a key named after it, or a YAML patch."""
        name = key if records.format_of(key) else "x.yaml" if words_of(key) == "PATCH" else ""
        if not name or node.style != "literal":
            return
        try:
            documents = records.read(name, node.text)
        except (ValueError, RecursionError):
            return
        for document in documents:
            self._value("", records.shift(document, node.text_line - 1), around, None)

    def _map(self, node: Node, around: _Around) -> None:
        self._relation(node, around)
        pair = _is_pair(node)
        if pair:
            name, value = pair
            if value.kind == "scalar":
                self._scalar_entry(name.text, value, around, node)
            return
        if {"OP", "PATH", "VALUE"} <= {words_of(key.text) for key, _ in node.entries}:
            parts = [part for part in (node.scalar("path").text if node.scalar("path") else "").split("/") if part]
            if parts and node.get("value") is not None:
                for part in parts[:-1]:
                    around = around.under(part)
                self._value(parts[-1], node.get("value"), around, None)
            return
        words = {words_of(key.text) for key, _ in node.entries}
        if words & {"MIN_REPLICAS", "MAX_REPLICAS", "MIN_INSTANCES", "MAX_INSTANCES", "MIN_CAPACITY"}:
            self.scaled.add(around.subject or self._only_target(node))
        for key, value in node.entries:
            if re.fullmatch(r"AUTO_?SCAL(?:ING|ER)|HPA", words_of(key.text)) and not (
                    value.scalar("enabled") and value.scalar("enabled").text.lower() == "false"):
                self.scaled.add(around.subject)
        self._team(node, around)
        for key, value in node.entries:
            self._entry(key, value, node, around)

    def _entry(self, key: Node, value: Node, node: Node, around: _Around) -> None:
        name = key.text
        environment = sysmap.environment_word(name)
        if environment and (value.kind != "scalar" or around.path or around.above):
            inner = replace(around, environment=frozenset({environment}))
            if value.kind == "scalar":
                self._again(inner, value)
            else:
                self._value("", value, inner, None)
            return
        service = self._exact(name)
        if service and (service not in sysmap.GENERIC_NAMES or not _GROUPING & set(name.lower().split("_"))):
            if _CALLS.fullmatch(around.parent):
                return                          # read as a list of calls, see _listing
            inner = self._about(service, around)
            if value.kind == "scalar":
                self._again(inner, value)
            elif value.kind == "map":
                self._map(value, self._enter_known(value, inner))
            else:
                self._value(around.parent or "", value, replace(inner, path=()), None)
            return
        if value.kind == "map" and (around.subject or around.caller) and _CALLS.fullmatch(words_of(name)):
            self._listing(name, value, around)
        if not around.subject and not around.caller and value.kind == "scalar" and not _ENV_NAME.fullmatch(name):
            service, rest = self.names.prefix_of(name)
            if service:
                self._attribute(rest, value, _Around(subject=service, environment=around.environment), node, name)
                return
        self._scalar_entry(name, value, around, node)

    def _enter_known(self, node: Node, around: _Around) -> _Around:
        """Inside a mapping keyed by a service: its name is given, only the environment may follow."""
        entered = self._enter(node, around)
        return entered if entered.subject == around.subject else around

    def _again(self, around: _Around, value: Node) -> None:
        """``replicas: {production: 3}`` or ``ports: {payroll: 8080}``: the key above says what it is."""
        if around.path:
            leaf, rest = around.path[-1], replace(around, path=around.path[:-1])
        else:
            leaf, rest = around.above, replace(around, above="")
        if leaf and not value.is_null and redact.MARKER not in value.text and not records.is_filled_in(value.text):
            self._attribute(leaf, value, rest, None)

    def _scalar_entry(self, name: str, value: Node, around: _Around, node: Node) -> None:
        """An entry that may be an environment variable; anything else is read by ``_value``."""
        is_variable = _ENV_NAME.fullmatch(name) and value.kind == "scalar" and (
            "_" in name or _ENV_SECTION.fullmatch(around.parent))
        if is_variable and self.constants:      # a constant of a settings module: a key and a value
            holder = around.subject
            if holder and redact.MARKER not in value.text and not records.is_filled_in(value.text):
                self.facts.config(("service", holder), name, value.text or None, self.file, value.line, DETECTOR)
            self._value(name, value, around, node)
        elif is_variable:
            self._variable(name, value.text, value.line, around)
        else:
            self._value(name, value, around, node)

    def _variable(self, name: str, value: str, line: int, around: _Around) -> None:
        """A configuration key of the service: the same as in a manifest that is known."""
        if redact.MARKER in value or records.is_filled_in(value):
            return
        self._address(name, value, line, around)
        if not around.subject or (self.file.root_id, self.file.path, line) in self.read_lines:
            return
        if classify(words_of(name)) == "port" and re.fullmatch(r"\d{2,5}", value):
            self._add(around.subject, "port", value, value, line, name, around)
        self.facts.config(("service", around.subject), name, value or None, self.file, line, DETECTOR)
        if around.environment != sysmap.path_environments(self.file.path):
            self.facts.scopes[self.file.root_id, self.file.path, line] = around.environment

    def _words(self, key: str, node: Node, around: _Around) -> None:
        """``NAME=value`` words, and the options of a command line."""
        for name, value in records.assignments(node.text) if _is_words(key, node.text) else ():
            self._variable(name, value, node.line, around)
        if around.subject and _COMMAND.fullmatch(words_of(key)):
            for name, value in records.options(node.text):
                if not records.is_filled_in(value):
                    self._attribute(name, records.scalar(value, node.line), around, None)

    # ---- facts

    def _add(self, service: str, kind: str, text: str, norm: str, line: int, key: str, around: _Around,
             doubt: str = "", witness: str = "") -> None:
        if not service or ("service", service) not in self.facts.names:
            return
        place = self.file.root_id, self.file.path
        name = "rate" if kind.startswith("requests_per_") else kind
        if name == "dependency" and (service, *place, line) in self.spoken_calls:
            return
        if (service, name, *place) in self.spoken or name != "dependency" and (*place, line) in self.spoken_lines:
            return
        self.found.append(Fact(("service", service), kind, text, norm, self.file.root_id, self.file.path, line,
                               key, around.environment, doubt, witness))

    def _attribute(self, key: str, node: Node, around: _Around, beside: Node | None, shown: str = "") -> None:
        """A plain value: decide what kind of fact its key names and read it."""
        leaf = words_of(key)
        text = node.text.strip()
        shown = shown or key
        self._address(key, text, node.line, around)
        if leaf == "IMAGE":
            self._image(text, node.line, around)
            return
        if not around.subject or not text or node.style == "expression" and not text[0].isdigit():
            return
        self._owner(leaf, text, node.line, around, shown)
        if _CALLS.fullmatch(leaf) or _FORBIDDEN.search(leaf):
            return                                  # see _listing; a single name is a list of one
        kind = classify(leaf, around.parent)
        if not kind or self._is_elsewhere(kind, leaf, around):
            if _TARGET_KEYS.fullmatch(leaf) and (local := _LOCAL.fullmatch(text)):
                self._add(around.subject, "port", local[1], local[1], node.line, shown, around,
                          self._unknown_heading(around))
            return
        read = read_value(kind, leaf, text, around.parent, self._unit_beside(beside),
                          self._period_beside(beside), self.file.path)
        if read is None:
            return
        value, norm, doubt = read
        if node.style == appformats.REPLACEABLE:
            doubt = doubt or "the environment may replace this default"
        self._add(around.subject, norm if kind == "rate" else kind, value, value if kind == "rate" else norm,
                  node.line, shown, around, doubt or self._unknown_heading(around))

    @staticmethod
    def _unit_beside(beside: Node | None) -> str:
        for key, value in beside.entries if beside else ():
            if words_of(key.text) in ("UNIT", "UNITS") and value.kind == "scalar":
                return _unit_of(value.text.upper())
        return ""

    @staticmethod
    def _period_beside(beside: Node | None) -> Fraction | None:
        for key, value in beside.entries if beside else ():
            name = words_of(key.text)
            if value.kind == "scalar" and re.fullmatch(
                    rf"(?:TIME_|RATE_)?(?:PERIOD|WINDOW|INTERVAL|PER|UNIT|DURATION|TIME_UNIT)(?:_SIZE)?{_TIME}", name):
                return _period_seconds(value.text, name)
        return None

    def _is_elsewhere(self, kind: str, leaf: str, around: _Around) -> bool:
        """Whether the key or a heading says that the value is about something else."""
        words = {word for key in (*around.path, around.above, leaf) for word in key.lower().split("_")}
        allowed = {"client"} if kind in ("max_body", "rate") else {"check"} if kind == "port" else set()
        if kind == "memory_limit" and "requests" in words or kind == "version" and "api" in words:
            return True
        return bool(words & _ELSEWHERE - allowed)

    def _unknown_heading(self, around: _Around) -> str:
        """A doubt when a heading between the service and the value is not understood."""
        for key in around.path:
            words = key.lower().split("_")
            if not key or "-".join(words) == around.subject:
                continue                        # "/" or the service's own name once more
            known = all(word in _GROUPING or word in _PURPOSE or sysmap.environment_word(word) for word in words)
            if not known and not classify(key) and words[0] not in ("aws", "google", "azurerm"):
                return f'it stands under "{key.lower()}", which may be something else'
        return ""

    def _image(self, text: str, line: int, around: _Around) -> None:
        """``registry.example/payroll:2.4.1`` gives the version of the service that it names."""
        match = re.fullmatch(r"(?:[^\s@]*/)?([^\s/:@]+):([^\s/:@]+)(?:@\S+)?", text)
        service = self.names.resolve(match[1]) if match else ""
        version = _VERSION.fullmatch(match[2]) if match else None
        if service and version and around.subject in ("", service):
            self._add(service, "version", match[2], version[1], line, "image", around)

    # ---- calls

    def _address(self, key: str, text: str, line: int, around: _Around) -> None:
        """An address of another service in the settings of a service: the one calls the other."""
        name = words_of(key)
        caller = self.read_lines.get((self.file.root_id, self.file.path, line)) or around.caller or around.subject
        if not caller or _NO_CALL.search(name) or any(_NO_CALL.search(word) for word in around.path):
            return
        for part in text.split(","):
            match = _ADDRESS.fullmatch(part.strip())
            if match is None or not (match["scheme"] or match["port"]):
                continue
            target = self._exact(match["host"])
            if not target or target == caller:
                continue
            named = target.replace("-", "_").upper() in name
            domain = match["domain"].lower()
            private = not domain or sysmap.is_private_domain(domain) or (
                domain.count(".") == 1 and not _PUBLIC_ENDING.search(domain) and match["port"])
            if private or named and match["port"]:
                self._add(caller, "dependency", target, target, line, key, around, witness="address")

    def _listing(self, key: str, node: Node, around: _Around) -> None:
        """A list, or a mapping, of the services that a service calls or must not call."""
        name = words_of(key)
        forbidden = _FORBIDDEN.search(name)
        self._owner_list(name, node, around, key)
        if not around.subject or not (forbidden or _CALLS.fullmatch(name)) or around.path and \
                self._unknown_heading(around):
            return
        if any(_FORBIDDEN.search(word) for word in around.path):
            forbidden = True
        # A map of names to addresses says where the calls go, not that these are all of them.
        if not forbidden and node.kind == "map" and any(
                value.kind == "scalar" and (match := _ADDRESS.fullmatch(value.text.strip()))
                and (match["scheme"] or match["port"]) for _, value in node.entries):
            for entry, value in node.entries:
                if value.kind == "scalar" and self._exact(entry.text):
                    self._address(key, value.text, value.line, around)
            return
        # Tools use "depends on" for the order of starting; such a list need not name every call.
        witness = "address" if name.endswith(("DEPENDS_ON", "DEPENDS")) else "list"
        items = [entry for entry, _ in node.entries] if node.kind == "map" else node.items
        targets = []
        for item in items:
            if item.kind == "map":
                target = self._record_name(item)[0]
            else:
                target = self._exact(re.sub(r"^\w+:", "", item.text.strip()).rsplit("/", 1)[-1])
            targets.append((target, item.line))
        for target, line in targets:
            if target and target != around.subject:
                self.calls_are_listed = self.calls_are_listed or witness == "list"
                self._add(around.subject, "forbidden" if forbidden else "dependency", target, target, line, key,
                          around, witness=witness)
        if not items and not forbidden and witness == "list" and node.kind == "seq":
            self.silent.append((around.subject, node, key))

    def _relation(self, node: Node, around: _Around) -> None:
        """A row such as ``caller, callee`` or ``from, to`` that connects two services."""
        given = {words_of(key.text): value for key, value in node.entries if value.kind == "scalar"}
        for caller_key in _CALLER_KEYS:
            for callee_key in _CALLEE_KEYS:
                if caller_key not in given or callee_key not in given:
                    continue
                caller, callee = (self._exact(given[k].text) for k in (caller_key, callee_key))
                if not caller or not callee or caller == callee:
                    continue
                plain = caller_key == "CALLER" or callee_key in ("CALLEE", "CALLS") or _CALLS.fullmatch(around.parent)
                heading = " ".join((*around.path, around.above))
                if any(_FORBIDDEN.search(word) for word in heading.split()) or any(
                        words_of(k.text) in ("ALLOWED", "ACTION", "DENY", "ALLOW") for k, _ in node.entries):
                    continue
                self._add(caller, "dependency", callee, callee, node.line, callee_key.lower(), around,
                          "" if plain else "the row may connect the two in another way", "list")
                return

    # ---- owners

    def _owner(self, leaf: str, text: str, line: int, around: _Around, shown: str) -> None:
        match = _OWNER_KEY.fullmatch(leaf)
        if match is None and _OWNER_PART.fullmatch(leaf):
            match = _OWNER_KEY.fullmatch(around.parent)
        if match is None or self._unknown_heading(around):
            return
        if {"repository", "repo", "git", "github", "file", "files"} & {
                word for key in (*around.path, around.above) for word in key.lower().split("_")}:
            return
        self._own(around.subject, match["word"], text, line, shown, around)

    def _own(self, service: str, word: str, text: str, line: int, shown: str, around: _Around) -> None:
        name = re.sub(r"^(?:group|team|squad):", "", text.strip()).rsplit("/", 1)[-1]
        if not _OWNER_NAME.fullmatch(name) or name.lower() in _NO_OWNER or self._exact(name):
            return
        if re.search(r"\.\w+$", name) or len(name.split()) > 4:
            return                                  # a file, a domain or a sentence
        owner = name if "/" not in text or not text.startswith("@") else text.strip()
        self.owned.append(_Owned(
            Fact(("service", service), "owner", owner, owner.lower(), self.file.root_id, self.file.path, line,
                 shown, around.environment), re.sub(r"(?<=[A-Z]{3})S$", "", word)))

    def _owner_list(self, name: str, node: Node, around: _Around, shown: str) -> None:
        """``maintainers: [north]``, and the reverse: ``teams: {north: [payroll, ledger]}``."""
        texts = [item for item in node.items if item.kind == "scalar" and item.text]
        if around.subject and _OWNER_KEY.fullmatch(name) and len(texts) == 1:
            self._own(around.subject, _OWNER_KEY.fullmatch(name)["word"], texts[0].text, texts[0].line, shown, around)
        collection = _OWNER_KEY.fullmatch(around.parent)
        if collection and not around.subject and node.kind == "seq" and not _OWNS.fullmatch(name):
            self._owns(shown, collection["word"], node, around)

    def _team(self, node: Node, around: _Around) -> None:
        """A record about a team that lists its services."""
        if around.subject:
            return
        name, collection = "", None
        given = next((value for key, value in node.entries
                      if words_of(key.text) in ("NAME", "ID", "TEAM", "SQUAD", "SLUG") and value.kind == "scalar"), None)
        if around.path and (collection := _OWNER_KEY.fullmatch(around.path[-1])) and given is not None:
            name = given.text
        elif len(around.path) > 1 and (collection := _OWNER_KEY.fullmatch(around.path[-2])):
            name = around.path[-1].lower().replace("_", "-")
        if not name or not collection:
            return
        self.teams.add(name.lower())
        for key, value in node.entries:
            if value.kind == "seq" and _OWNS.fullmatch(words_of(key.text)):
                self._owns(name, collection["word"], value, around)

    def _owns(self, team: str, word: str, services: Node, around: _Around) -> None:
        named = []
        for item in services.items:
            service = self._record_name(item)[0] if item.kind == "map" else self._exact(item.text)
            named.append((service, item.line))
        if named and sum(bool(service) for service, _ in named) * 2 > len(named):
            self.teams.add(team.lower())
            for service, line in named:
                if service:
                    self._own(service, word, team, line, "services", around)

    def _decide_owners(self) -> None:
        """Values under a word for a group count as owners when the same few recur."""
        stated = {key[1].rsplit("/", 1)[-1].lstrip("@") for key in self.facts.names if key[0] == "owner"}
        by_word: dict[str, dict[str, set[NodeKey]]] = defaultdict(lambda: defaultdict(set))
        for owned in self.owned:
            by_word[owned.word][owned.fact.norm].add(owned.fact.service)
        for owned in self.owned:
            values = by_word[owned.word]
            services = set().union(*values.values())
            recurs = len(values) > 1 and len(services) > len(values)
            known = owned.fact.norm.rsplit("/", 1)[-1] in stated | self.teams
            doubt = ""
            if len(values) == 1 and len(services) > 2 and not known:
                doubt = "every service has the same value there"
            elif not (_PLAIN_OWNER.fullmatch(owned.word) or recurs or known):
                doubt = f'the word "{owned.word.lower()}" may mean something else'
            fact = owned.fact
            if (fact.service[1], "owner", fact.root_id, fact.path) not in self.spoken \
                    and fact.service in self.facts.names:
                self.found.append(replace(fact, doubt=doubt))

    def _finished(self) -> list[Fact]:
        """Every fact once. A number of copies that a scaler changes is no fact."""
        return [fact for fact in dict.fromkeys(self.found)
                if fact.kind != "replicas" or fact.service[1] not in self.scaled]


def _is_words(key: str, text: str) -> bool:
    name = words_of(key)
    return "=" in text and (bool(_ENV_SECTION.fullmatch(name)) or re.match(r"[\"']?[A-Z][A-Z0-9_]*=", text) is not None)


def _is_pair(node: Node) -> tuple[Node, Node] | None:
    """``{name: PORT, value: 8080}``: the name is the key of the value."""
    if node.kind != "map" or len(node.entries) > 4:
        return None
    given = {words_of(key.text): value for key, value in node.entries}
    name = given.get("NAME") or given.get("KEY")
    if name is None or name.kind != "scalar" or "VALUE" not in given:
        return None
    return name, given["VALUE"]


def _is_api_description(text: str) -> bool:
    """An OpenAPI file describes calls and has a reader of its own."""
    return re.search(r"^\s*[\"']?(?:openapi|swagger)[\"']?\s*:", text[:2000], re.MULTILINE) is not None


# --------------------------------------------------------------------------- names of services

def harvest(files: list, known: set[str]) -> set[str]:
    """New names of services, as they are written, that the estate itself lists, by which folders and files are recognised.

    A collection counts as a list of services when its key, or its file, says so, its records
    have names, and either some of the names are known otherwise or the records say who owns
    them or what they call. ``application.yaml`` is no such list by its name: it holds the settings
    of one application, and its first keys are often those of a framework.
    """
    from kblayer import declared        # imported late: it uses this module

    folders = {sysmap.canonical(part) for file in files for part in file.path.split("/")[:-1]}
    found = declared.service_names(files)
    for file in files:
        if file.kind != "source" or not records.format_of(file.path) or _is_api_description(file.text):
            continue
        try:
            documents = records.read(file.path, file.text)
        except (ValueError, RecursionError):
            continue                            # reported when the file itself is read
        stem = "" if sysmap.SETTINGS_FILE.fullmatch(file.name) else words_of(file.name.split(".")[0])
        for document in documents:
            if document.kind == "map" and document.get("apiVersion") is not None:
                continue
            for names, has_facts in _collections(stem, document):
                elsewhere = sum(name in known or name in folders for name in map(sysmap.canonical, names))
                if len(names) > 1 and (elsewhere * 3 >= len(names) or has_facts):
                    found |= names
    return {name for name in found if sysmap.canonical(name) not in sysmap.GENERIC_NAMES | known}


def _collections(key: str, node: Node) -> Iterator[tuple[set[str], bool]]:
    """(names, whether the records state owners or calls) of lists of services."""
    members: list[tuple[str, Node]] = []
    is_named = bool(_SERVICE_COLLECTION.fullmatch(key))
    if node.kind == "seq":
        for item in node.items:
            name = next((value.text for wanted in (*_SERVICE_KEYS, "NAME", "ID", "SLUG") for k, value in item.entries
                         if words_of(k.text) == wanted and value.kind == "scalar"
                         and (is_named or wanted in _SERVICE_KEYS)), "")
            if name:
                members.append((name, item))
    elif node.kind == "map" and is_named:
        members = [(k.text, value) for k, value in node.entries if value.kind == "map"]
        if len(members) * 2 < len(node.entries):
            members = []
    names = {name.strip() for name, _ in members if _IDENTIFIER.fullmatch(name.strip())}
    if names and len(names) == len(members):
        keys = [{words_of(k.text) for k, _ in member.entries} for _, member in members]
        telling = sum(any(_CALLS.fullmatch(k) and k not in ("DEPENDS_ON", "NEEDS", "USES") or
                          _PLAIN_OWNER.fullmatch(k) for k in own) for own in keys)
        yield names, telling * 2 > len(members)
    for k, value in node.entries:
        if value.kind != "scalar":
            yield from _collections(words_of(k.text), value)
    for item in node.items:
        for k, value in item.entries:
            if value.kind != "scalar":
                yield from _collections(words_of(k.text), value)


def read(files: list, facts) -> list[Fact]:
    """All facts of the scan's files that are found by structure and vocabulary."""
    from kblayer import declared        # imported late: it uses this module

    names = Names(key[1] for key in facts.names if key[0] == "service")
    stated = declared.read(files, facts, names)
    return stated + Reader(facts, names).read([file for file in files if file.name != declared.FILE_NAME])


def single_values(found: list[Fact]) -> list[Fact]:
    """Facts without a doubt for which nothing else was found for the same service and place."""
    values: dict[tuple, set[str]] = defaultdict(set)
    for fact in found:
        if not fact.doubt:
            values[fact.service, fact.kind, fact.environment].add(fact.norm)
    return [fact for fact in found if not fact.doubt and fact.kind != "setting" and (
        fact.kind in ("dependency", "endpoint") or len(values[fact.service, fact.kind, fact.environment]) == 1)]
