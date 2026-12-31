"""Conformance: what documents say about a service, checked against the system map.

The comparison stage pairs a passage with a source passage and compares typed
values. It cannot see a wrong owner, a renamed endpoint or a wrong list of called
services. Here no pairing is needed: the map holds these facts with file and line,
so a statement about a service is compared with the map directly.

Checks (each has its own detector name, ``conformance.<check>``)
    owner         "Owner: team-a" against CODEOWNERS
    endpoint      method and path against the API description
    port          against manifests
    dependencies  the list of called services against addresses in manifests
    value         timeouts, retries, replicas, memory, rate and body limits, versions
    config_key    the name of a configuration key that the manifests now spell differently

Which service a statement is about (recorded as ``attributed_by``)
    table row     the first cell, or the cell in a column headed "Service", is one service;
                  an empty cell there repeats the row above. In a turned table the head of
                  the column is the service
    list item     "- name: value" below a heading that says what is listed ("Ports")
    sentence      the sentence names exactly one service
    title         the title, the headings above and the file name name exactly one service
    address       the statement is ``http://<service>:<port>`` or ``http://<service>.<domain>:<port>``
    key           the configuration key belongs to one service only
    path          the endpoint belongs to a collection that one service only describes
    A sentence that names another service than the title is not attributed. Nothing is
    attributed by resemblance; whatever is left over is counted under ``skipped``.

How an owner is recognised
    By the owners the map knows, not by one word for them. Words that most owner names of the
    estate share ("squad" in squad-north, squad-south) carry no meaning: "north" is enough.
    A column is an owner column when its head says so, when its head is such a shared word, or
    when most of its cells are owners the map knows and nothing else explains them.

Quantities
    Rates are compared per minute, sizes in bytes, durations in milliseconds. A rate without a
    time unit is not compared. "600 a minute (10 a second)" is one statement.

What is a statement
    A labelled cell or a ``Label: value`` line, where the whole label is known ("Calls",
    not "Must not call"), or a sentence with one of a few fixed wordings. Sentences about
    the past, plans or conditions are skipped, and so are passages under headings such as
    "Incident" or "History", and documents that a later version replaced.

Facts of the generic reader
    The map also holds facts that were read from files of unknown purpose (``generic.py``). They
    count beside those of the readers that know their files. A difference that rests on them is
    shown only when nothing is open: no doubt about the fact, one value for the service, kind and
    environment, and no other reader that says something else (``_weigh``).

Statements that an assisted reader recognised
    The rules above recognise fixed wordings. An assisted reader may have read the page as well
    (``readings.py``, role 'statement'). Its statements are checked where the rules recognised
    none of that kind for that value (``_AddedStatements``); theirs always stand. From there on
    both are judged by the same code. The finding says who recognised the statement.

Facts of assisted readers
    Facts that a model or a person proposed and whose text ``readings.py`` found in the file stand
    with those of the readers that know their files. The finding names the reader. A claim that
    something is absent ("no DELETE /v1/orders") rests on the reader having read everything, so
    it is hidden when the text of the files suggests that the thing is there after all.

What is shown
    A difference is recorded hidden, with ``hidden_because``, when the map holds several
    values and none of them can be chosen, when only a weak reading supports it, when the
    same text also stands in a document it does not apply to, or when the comparison stage
    already shows it.
"""

from __future__ import annotations

import json
import re
import sqlite3
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace
from difflib import SequenceMatcher
from fractions import Fraction
from typing import Iterable, Iterator

from kblayer import account, atoms, compare, generic, readings, relations, revisions, store, sysmap, verdicts
from kblayer.model import Atom

PREFIX = "conformance."
CHECKS = ("owner", "endpoint", "port", "dependencies", "value", "config_key")
#: Most undecided statements listed in the result; ``skipped`` always counts all of them.
MAX_UNDECIDED = 200

# --------------------------------------------------------------------------- wording

_OWNER_LABEL = re.compile(
    r"(?:service |code )?owner|owned by|owning team|team|contact|maintainer|maintained by"
    r"|responsible(?: team)?")
#: Keys of a registry that say nothing about owners when they stand over a column of a page.
_NO_OWNER_LABEL = frozenset(("name", "id", "slug", "group", "services", "value"))
_PORT_LABEL = re.compile(r"(?:container |service |http |listening |internal )?ports?")
_CALLS_LABEL = re.compile(
    r"calls|calls to|depends on|dependencies|dependency|upstreams?|upstream services|uses"
    r"|services called")
#: Relations that look like a list of dependencies and are not.
_OTHER_RELATION = re.compile(
    r"\b(?:not|never|forbidden|prohibited|disallowed|allowed)\b"
    r"|^(?:called|used|consumed|required) by$|^(?:callers?|consumers?|clients?|dependents)$")
_FORBIDDEN_HEADING = re.compile(r"\b(?:not|never|forbidden|prohibited|disallowed)\b", re.I)
_SERVICE_HEADER = re.compile(r"services?|components?|applications?|apps?|caller")
_DEFAULT_LABEL = re.compile(r"\bdefaults?\b")

#: For each kind of value: the words that name it (one group must be complete), and the words
#: that may stand beside them. Any other word makes the label unknown ("memory request").
_LIMIT_WORDS = "max maximum limit limits the a an of per in on for allowed configured".split()
_VALUE_WORDS: dict[str, tuple[tuple[str, ...], frozenset[str]]] = {
    "timeout": (("timeout", "deadline"), frozenset(
        [*_LIMIT_WORDS, "request", "response", "call", "own", "total", "overall", "service"])),
    "retries": (("retries", "retry count", "retry limit", "max retry"), frozenset(
        [*_LIMIT_WORDS, "number", "after", "failed", "call", "calls", "request", "requests",
         "count", "retry", "automatic", "failure", "on", "to", "outgoing", "outbound", "when", "it",
         "calls", "other", "others", "services"])),
    "replicas": (("replica", "replicas", "copies", "instances", "pods"), frozenset(
        ["number", "of", "count", "in", "the", "running", "configured", "expected", "service"])),
    "memory_limit": (("memory",), frozenset(
        [*_LIMIT_WORDS, "replica", "instance", "container", "pod", "copy", "each"])),
    "rate": (("rate limit", "requests per", "requests a", "requests an", "calls per"), frozenset(
        [*_LIMIT_WORDS, "rate", "requests", "calls", "request", "second", "minute", "hour",
         "client", "caller", "sender"])),
    "max_body": (("largest body", "largest payload", "maximum body", "max body", "maximum payload",
                  "max payload", "body limit", "payload limit", "body size", "payload size",
                  "largest request", "request size", "maximum request body", "max request body",
                  "largest request body"), frozenset(
        [*_LIMIT_WORDS, "request", "body", "payload", "size", "largest"])),
    "version": (("version", "release"), frozenset(
        ["current", "latest", "deployed", "running", "released", "service", "the", "in", "now"])),
}
#: Why a difference is not shown a second time. It is true all the same, and lists of pages count it.
SHOWN_ELSEWHERE = "the comparison stage already shows a difference here"
#: Configuration keys (in the form of ``sysmap.key_words``) that hold these values.
_VALUE_KEYS = {
    "timeout": re.compile(r"(?:^|_)(?:TIMEOUT|DEADLINE|TIME_LIMIT)(?:_IN)?(?:_[A-Z]+)?$"),
    "retries": re.compile(
        r"(?:^|_)(?:(?:MAX_)?RETR(?:Y|IES)(?:_(?:COUNT|LIMIT|MAX))?|MAX_RETRY_COUNT)$"),
    "rate": re.compile(
        r"(?:^|_)(?:RATE_?LIMIT|REQUESTS|CALLS)(?:_REQUESTS)?(?:_(?:PER|A)_(?:SECOND|SEC|MINUTE|MIN|HOUR)"
        r"|_RP[SMH])?$|(?:^|_)(?:MAX_)?RP[SM](?:_LIMIT)?$"),
    "max_body": re.compile(
        r"(?:^|_)(?:MAX_(?:REQUEST_)?(?:BODY|PAYLOAD|REQUEST)(?:_SIZE)?(?:_LIMIT)?"
        r"|(?:BODY|PAYLOAD)(?:_SIZE)?_(?:LIMIT|MAX)|(?:MAX_)?CLIENT_MAX_BODY_SIZE)(?:_BYTES|_KB|_MB|_KIB|_MIB|_GIB|_GB)?$"),
    "replicas": re.compile(r"^(?:REPLICAS|REPLICA_COUNT)$"),
    "memory_limit": re.compile(r"(?:^|_)MEMORY_LIMIT(?:_BYTES|_MB|_MIB|_GIB|_GB)?$"),
}
#: Keys that limit something else than the service's own requests.
_OTHER_SUBJECT = re.compile(
    r"(?:^|_)(?:DB|DATABASE|SQL|POOL|CONNECT|CONNECTION|IDLE|CACHE|REDIS|SESSION|LOCK|SHUTDOWN|DRAIN"
    r"|PROBE|HEALTH|HEALTHCHECK|KEEP_?ALIVE|SMTP|KAFKA|QUEUE|TLS|DNS)_")
#: Settings of the system map that hold these values.
_SETTINGS_OF = {
    "rate": ("requests_per_second", "requests_per_minute", "requests_per_hour"),
    "version": ("version", "api_version"),
}
_KEY_UNITS = (
    (re.compile(r"_(?:MS|MILLIS|MILLISECONDS)$"), "ms"),
    (re.compile(r"_(?:S|SEC|SECS|SECONDS)$"), "s"),
    (re.compile(r"_(?:MIN|MINS|MINUTES)$"), "minutes"),
    (re.compile(r"_BYTES$"), "bytes"),
    (re.compile(r"_KB$"), "KB"),
    (re.compile(r"_MB$"), "MB"),
    (re.compile(r"_GB$"), "GB"),
    (re.compile(r"_KIB$"), "KiB"),
    (re.compile(r"_MIB$"), "MiB"),
    (re.compile(r"_GIB$"), "GiB"),
)
#: A unit in brackets at the end of a label or column head: "Timeout (ms)", "Rate (per minute)".
_HEAD_UNIT = re.compile(
    r"\(\s*(?:in\s+)?(?P<unit>ms|milliseconds|s|sec|seconds|min|minutes|KB|MB|GB|KiB|MiB|GiB|bytes"
    r"|per (?:second|minute|hour)|rps|rpm)\s*\)[\s*`:]*$", re.I)
_DURATION_UNITS = frozenset("ms milliseconds s sec seconds min minutes".split())
_SIZE_UNITS = frozenset("kb mb gb kib mib gib bytes".split())
#: "`desk.maxTries` = 3" or "`desk.maxTries = 3`" at the start of a line or cell, perhaps with a remark.
_ASSIGNMENT = re.compile(
    r"[ \t]*(?:(?:[-*+]|\d{1,3}[.)])[ \t]+)?"
    r"(?:`(?P<k1>[A-Za-z][\w.:-]{0,80})[ \t]*=[ \t]*(?P<v1>[^`\n|]{1,40})`"
    r"|`(?P<k2>[A-Za-z][\w.:-]{0,80})`[ \t]*=[ \t]*`?(?P<v2>[^\s;,()|`]{1,40}"
    r"(?:[ \t](?:ms|s|seconds?|minutes?|[KMG]i?B)\b)?)`?)")
#: A key in brackets at the end of a value.
_KEY_REMARK = re.compile(r"\(\s{0,4}[\w.:-]{0,60}?(?:[a-z][A-Z]|[_.:])[\w.:-]{0,60}\s{0,4}\)[\s.]{0,4}$")
_METHOD_HEAD = re.compile(r"(?:http )?(?:method|verb)")
_PATH_HEAD = re.compile(r"path|route|endpoint|url path")
_CALLER_HEAD = re.compile(r"caller|calling service")
_CALLEE_HEAD = re.compile(r"callee|callee service|called service|downstream(?: service)?")
#: "Caller timeout", "callee's limit", "its limit".
_SIDE_LABEL = re.compile(r"(?:(?P<side>caller|callee)(?:['\u2019]s|s)?|(?P<own>its|their))(?: own)? (?P<rest>.+)")
#: Who else may be said not to retry.
_OTHER_RETRIER = re.compile(
    r"\b(?:you|callers?|clients?|consumers?|users?|operators?|sdk|library|driver|gateway|proxy)\b[^.;,]{0,30}$", re.I)
#: A sentence behind a list of calls that speaks of another relation.
_AFTER_LIST = re.compile(r"\b(?:not|never|no|nobody|nothing|calls? it|called by|callers?)\b", re.I)
#: Words by which a page says that it takes a version from the API description.
_FROM_SPEC = re.compile(r"\b(?:api description|openapi|swagger|info\.version|api specification)\b", re.I)
#: Versions that an API description often keeps whatever is released.
_PLACEHOLDER_VERSION = re.compile(r"0(?:\.\d+)*|1(?:\.0)*")

_NUMBER_WORDS = {word: str(number) for number, word in enumerate(
    "zero one two three four five six seven eight nine ten".split())}
_NUMBER = rf"\d+|{'|'.join(_NUMBER_WORDS)}"
_NO_RETRY = re.compile(
    r"\b(?:(?:does not|doesn't|never|do not)\s+retr(?:y|ies)|no\s+retries|without\s+retries)\b"
    r"(?=(?:\s+(?:by itself|on its own|itself|automatically|of its own))?\s*(?:[.;,:)]|$))", re.I)
_RETRY_COUNT = re.compile(
    rf"\bretr(?:y|ies)\s+(?:up\s+to\s+|at\s+most\s+)?(?P<n>{_NUMBER})\s+times\b"
    rf"|\b(?P<m>{_NUMBER})\s+retries\b"
    rf"|\btr(?:y|ies)\s+again,?\s+(?:up\s+to\s+|at\s+most\s+)?(?P<o>{_NUMBER})\s+times\b", re.I)
_REPLICA_COUNT = re.compile(
    rf"\b(?:runs|has)\s+(?:with\s+)?(?:only\s+)?(?P<n>{_NUMBER})\s+(?:\w+\s+)?"
    r"(?:replicas?|copies|instances|pods)\b", re.I)
_TIMEOUT_VALUE = re.compile(
    r"\b(?:(?:timeout|time[ -]limit|deadline)\s+(?:is|of)|times?\s+out\s+after)\s+(?P<n>\d+(?:\.\d+)?\s*(?:ms|s|seconds?|milliseconds?|minutes?))\b",
    re.I)
_RATE_VALUE = re.compile(
    r"(?<![\w.,])(?P<n>\d{1,3}(?:,\d{3})+|\d+)\s+requests\s+(?:per|an?)\s+(?P<p>second|minute|hour)\b",
    re.I)
_SIZE = r"\d+(?:\.\d+)?\s*(?:[KMG]i?B?|bytes)"
_MEMORY_VALUE = re.compile(
    rf"\bmemory\s+limit\s+(?:is|of)\s+(?P<n>{_SIZE})(?!\w)"
    rf"|(?<![\w.])(?P<m>{_SIZE})\s+(?:of\s+memory|memory\s+limit)\b", re.I)
_BODY_VALUE = re.compile(
    rf"\b(?:body|payload)(?:\s+size)?\s+limit\s+(?:is|of)\s+(?P<n>{_SIZE})(?!\w)"
    rf"|\b(?:body|bodies|payloads?)\s+(?:(?:may|can)\s+be\s+|of\s+|are\s+|is\s+)?"
    rf"(?:up\s+to|at\s+most|limited\s+to)\s+(?P<m>{_SIZE})(?!\w)", re.I)
_VERSION_VALUE = re.compile(
    r"\b(?:currently|current|runs|running|deployed|is\s+(?:now\s+)?(?:at|on))\s+(?:(?:is|at|on|as|in|with)\s+)?"
    r"(?:the\s+)?(?:version|release)\s+(?:is\s+)?v?(?P<n>\d+\.\d+\.\d+)(?![\w.]*\d)", re.I)
_PER_MINUTE = {"s": Fraction(60), "m": Fraction(1), "h": Fraction(1, 60)}
#: A number with, perhaps, what it counts and its time unit.
_RATE_NUMBER = re.compile(
    r"(?<![\w.,])(\d{1,3}(?:[,\u00a0\u202f]\d{3})+|\d+(?:\.\d+)?)(?:\s*(rps|rpm|r/s|r/m)\b"
    r"|(?:\s*(?:requests?|reqs?|calls?))?(?:\s*/\s*|\s+(?:per|an?|each|every)\s+)"
    r"(s|sec|second|m|min|minute|h|hr|hour)\b)?", re.I)
_PERIOD_IN_NAME = re.compile(
    r"(?:\b|_)(?:per|an?)[ _](s|m|h)(?:ec|econd|in|inute|our)?(?:\b|_|$)|(?:\b|_)rp(s|m)(?:\b|_|$)", re.I)
_VERSION_NUMBER = re.compile(r"(?<![\w.])v?(\d+(?:\.\d+)+(?:[-+][0-9A-Za-z.+-]*[0-9A-Za-z])?)(?![\w.]*\d)")
#: Words that may stand beside a count without changing it.
_COUNT_WORDS = re.compile(
    r"\b(?:up to|at most|max(?:imum)?(?: of)?|times|retries|replicas?|copies|copy|instances?|pods?"
    r"|in|per|each|after|the|a|first|failed|call|request|only)\b")
_NOT_SET = re.compile(r"\b(?:not|none|no)\b.*\b(?:set|configured|limit|limited|defined|known|run)\b", re.I)
_CONFIG_KEY = re.compile(r"(?<![\w<>{}$*.-])[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+(?![\w<>{}*]|\.\w)")
#: A key such as `retry_wait_ms`, `retry-wait-ms` or `desk.retryWaitMs`, marked as code. Looked for only where
#: readings list the settings.
_LOWER_KEY = re.compile(r"`([A-Za-z][\w-]*(?:[.:][A-Za-z][\w-]*)*)`")
#: Headings under which a page tells how to run a service on one's own machine.
_OWN_MACHINE = re.compile(
    r"\b(?:local(?:ly)?|developing|getting started|quick ?start|prerequisites|on your (?:own )?(?:machine|laptop|computer))\b", re.I)
#: Column heads under which a team stands for another reason than ownership.
_OTHER_ROLE = re.compile(
    r"\b(?:review\w*|escalat\w*|page[ds]?|notif\w*|backup|approv\w*|support\w*|consult\w*|inform\w*"
    r"|on-?call|uses?|users?|used|clients?|consumers?|channel|repositor\w*|repo|author|previous\w*|former\w*"
    r"|area|folder|path|handle)\b")
#: The same, and heads that say whom to wake or to ask.
_TO_CALL = re.compile(rf"{_OTHER_ROLE.pattern}|\b(?:wake\w*|calls?|ask|phone|alert\w*|tell)\b")
_LISTEN_PORT = re.compile(
    r"\b(?:listens?|served|serves|runs|available|exposed|reachable)\s+(?:\w+\s+)?(?:on|at)\s+"
    r"(?:the\s+)?(?:tcp\s+|http\s+)?port\s+(\d{2,5})\b", re.I)
_OWNED_BY = re.compile(
    r"\b(?:is\s+)?(?:owned|maintained|operated)\s+by\s+(?:the\s+)?"
    r"|\b(?:owner|owning\s+team)\s+is\s+(?:the\s+)?", re.I)
_CALLS_VERB = re.compile(r"\b(?:calls|depends\s+on)\s+", re.I)
_NEGATED_VERB = re.compile(
    r"\b(?:not|never|cannot|only|longer|nobody|no\s+one|nothing)\b[^.;]{0,20}$", re.I)
#: Sentences that need not describe the present state.
_NOT_PRESENT = re.compile(
    r"\b(?:was|were|had|used\s+to|formerly|previously|originally|until|since|once|no\s+longer"
    r"|will|would|planned|proposed|should|could|might|example|suppose)\b", re.I)
_HISTORICAL = re.compile(
    r"\b(?:incidents?|post-?mortems?|history|historical|changelog|archived?|deprecated"
    r"|lessons|migration|proposals?|decisions?|adrs?)\b", re.I)

#: Words beside an endpoint that may say it does not exist.
_DENIED = re.compile(
    r"\b(?:no|not|never|cannot|without|instead|removed|planned|deprecated|obsolete|former(?:ly)?)\b|n't\b", re.I)
#: A denial that says itself what does not exist: "there is no DELETE", "not POST /v1/orders".
_DENIED_CALL = re.compile(
    r"\b(?:no|not|without)\s+(?:(?:an?|any|separate)\s+)?(GET|POST|PUT|PATCH|DELETE|HEAD)\b"
    r"(?:\s+(/[^\s,;)]*))?")
#: These announce a report even beside the name of a service.
_EVENT = re.compile(r"\b(?:incidents?|post-?mortems?|changelog|deprecated)\b", re.I)

_SENTENCE_BREAK = re.compile(
    r"(?<=[.!?])\s+(?=[^\sa-z])|\n\s*\n|\n(?=\s*(?:[-*+]|\d+[.)])\s)")
_LABEL_LINE = re.compile(r"[ \t]*(?:[-*+]|\d+[.)])?[ \t]*([A-Za-z][\w ()/-]{1,40}?)[ \t]*"
    r"(?::(?=\s)|[\u2013\u2014](?=\s)|(?<=[ \t])-(?=\s))")
_LINK_TARGET = re.compile(r"(?<=\])\([^()\s]*(?:\s+\"[^\"]*\")?\)")
#: "@acme/team-a", "team-a" and "Team A"; not "#team-a" (a channel) or "team lead".
_TEAM = re.compile(r"@[\w.-]+/[\w.-]+|(?<![\w/#-])(?:[Tt]eam[-_][A-Za-z][\w-]*|Team [A-Z][\w-]*)")
#: With a domain, only plain HTTP counts: an encrypted public address has the port of a proxy.
_ADDRESS = re.compile(
    r"\b(?:https?://([A-Za-z][A-Za-z0-9_-]*)|http://([A-Za-z][A-Za-z0-9_-]*)(?:\.[A-Za-z0-9_-]+)+):(\d{2,5})\b")
#: "90 s in production, set by FEED_TIMEOUT_SECONDS": the text itself names the key of the value.
_SET_BY = re.compile(
    r"\b(?:set|configured|controlled|defined|given|governed|fixed)\s+(?:by|in|through|via|with|as)\s+(?:the\s+)?"
    r"(?:(?:key|setting|variable|environment\s+variable)\s+)?([A-Za-z][\w.-]*\w)")


def _plain(text: str) -> str:
    """The text without Markdown marks and link targets, with every offset unchanged."""
    text = _LINK_TARGET.sub(lambda match: " " * len(match.group()), text)
    return re.sub(r"[`*\[\]]", " ", text)


def _words(text: str) -> str:
    """A label in comparable form: lower case, single spaces, no bracketed remark."""
    return " ".join(re.sub(r"\([^)]*\)", " ", text).lower().strip(" \t:").split())


def _split_label(label: str) -> tuple[str, set[str]]:
    """A label without the environments it names, and those environments."""
    found = compare.environments(label)
    kept = [word for word in _words(label).split() if not compare.environments(word)]
    while found and kept and kept[-1] in ("in", "on", "for"):
        kept.pop()
    return " ".join(kept), found


# --------------------------------------------------------------------------- the map

@dataclass(frozen=True)
class _Fact:
    """Something the map says about a service, and where it is written."""

    text: str                   # as shown: "team-north", "7491", "11000"
    norm: str
    root_id: int
    path: str
    line: int
    key: str = ""               # configuration key, or the setting's name
    node_id: int = 0
    origin: str = ""            # "generic", "declared" or "proposed" for facts of ``sysmap_fact``
    doubt: str = ""             # why the generic reader is not sure
    witness: str = ""           # dependencies of the generic reader: "list" or "address"
    written: str = ""           # generic: the key as written in the file
    stated: frozenset[str] | None = None        # environments that the structure states
    reading: str = ""           # proposed: the reading of an assisted reader (``readings.Reading.ident``)

    @property
    def environments(self) -> frozenset[str]:
        return sysmap.path_environments(self.path) if self.stated is None else self.stated


def _weigh(facts: list[_Fact], other_key: bool = False) -> tuple[list[_Fact], str]:
    """The facts to judge by, and why a difference from them must stay hidden ('' for none).

    A declared place decides alone. Then come the readers that know their files; the generic
    reader can only cast doubt on them, and only by a plain fact. ``other_key`` says that two
    keys of this kind may be two settings, so that different values need not disagree.

    What an assisted reader proposed stands with the readers that know their files. Neither
    outranks the other: when they give different values, the difference stays hidden.
    """
    declared = [fact for fact in facts if fact.origin == "declared"]
    if declared:
        several = len({fact.norm for fact in declared}) > 1
        return declared, "the declared source gives several values" if several else ""
    known = [fact for fact in facts if not fact.origin]
    proposed = [fact for fact in facts if fact.origin == "proposed" and not fact.doubt]
    if proposed:
        by_rules = [fact for fact in facts if fact.origin == "generic" and not fact.doubt]
        norms = {fact.norm for fact in known or proposed[:1]}
        rivals = [fact for fact in proposed if fact.norm not in norms]
        if rivals:
            return known + proposed, f"another file gives {rivals[0].text} ({rivals[0].path}:{rivals[0].line})"
        # Where the generic reader found the same, the finding need not rest on the assisted one.
        known += [fact for fact in by_rules if fact.norm in norms] + proposed
    plain = [fact for fact in facts if fact.origin and fact.origin != "proposed" and not fact.doubt]
    if known:
        rivals = [fact for fact in plain if not other_key or fact.key in {one.key for one in known}]
        if rivals and not {fact.norm for fact in rivals} & {fact.norm for fact in known}:
            return known, f"another file gives {rivals[0].text} ({rivals[0].path}:{rivals[0].line})"
        return known, ""
    if plain:
        several = len({fact.norm for fact in plain}) > 1
        return plain, "several values were found for the service" if several else ""
    return facts, facts[0].doubt if facts else ""


#: Detectors of files that say how a service is deployed.
_DEPLOYED_BY = ("compose", "k8s", "chart")


class _Map:
    """The system map by service. A service may have several nodes (see ``_merge``)."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.nodes = {row["node_id"]: row for row in conn.execute("SELECT * FROM map_node")}
        edges = conn.execute("SELECT * FROM map_edge ORDER BY edge_id").fetchall()
        self.group = {node_id: node_id for node_id, node in self.nodes.items()
                      if node["type"] == "service"}
        #: Repositories that are one service: their catch-all owner is that service's owner.
        self.single_service_roots: set[int] = set()
        self._merge(edges)
        self.owners: dict[int, list[_Fact]] = defaultdict(list)
        self.endpoints: dict[int, list[_Fact]] = defaultdict(list)
        self.ports: dict[int, list[_Fact]] = defaultdict(list)
        self.dependencies: dict[int, list[_Fact]] = defaultdict(list)
        self.values: dict[int, list[_Fact]] = defaultdict(list)
        self.settings: dict[int, list[_Fact]] = defaultdict(list)
        #: Folders in which a manifest deploys the service: (root, folder).
        self.deployments: dict[int, set[tuple[int, str]]] = defaultdict(set)
        self.in_estate: set[int] = set()        # has its own folder or API description
        #: Words under which the estate's files name owners: "squad".
        self.owner_words: set[str] = set()
        #: CODEOWNERS lines that apply to everything: (root, path, line).
        self.catch_all = {
            (edge["root_id"], edge["path"], edge["line"]) for edge in edges
            if edge["relation"] == "owned_by" and self.nodes[edge["src"]]["type"] == "path"
            and self.nodes[edge["src"]]["name"] in ("*", "**", "/**", "/")}
        self._read_edges(edges)
        self._read_values(conn)
        self._read_generic(conn)
        self.teams = _Teams(
            [node["name"] for node in self.nodes.values() if node["type"] == "owner"],
            {node["norm"].split("#")[0] for node in self.nodes.values()
             if node["type"] in ("repository", "service")}, self.owner_words)
        for facts in self.owners.values():
            facts[:] = [replace(fact, norm=self.teams.key(fact.text)) for fact in facts]
        #: Whether assisted readers listed settings: then lower-case keys are known as well.
        self.has_read_settings = any(
            fact.origin == "proposed" for facts in self.values.values() for fact in facts)
        self.key_holders: dict[str, set[int]] = defaultdict(set)
        for service, facts in self.values.items():
            for fact in facts:
                self.key_holders[fact.key].add(service)
        self.names = _Names(self.nodes, self.group)
        self._conn = conn
        from kblayer import shapes              # it imports this module
        self.roster = shapes.Roster(self, (row["text"] for row in conn.execute(
            "SELECT DISTINCT d.text FROM item i JOIN doc_text d ON d.sha256 = i.sha256"
            " WHERE i.scan_id = ? AND i.kind = 'doc'", (store.latest_scan_id(conn),))))
        self._source_words: set[str] | None = None
        self._written: dict[str, bool] = {}

    def in_sources(self, key: str) -> bool:
        """Whether a configuration key is written in any captured file that is no document."""
        if self._source_words is None:
            texts = self._conn.execute(
                "SELECT DISTINCT d.text FROM item i JOIN doc_text d ON d.sha256 = i.sha256"
                " WHERE i.scan_id = ? AND i.state = 'captured' AND i.kind IN ('source', 'code', 'other')",
                (store.latest_scan_id(self._conn),))
            self._source_words = {word for row in texts
                                  for word in re.findall(r"[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+", row["text"])}
        return key in self._source_words

    def is_written(self, word: str) -> bool:
        """Whether a word stands as a whole in any captured file that is no document."""
        if word not in self._written:
            pattern = re.compile(rf"(?<!\w){re.escape(word)}(?!\w)")
            self._written[word] = any(pattern.search(text) for text in self._texts_with(word))
        return self._written[word]

    def may_offer(self, method: str, path: str) -> bool:
        """Whether a file that is no document writes a path and, not far below, the method.

        A reader can miss a call. What the text shows to be there is not reported as absent.
        """
        parts = [re.escape(part) if not re.match(r"[{:<]", part) else r"[{:<][^/\s\"']+" for part in path.split("/")]
        pattern = re.compile("/".join(parts) + r"(?![\w/{<-])")
        for text in self._texts_with(next((part for part in path.split("/")[::-1] if re.match(r"\w", part)), "/")):
            lines = text.split("\n")
            for number, line in enumerate(lines):
                near = "\n".join(lines[max(0, number - 2):number + 40])
                if pattern.search(line) and readings.names_word(near, method):
                    return True
        return False

    def own_files_name(self, service: int, other: int, facts: list["_Fact"]) -> bool:
        """Whether a file from which only this service's calls were read also names the other service."""
        files = {(fact.root_id, fact.path) for fact in facts}
        shared = {(fact.root_id, fact.path) for one, entries in self.dependencies.items() if one != service
                  for fact in entries}
        for root_id, path in files - shared:
            row = self._conn.execute(
                "SELECT d.text FROM item i JOIN doc_text d ON d.sha256 = i.sha256"
                " WHERE i.scan_id = ? AND i.root_id = ? AND i.path = ?",
                (store.latest_scan_id(self._conn), root_id, path)).fetchone()
            if row and readings.names_word(row["text"], self.nodes[other]["norm"]):
                return True
        return False

    def held_key(self, key: str, service: int) -> str:
        """The key of the sources that a page writes with another separator or a prefix: ``Desk:maxTries``."""
        if key in self.key_holders:
            return key
        words = sysmap.key_words(key)
        name = sysmap.key_words(self.nodes[service]["name"])
        for held in sorted({fact.key for fact in self.values[service]}):
            other = sysmap.key_words(held)
            if words == other or f"{name}_{other}" == words or f"{name}_{words}" == other:
                return held
        return key

    def is_own_file(self, service: int, path: str) -> bool:
        """Whether a folder or the name of a file is called like the service."""
        return any(self.names.exactly(part) == service for part in [*path.split("/")[:-1], path.rsplit("/", 1)[-1].split(".")[0]])

    def has_other_port(self, service: int, port: str) -> bool:
        """Whether a file that is no document gives the service this port in an address: ``http://desk:4318``."""
        names = {self.nodes[node]["norm"] for node, one in self.group.items() if one == service}
        pattern = re.compile(rf"(?<![\w.-]){'(?:' + '|'.join(map(re.escape, sorted(names))) + ')'}:{re.escape(port)}(?!\d)", re.I)
        return any(pattern.search(text) for text in self._texts_with(f":{port}"))

    def _texts_with(self, word: str) -> list[str]:
        """The texts of captured files that are no documents and hold a word."""
        return [row["text"] for row in self._conn.execute(
            "SELECT DISTINCT d.text FROM item i JOIN doc_text d ON d.sha256 = i.sha256"
            " WHERE i.scan_id = ? AND i.state = 'captured' AND i.kind <> 'doc' AND instr(d.text, ?) > 0",
            (store.latest_scan_id(self._conn), word))]

    def _merge(self, edges: list[sqlite3.Row]) -> None:
        """Treat a declared name as its folder's service when nothing else uses that name.

        A specification of another service that lies in a folder is therefore not merged:
        that service has a folder or a manifest of its own. The name of the package in a
        folder is the folder's service even when it is also deployed under that name.
        """
        detectors: dict[int, set[str]] = defaultdict(set)
        folders: dict[int, set[int]] = defaultdict(set)
        for edge in edges:
            if edge["relation"] == "lives_in":
                detectors[edge["src"]].add(edge["detector"])
            elif edge["relation"] in ("packaged_as", "holds_spec_of"):
                folders[edge["dst"]].add(edge["src"])
        own_folder = {"folder_name", "named_folder", "root_name"}
        packages = {edge["dst"] for edge in edges if edge["relation"] == "packaged_as"}
        for declared, holders in folders.items():
            independent = own_folder if declared in packages else own_folder | {"compose", "k8s", "catalog"}
            if len(holders) == 1 and not detectors[declared] & independent:
                self.group[declared] = next(iter(holders))
        for declared in self.group:             # a holder may itself be another folder's package
            seen = {declared}
            while self.group[self.group[declared]] not in seen | {self.group[declared]}:
                seen.add(self.group[declared])
                self.group[declared] = self.group[self.group[declared]]
        for edge in edges:
            if edge["detector"] == "root_name":
                self.single_service_roots.add(edge["root_id"])

    def _read_edges(self, edges: list[sqlite3.Row]) -> None:
        targets = {"owned_by": self.owners, "exposes": self.endpoints,
                   "listens_on": self.ports, "publishes_port": self.ports,
                   "depends_on": self.dependencies}
        for edge in edges:
            service = self.group.get(edge["src"])
            if service is None:
                continue
            if edge["relation"] == "lives_in" and edge["detector"] in _DEPLOYED_BY:
                self.deployments[service].add((edge["root_id"], edge["path"].rpartition("/")[0]))
            if edge["relation"] == "exposes" or edge["detector"] in (
                    "folder_name", "named_folder", "root_name"):
                self.in_estate.add(service)
            if edge["relation"] not in targets or edge["detector"] in ("generic", "declared", "proposed"):
                continue                        # the facts of sysmap_fact: see _read_generic
            node = self.nodes[edge["dst"]]
            name, norm, node_id = node["name"], node["norm"], node["node_id"]
            if edge["relation"] == "owned_by":
                name = name.rsplit("/", 1)[-1]
            elif edge["relation"] == "depends_on":
                node_id = self.group[edge["dst"]]
                name, norm = self.nodes[node_id]["name"], str(node_id)
                if node_id == service:
                    continue
            witness = "shared" if edge["detector"] == sysmap.SHARED_MAP else ""
            targets[edge["relation"]][service].append(
                _Fact(name, norm, edge["root_id"], edge["path"], edge["line"], "", node_id, witness=witness))

    def _read_values(self, conn: sqlite3.Connection) -> None:
        generic = {(row["root_id"], row["path"], row["line"]) for row in conn.execute(
            "SELECT root_id, path, line FROM map_edge WHERE relation = 'configured_by'"
            " AND detector = 'generic'")}
        scopes = {(row["root_id"], row["path"], row["line"]): _environment_set(row["environment"])
                  for row in conn.execute("SELECT * FROM sysmap_scope")}
        for row in conn.execute(
            "SELECT v.*, n.name FROM sysmap_value v JOIN map_node n ON n.node_id = v.node_id"
            " WHERE v.redacted = 0 ORDER BY v.root_id, v.path, v.line"
        ):
            if row["holder_id"] in self.group:
                place = row["root_id"], row["path"], row["line"]
                name, stated = row["name"], scopes.get(place)
                section, _, key = name.partition(".")
                if key and stated is None and sysmap.environment_word(section):
                    # ``[production] wait-ms = 90`` is the key ``wait-ms`` in production.
                    name, stated = key, frozenset({sysmap.environment_word(section)})
                self.values[self.group[row["holder_id"]]].append(
                    _Fact(row["value"], row["value"], *place, name, row["node_id"],
                          origin="generic" if place in generic else "", stated=stated))
        for row in conn.execute("SELECT * FROM sysmap_setting ORDER BY root_id, path, line"):
            service = self.group[row["service_id"]]
            self.settings[service].append(
                _Fact(row["value"], row["norm"], row["root_id"], row["path"], row["line"],
                      row["setting"], service))


    def _read_generic(self, conn: sqlite3.Connection) -> None:
        """What the generic reader found and assisted readers proposed, beside the other facts."""
        read_already = {(service, fact.root_id, fact.path, fact.line)
                        for service, facts in self.values.items() for fact in facts}
        for row in conn.execute("SELECT * FROM sysmap_fact ORDER BY root_id, path, line, rowid"):
            service = self.group.get(row["service_id"])
            kind = row["kind"]
            if service is None or kind == "forbidden":
                continue
            value, norm, node_id = row["value"], row["norm"], row["target_id"]
            if kind == "owner":
                value = value.rsplit("/", 1)[-1]
                if not row["doubt"] and (row["origin"] != "proposed" or names_owner(row["key"])):
                    self.owner_words.add(_words(re.sub(r"[-_]", " ", row["key"].rsplit("/", 1)[-1])))
            elif kind == "dependency":
                node_id = self.group.get(node_id, 0)
                if node_id == service:
                    continue
                norm = str(node_id)
                value = self.nodes[node_id]["name"] if node_id else ""
            elif kind == "setting" and (not value or "_" not in sysmap.key_words(row["key"])
                                        or (service, row["root_id"], row["path"], row["line"]) in read_already):
                continue                        # a key of one word ("port") is no name of a setting
            doubt = "" if kind == "port" and _in_server_block(row["doubt"], row["key"], row["path"]) else row["doubt"]
            fact = _Fact(value, norm, row["root_id"], row["path"], row["line"],
                         row["key"] if kind == "setting" else
                         kind if kind not in ("owner", "port", "dependency", "endpoint") else "", node_id,
                         row["origin"], doubt, row["witness"], row["key"],
                         _environment_set(row["environment"]), row["reading"])
            {"owner": self.owners, "port": self.ports, "dependency": self.dependencies,
             "endpoint": self.endpoints, "setting": self.values}.get(
                kind, self.settings)[service].append(fact)


class _ServiceNames:
    """The part of ``_Map`` that recognises services by name, for callers that need nothing else."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.nodes = {row["node_id"]: row for row in conn.execute("SELECT * FROM map_node WHERE type = 'service'")}
        self.group = {node_id: node_id for node_id in self.nodes}
        self.single_service_roots: set[int] = set()
        _Map._merge(self, conn.execute(
            "SELECT * FROM map_edge WHERE relation IN ('lives_in', 'packaged_as', 'holds_spec_of')"
            " ORDER BY edge_id").fetchall())
        self.names = _Names(self.nodes, self.group)


def service_of_page(conn: sqlite3.Connection, root_id: int, path: str) -> str:
    """The name of the one service that a captured page is about, by its title and its file name, or ''."""
    row = conn.execute("SELECT sha256 FROM item WHERE scan_id = ? AND root_id = ? AND path = ?"
                       " AND state = 'captured' AND kind = 'doc'", (store.latest_scan_id(conn), root_id, path)).fetchone()
    if row is None:
        return ""
    first = next((one["heading_path"] for one in verdicts.passages_of_blob(conn, row["sha256"]) if one["heading_path"]), "")
    known = _ServiceNames(conn)
    service = _title_service(known, first.split(" > ")[0], "", path)
    return known.nodes[service]["name"] if service is not None else ""


def names_owner(key: str) -> bool:
    """Whether a key itself says that its value is an owner. A cell of a register has no such key."""
    return generic._OWNER_KEY.fullmatch(generic.words_of(key)) is not None


def _last_part(key: str) -> str:
    """``retryWaitMs`` for ``desk.retryWaitMs`` and ``Desk:retryWaitMs``."""
    return re.split(r"[.:]", key)[-1]


def _key_parts(key: str) -> list[str]:
    """The words of a key without the names it stands under: RETRY, WAIT, MS."""
    return sysmap.key_words(_last_part(key)).split("_")


def _in_server_block(doubt: str, key: str, path: str) -> bool:
    """Whether a port is doubted only for standing in the server block of a well known framework."""
    match = re.fullmatch(r'it stands under "(kestrel|play|quarkus)", which may be something else', doubt)
    if match is None:
        return False
    name, wanted = path.rsplit("/", 1)[-1].lower(), _last_part(key).lower()
    if match[1] == "kestrel":
        return wanted == "url" and name.startswith("appsettings")
    return wanted == "port" and name.startswith("application")


def _environment_set(text: str) -> frozenset[str]:
    return frozenset(text.split(",")) if text else frozenset()


class _Teams:
    """The owners the map knows, and how a text may name them."""

    def __init__(self, owners: list[str], other_names: set[str],
                 owner_words: Iterable[str] = ()) -> None:
        self._owner_words = {word for word in owner_words if word not in _NO_OWNER_LABEL}
        teams = sorted({owner.rsplit("/", 1)[-1].lstrip("@") for owner in owners})
        words = Counter(word for team in teams for word in set(self._split(team)))
        #: Words of most owner names; they do not tell one owner from another.
        self.shared = {word for word, count in words.items()
                       if count >= 2 and count * 2 > len(teams)} | {"team"}
        self.keys = {self.key(team) for team in teams}
        self._other_names = other_names
        prefixes = {self._split(team)[0] for team in teams if len(self._split(team)) > 1} & self.shared
        suffixes = {self._split(team)[-1] for team in teams if len(self._split(team)) > 1} & self.shared
        forms = ["[-_ ]".join(map(re.escape, self._split(team)))
                 for team in sorted(teams, key=len, reverse=True) if len(self._split(team)) > 1]
        forms += [rf"{re.escape(word)}[-_][A-Za-z][\w-]*" for word in sorted(prefixes)]
        forms += [rf"[A-Za-z][\w-]*[-_]{re.escape(word)}" for word in sorted(suffixes)]
        forms += [rf"{re.escape(word.capitalize())} (?-i:[A-Z])[\w-]*" for word in sorted(prefixes)]
        self._pattern = re.compile(
            rf"(?<![\w/#.-])(?:{'|'.join(forms)})(?![\w-])", re.IGNORECASE) if forms else None

    @staticmethod
    def _split(name: str) -> list[str]:
        return [word for word in re.split(r"[-_ ]+", name.lower()) if word]

    def key(self, name: str) -> str:
        """The part of a name that tells it from the others: "north" for ``@acme/squad-north``."""
        words = self._split(name.rsplit("/", 1)[-1].lstrip("@"))
        return "-".join(word for word in words if word not in self.shared) or name.lower()

    def find(self, text: str) -> list[str]:
        """Owner names in a cell: written like one, or, as the whole cell, the short form."""
        found = [match.group() for match in _TEAM.finditer(text)]
        if not found and self._pattern is not None:
            found = [match.group() for match in self._pattern.finditer(text)]
        whole = " ".join(re.sub(r"\([^)]*\)", " ", text).split()).strip(" .")
        if not found and whole and self.key(whole) in self.keys:
            found = [whole]
        if not found:                           # "North, `#north`": the name and its channel
            first = re.split(r"[,;(/]|\s[\u2013\u2014\u00b7-]\s", " ".join(text.split()))[0].strip(" .")
            found = [first] if first and self.key(first) in self.keys else []
        return found

    def at(self, text: str, start: int, end: int) -> re.Match[str] | None:
        """An owner name that begins exactly at ``start``."""
        match = _TEAM.match(text, start, end)
        return match or (self._pattern.match(text, start, end) if self._pattern else None)

    @staticmethod
    def abbreviates(one: str, other: str) -> bool:
        """Whether two owner names are one name in two lengths: "north-eng", "North Engineering"."""
        a, b = (_Teams._split(name.rsplit("/", 1)[-1].lstrip("@")) for name in (one, other))
        return len(a) == len(b) > 1 and all(
            x == y or min(len(x), len(y)) >= 3 and (x.startswith(y) or y.startswith(x)) for x, y in zip(a, b))

    def may_be_same(self, one: str, other: str) -> bool:
        """Whether two owner names may mean one owner, whatever their order, length and extra words.

        Used only to leave a difference out: "the Harbour crew" and "crew-harbour".
        """
        idle = self.shared | {"the", "team", "squad", "crew", "group"}
        a, b = ([w for w in self._split(name.rsplit("/", 1)[-1].lstrip("@")) if w not in idle] for name in (one, other))
        shorter, longer = sorted((a, b), key=len)
        return bool(shorter) and all(any(
            x == y or min(len(x), len(y)) >= 3 and (x.startswith(y) or y.startswith(x)) for y in longer) for x in shorter)

    def is_owner_label(self, label: str) -> bool:
        """"Owner", or the word that the owners' names share, such as "Squad"."""
        singular = label[:-1] if label.endswith("s") else label
        return _OWNER_LABEL.fullmatch(label) is not None or singular in self.shared \
            or label in self._owner_words

    def fills(self, cells: list[str]) -> bool:
        """Whether a column plainly lists owners: most cells do, and no other names explain it."""
        texts = [" ".join(cell.split()) for cell in cells if cell.strip()]
        owners = [text for text in texts if self.key(text) in self.keys]
        others = [text for text in texts if sysmap.canonical(text) in self._other_names]
        return len(owners) >= 2 and len(owners) * 3 >= len(texts) * 2 and len(others) * 2 < len(texts)


@dataclass(frozen=True)
class _Name:
    start: int
    end: int
    service: int
    is_strong: bool         # certainly the name, not an ordinary word that happens to equal it


class _Names:
    """Finds service names in plain text, generously, so that "exactly one" is meant."""

    def __init__(self, nodes: dict[int, sqlite3.Row], group: dict[int, int]) -> None:
        self._services = {nodes[node_id]["norm"]: service for node_id, service in group.items()}
        patterns = ["[-_ ]".join(map(re.escape, norm.split("-")))
                    for norm in sorted(self._services, key=lambda n: (-len(n), n))]
        self._pattern = re.compile(
            rf"(?<![\w-])(?:{'|'.join(patterns)})(?![\w-])", re.IGNORECASE) if patterns else None

    def find(self, plain: str, start: int = 0, end: int | None = None) -> list[_Name]:
        if self._pattern is None:
            return []
        found = []
        for match in self._pattern.finditer(plain, start, len(plain) if end is None else end):
            norm = sysmap.canonical(match.group())
            strong = sysmap.is_distinctive(norm) or self._stands_alone(plain, match, start, end)
            found.append(_Name(match.start(), match.end(), self._services[norm], strong))
        return found

    def exactly(self, name: str) -> int | None:
        """The service with this name, if there is one."""
        return self._services.get(sysmap.canonical(name))

    def entitles(self, heading: str) -> bool:
        """Whether a heading is the title of a service: "name", "name: what", "What (name)"."""
        return any(
            not heading[:name.start].strip()
            and re.match(r"\s*(?:$|[:(]|[-\u2013\u2014] )", heading[name.end:]) is not None
            or heading[:name.start].rstrip().endswith("(") and heading[name.end:].strip() == ")"
            for name in self.find(heading))

    @staticmethod
    def _stands_alone(plain: str, match: re.Match[str], start: int, end: int | None) -> bool:
        """A plain word counts only as the whole text or part, or as "x service"."""
        before = plain[start:match.start()].rstrip()
        after = plain[match.end():end].lstrip(" ")
        ends = not after.strip() or after[0] in ":()" or re.match(r"[-\u2013\u2014] ", after)
        return (not before or before[-1] in ":(") and bool(ends) \
            or re.match(r"(?:service|app)\b", after) is not None

    def only(self, plain: str) -> tuple[int | None, bool]:
        """(the one service a text names, whether it names several)."""
        names = self.find(plain)
        services = {name.service for name in names}
        if len(services) != 1:
            return None, len(services) > 1
        return (names[0].service if any(name.is_strong for name in names) else None), False


# --------------------------------------------------------------------------- statements

@dataclass(frozen=True)
class _Place:
    """A passage of a document, with what the document says about itself."""

    root_id: int
    root: str
    path: str
    sha256: str
    start_line: int
    kind: str
    heading_path: str
    body_hash: str
    title_service: int | None
    origin: str | None


@dataclass(frozen=True)
class _Statement:
    """One value that a document states for a service."""

    check: str
    service: int
    attributed_by: str
    label: str
    raw: str
    start: int                          # offsets in the passage body
    end: int
    environments: frozenset[str] = frozenset()
    kind: str = ""                      # value: a key of _VALUE_LABELS, or "key"; else "prose"
    key: str = ""                       # value check: the configuration key that is named;
                                        # config_key: the line, which may give the key's value
    is_complete: bool = True            # dependencies: the text claims to list all of them;
                                        # endpoint: nothing beside it may deny the endpoint
    services: tuple[int, ...] = ()      # dependencies: the listed services
    reading: str = ""                   # the reading that recognised it (``readings.Reading.ident``), or ''
    reader: str = ""                    # who read the page
    doubt: str = ""                     # why no finding that rests on it is shown
    named: tuple[int, ...] = ()         # reader's list of calls: the other services its lines name
    unit: str = ""                      # value check: the unit that the label or column head gives
    context: str = ""                   # value check of a version: the line it stands on
    to_check: str = ""                  # why a difference from it is only a probable one (``relations``, ``shapes``)
    raw_count: int | None = None        # callers: a number that the page gives without names


@dataclass
class _Tally:
    """Counts for the result, and the statements that could not be decided."""

    skipped: Counter = field(default_factory=Counter)
    agree: Counter = field(default_factory=Counter)
    undecided: list[dict] = field(default_factory=list)
    #: For ``account``: by (root, path, first line of the passage), what was done there.
    notes: dict = field(default_factory=dict)
    known: "_Map | None" = None

    def noted(self, place: _Place) -> dict:
        return self.notes.setdefault((place.root_id, place.path, place.start_line), {"statements": [], "skips": []})

    def skip(self, reason: str, check: str, place: _Place, text: str, start: int) -> None:
        self.skipped[f"{check}: {reason}"] += 1
        if len(self.undecided) < MAX_UNDECIDED:
            self.undecided.append({
                "check": check, "root": place.root, "path": place.path,
                "line": place.start_line + text.count("\n", 0, start), "reason": reason})


class _PassageReader:
    """Reads the statements of one passage."""

    def __init__(self, known: _Map, place: _Place, text: str, tally: _Tally) -> None:
        self.known = known
        self.place = place
        self.text = text
        self.plain = _plain(text)
        self.tally = tally
        self.heading_environments = frozenset(compare.environments(place.heading_path))
        #: Cells and verbs that ``relations`` has read.
        self.taken: set[int] = set()

    def read(self) -> list[_Statement]:
        found = list(self._addresses())
        if self.place.kind == "table":
            found += self._table()
        elif self.place.kind in ("heading", "code"):
            found += self._endpoints(0, len(self.plain), self.place.title_service, "title")
        else:
            for start, end in self._sentences():
                found += self._assigned(start, end, self.place.title_service, "title") \
                    or self._labelled_line(start, end) or self._sentence(start, end)
        from kblayer import shapes
        found += relations.passage(self)
        return found + shapes.Extra(self).read(found)

    def column_head(self, position: int) -> str:
        """The head of the table column around a position, or '' outside a table."""
        if self.place.kind != "table":
            return ""
        begin = self.plain.rfind("\n", 0, position) + 1
        cells = _cells(begin, self.plain[begin:].partition("\n")[0])
        heads = _cells(0, self.plain.partition("\n")[0])
        index = next((i for i, (start, end) in enumerate(cells) if start <= position <= end), len(heads))
        return _words(self.plain[slice(*heads[index])]) if index < len(heads) else ""

    def _skip(self, reason: str, check: str, start: int) -> None:
        self.tally.skip(reason, check, self.place, self.text, start)
        self.tally.noted(self.place)["skips"].append((start, reason))

    def _statement(self, check: str, service: int, how: str, label: str, start: int, end: int,
                   environments: Iterable[str] = (), **extra) -> _Statement:
        """``start`` and ``end`` are trimmed to the visible text."""
        raw = self.plain[start:end]
        start += len(raw) - len(raw.lstrip())
        raw = raw.strip()
        return _Statement(check, service, how, label, raw, start, start + len(raw),
                          frozenset(environments) or self.heading_environments, **extra)

    def _addresses(self) -> Iterator[_Statement]:
        """``http://<service>:<port>`` states a port, wherever it stands."""
        services = {node["norm"]: self.known.group[node_id]
                    for node_id, node in self.known.nodes.items() if node["type"] == "service"}
        for match in _ADDRESS.finditer(self.plain):
            service = services.get(sysmap.canonical(match[1] or match[2]))
            if service is not None and match[3] not in ("80", "443"):
                yield self._statement("port", service, "address", "port", *match.span(3))

    def _assigned(self, start: int, end: int, service: int | None, how: str) -> list[_Statement]:
        """"`key` = value" where the key is one of the sources. Empty for anything else."""
        match = _ASSIGNMENT.match(self.text, start, end)
        if match is None:
            return []
        first = "1" if match["k1"] else "2"
        key = match["k" + first]
        tail = self.plain[match.end():end].partition("\n")[0]
        remark = re.split(r"[;.(]", tail, maxsplit=1)[0]
        if tail.strip() and tail.lstrip()[0] not in ";,.(" and not (
                tail.lstrip().startswith("in ") and compare.environments(remark)):
            return []
        if _NOT_PRESENT.search(self.plain, start, end) \
                or _OWN_MACHINE.search(self.place.heading_path.rsplit(" > ", 1)[-1]):
            return []                       # or a value for one's own machine
        named = self.known.names.exactly(re.split(r"[.:]", key)[0]) if re.search(r"[.:]", key) else None
        if named is not None:
            if how == "table row" and named != service:
                return []
            service, how = named, "key"
        held = key if service is None else self.known.held_key(key, service)
        holders = self.known.key_holders.get(held, ())
        if not holders or service is None and len(holders) != 1 \
                or service is not None and len(holders) > 1 and service not in holders:
            return []
        if len(holders) == 1:
            if service is not None and service not in holders:
                return []
            service, how = next(iter(holders)), "key"
        a, b = match.span("v" + first)
        return [self._statement("value", service, how, held, a, b, compare.environments(remark),
                                kind="key", key=held)]

    # ---- tables

    def _table(self) -> Iterator[_Statement]:
        lines = []
        offset = 0
        for line in self.plain.split("\n"):
            lines.append((offset, line))
            offset += len(line) + 1
        heads = _cells(*lines[0])
        header = [_words(self.plain[a:b]) for a, b in heads]
        rows = [cells for cells in (_cells(*line) for line in lines[2:]) if len(cells) > 1]
        units = [match["unit"] if (match := _HEAD_UNIT.search(self.plain[a:b])) else "" for a, b in heads]
        yield from self._split_endpoints(header, rows)
        sides = self._call_sides(header)
        if not sides:
            yield from relations.table(self, header, rows)
        if sides:
            for cells in rows:
                yield from self._call_row(header, units, cells, *sides)
            return
        turned = self._services_of_columns(heads)
        if turned:
            for cells in rows:
                yield from self._turned_row(turned, cells)
            return
        service_column = next(
            (i for i, name in enumerate(header) if _SERVICE_HEADER.fullmatch(name)), 0)
        begins = [i for i, name in enumerate(header) if name == header[0] and _SERVICE_HEADER.fullmatch(name)]
        if len(begins) > 1:
            # "Service | Version | Service | Version": tables side by side, each with rows of its own.
            for a, b in zip(begins, [*begins[1:], len(header)]):
                parts = [cells[a:b] for cells in rows if len(cells) > a + 1]
                owners = self._owner_columns(header[a:b], parts, 0)
                for cells in parts:
                    yield from self._row(header[a:b], cells, 0, owners, units[a:b])
            return
        owners = self._owner_columns(header, rows, service_column)
        above: int | None = None
        for cells in rows:
            column = service_column if service_column < len(cells) else 0
            if not self.plain[slice(*cells[column])].strip() and above is not None:
                # An empty cell under a service continues the row above.
                for start, end in cells:
                    yield from self._endpoints(start, end, above, "table row")
                continue
            names = self.known.names.find(self.plain, *cells[column])
            services = {name.service for name in names}
            clear = _leftover(self.plain[slice(*cells[column])], cells[column][0], names) == ""
            above = next(iter(services)) if len(services) == 1 and clear else None
            yield from self._row(header, cells, service_column, owners, units)

    def _one_service(self, start: int, end: int) -> int | None:
        """The service of a cell that holds one certain service name and nothing else."""
        names = self.known.names.find(self.plain, start, end)
        services = {name.service for name in names}
        if len(services) != 1 or _leftover(self.plain[start:end], start, names) \
                or not any(name.is_strong for name in names):
            return None
        return services.pop()

    def _split_endpoints(self, header: list[str], rows: list[list[tuple[int, int]]]) -> Iterator[_Statement]:
        """"| Service | Method | Path |": an empty service cell means the service above."""
        method = next((i for i, name in enumerate(header) if _METHOD_HEAD.fullmatch(name)), None)
        path = next((i for i, name in enumerate(header) if _PATH_HEAD.fullmatch(name)), None)
        if method is None or path is None:
            return
        column = next((i for i, name in enumerate(header) if _SERVICE_HEADER.fullmatch(name)), None)
        above: int | None = None
        for cells in rows:
            if len(cells) <= max(method, path, column or 0):
                continue
            service, how = self.place.title_service, "title"
            if column is not None:
                if self.plain[slice(*cells[column])].strip():
                    above = self._one_service(*cells[column])
                service, how = above, "table row"
            verb = self.plain[slice(*cells[method])].strip()
            written = self.plain[slice(*cells[path])]
            target = written.strip()
            if service is None or not re.fullmatch(r"GET|POST|PUT|PATCH|DELETE|HEAD", verb) \
                    or not re.fullmatch(r"/\S+", target):
                continue
            begin = cells[path][0] + len(written) - len(written.lstrip())
            line = self.plain[self.plain.rfind("\n", 0, begin) + 1:].partition("\n")[0]
            yield _Statement("endpoint", service, how, "endpoint", f"{verb} {target}", begin, begin + len(target),
                             self.heading_environments, is_complete=not _denies(line, verb, target))

    @staticmethod
    def _call_sides(header: list[str]) -> tuple[int, int] | None:
        """The columns of caller and callee, when another column says whose value it holds."""
        caller = next((i for i, name in enumerate(header) if _CALLER_HEAD.fullmatch(name)), None)
        callee = next((i for i, name in enumerate(header) if _CALLEE_HEAD.fullmatch(name)), None)
        if caller is None or callee is None or caller > callee \
                or not any(_SIDE_LABEL.fullmatch(name) for name in header):
            return None
        return caller, callee

    def _call_row(self, header: list[str], units: list[str], cells: list[tuple[int, int]],
                  caller: int, callee: int) -> Iterator[_Statement]:
        """"| caller | its limit | callee | its limit |". A column that names no side states nothing."""
        for index, cell in enumerate(cells[:len(header)]):
            match = _SIDE_LABEL.fullmatch(header[index])
            if match is None or index in (caller, callee) or len(cells) <= callee:
                continue
            side = match["side"] or ("callee" if index > callee else "caller" if index > caller else "")
            service = self._one_service(*cells[{"caller": caller, "callee": callee}[side]]) if side else None
            if service is None:
                continue
            rest = match["rest"]
            if rest == "limit" and _single_atom(self.plain[slice(*cell)], ("duration",)):
                rest = "timeout"
            if rest == "limit" and units[index].lower() in _DURATION_UNITS:
                rest = "timeout"
            if _value_kind(rest):
                yield from self._cell(rest, *cell, service, "table row", (), units[index])

    def _services_of_columns(self, heads: list[tuple[int, int]]) -> dict[int, int]:
        """Column -> service for a turned table, where every head but the first is a service."""
        found = {}
        for index, (start, end) in enumerate(heads[1:], start=1):
            names = self.known.names.find(self.plain, start, end)
            services = {name.service for name in names}
            if len(services) != 1 or _leftover(self.plain[start:end], start, names):
                return {}
            found[index] = services.pop()
        return found if len(found) >= 2 else {}

    def _turned_row(self, services: dict[int, int],
                    cells: list[tuple[int, int]]) -> Iterator[_Statement]:
        label = self.plain[slice(*cells[0])]
        for index, cell in enumerate(cells):
            if index in services:
                yield from self._cell(label, *cell, services[index], "table row", ())

    def _owner_columns(self, header: list[str], rows: list[list[tuple[int, int]]],
                       service_column: int) -> set[int]:
        """Columns that give the owner (see the module text)."""
        teams = self.known.teams
        labelled = {i for i, name in enumerate(header) if teams.is_owner_label(name)}
        if labelled:
            return labelled
        filled = set()
        for index, name in enumerate(header):
            known = _check_of(_split_label(name)[0]) or _TO_CALL.search(name)
            if index == service_column or known:
                continue
            if teams.fills([self.plain[slice(*row[index])] for row in rows if index < len(row)]):
                filled.add(index)
        return filled if len(filled) == 1 else set()

    def _row(self, header: list[str], cells: list[tuple[int, int]], service_column: int,
             owners: set[int], units: list[str]) -> Iterator[_Statement]:
        units = units + [""] * (len(cells) - len(units))
        column = service_column if service_column < len(cells) else 0
        names = self.known.names.find(self.plain, *cells[column])
        services = sorted({name.service for name in names})
        labels = header + [""] * (len(cells) - len(header))
        if not services:
            if _SERVICE_HEADER.fullmatch(labels[column]):
                return                          # a table of services; this row names none we know
            # A "label | value | value" row about the page's service.
            label = self.plain[slice(*cells[0])]
            yield from self._endpoints(*cells[0], self.place.title_service, "title")
            yield from self._unknown_keys(*cells[0], self.place.title_service, "title")
            for index in range(1, len(cells)):
                yield from self._unknown_keys(*cells[index], self.place.title_service, "title")
                environments = compare.environments(labels[index])
                if not _DEFAULT_LABEL.search(labels[index]):
                    assigned = self._assigned(*cells[index], self.place.title_service, "title")
                    yield from assigned or self._cell(label, *cells[index], self.place.title_service, "title",
                                                      environments, units[index])
            return
        yield from self._owner_of_row(labels, cells, column, services, owners)
        text = self.plain[slice(*cells[column])]
        leftover = _leftover(text, cells[column][0], names)
        if len(services) > 1 or leftover or not any(name.is_strong for name in names):
            self._skip_row(labels, cells, column)
            return
        on_other_page = self.place.title_service not in (None, services[0])
        if not on_other_page:
            yield from self._row_values(labels, cells, column, services[0])
            for index, cell in enumerate(cells):
                if index != column:
                    yield from self._unknown_keys(*cell, services[0], "table row")
        for index, cell in enumerate(cells):
            if index == column or index in owners or cell[0] in self.taken:
                continue
            if on_other_page and _kind_of(_split_label(labels[index])[0], units[index]):
                # On the page of a caller, "timeout" may be the caller's for this neighbour.
                self._skip("the row is about another service than the title", "value", cell[0])
            else:
                assigned = [] if on_other_page else self._assigned(*cell, services[0], "table row")
                yield from assigned or self._cell(labels[index], *cell, services[0], "table row", (), units[index])

    def _skip_row(self, labels: list[str], cells: list[tuple[int, int]], column: int) -> None:
        for index, label in enumerate(labels[:len(cells)]):
            check = _check_of(_split_label(label)[0])
            if index != column and check and check != "owner" and cells[index][0] not in self.taken:
                self._skip("the row does not name exactly one service", check, cells[index][0])

    def _owner_of_row(self, labels: list[str], cells: list[tuple[int, int]], column: int,
                      services: list[int], owners: set[int]) -> Iterator[_Statement]:
        """A row may give one team for several services; that is still a clear statement."""
        for index, cell in enumerate(cells):
            if index != column and index in owners:
                from kblayer import shapes
                to_check = shapes.CALL if labels[index] == "contact" else ""
                for service in services:
                    yield self._statement("owner", service, "table row", labels[index] or "owner", *cell,
                                          to_check=to_check)

    def _row_values(self, labels: list[str], cells: list[tuple[int, int]], column: int,
                    service: int) -> Iterator[_Statement]:
        """Cells under "Production" or "Staging": what they hold follows from the rest.

        It is the one configuration key that the row names, or the one kind of value that the
        heading names ("Time limits") when the cell is a duration.
        """
        keys = {fact.key for fact in self.known.values[service]}
        named = {word for a, b in cells for word in re.findall(r"[\w.-]+", self.plain[a:b])} & keys
        about_time = _is_about_time(self.place.heading_path.rsplit(" > ", 1)[-1])
        if len(named) != 1 and not (about_time and not named):
            return
        for index, cell in enumerate(cells):
            label, environments = _split_label(labels[index])
            if index == column or not environments or label:
                continue
            if named:
                yield self._statement("value", service, "table row", labels[index], *cell,
                                      environments, kind="key", key=next(iter(named)))
            elif _single_atom(self.plain[slice(*cell)], ("duration",)):
                yield self._statement("value", service, "table row", f"{labels[index]} timeout",
                                      *cell, environments, kind="timeout")

    # ---- labelled values

    def _cell(self, label: str, start: int, end: int, service: int | None, how: str,
              environments: Iterable[str], unit: str = "") -> Iterator[_Statement]:
        """A value with a label: a table cell, or the rest of a ``Label: value`` line."""
        if start in self.taken or start + len(self.plain[start:end]) - len(self.plain[start:end].lstrip()) in self.taken:
            return
        name, stated = _split_label(label)
        if not unit and (match := _HEAD_UNIT.search(label)):
            unit = match["unit"]
        if name.endswith("s") and self.known.teams.is_owner_label(name[:-1]):
            name = name[:-1]
        environments = set(environments) | stated
        if not self.plain[start:end].strip():
            return
        named = {word for word in re.findall(r"[\w.-]+", label) if word in self.known.key_holders}
        key = next(iter(named)) if len(named) == 1 else ""
        if key and (key == label.strip() or _check_of(name) == "value"):
            yield from self._key_value(key, start, end, service, how, environments)
            return
        if relations.is_relation_label(name):
            yield from relations.cell(self, name, start, end, service, how, environments)
            return
        if _OTHER_RELATION.search(name):
            if self.known.names.find(self.plain, start, end):
                self._skip("another relation (not allowed, or called by)", "dependencies", start)
            return
        check = "owner" if self.known.teams.is_owner_label(name) else \
            _check_of(name) or ("value" if _kind_of(name, unit) else None)
        if check is None:
            yield from self._endpoints(start, end, service, how)
            return
        if service is None:
            self._skip("no single service", check, start)
        elif check == "dependencies":
            yield from self._dependency_list(name, start, end, service, how)
        elif check == "port":
            for match in re.finditer(r"(?<![\w.:])\d{2,5}(?![\w.:])", self.plain[start:end]):
                yield self._statement("port", service, how, name, start + match.start(),
                                      start + match.end(), environments)
        else:
            kind = _kind_of(name, unit) if check == "value" else ""
            held = self._key_beside(start, end, service, kind)
            if held:
                yield from self._key_value(held, start, end, service, how, environments)
                return
            line = self.plain[self.plain.rfind("\n", 0, start) + 1:].partition("\n")[0]
            context = line if kind == "version" else ""
            from kblayer import shapes
            for a, b, stated in shapes.split_by_head(self.plain, start, end, label) \
                    or self._by_environment(start, end, environments, check):
                yield self._statement(check, service, how, name, a, b, stated, kind=kind, unit=unit,
                                      context=context)

    def _key_beside(self, start: int, end: int, service: int, kind: str) -> str:
        """The key of the service that a value names in brackets: "24 s (`saveTimeoutSeconds`)"."""
        pattern = _VALUE_KEYS.get(kind)
        if pattern is None:
            return ""
        named = {word for found in re.findall(r"\(\s*([A-Za-z][\w.:-]*\w)\s*\)", self.plain[start:end])
                 if (word := self.known.held_key(found, service))
                 and service in self.known.key_holders.get(word, ()) and pattern.search(sysmap.key_words(word))}
        return named.pop() if len(named) == 1 else ""

    def _by_environment(self, start: int, end: int, environments: set[str],
                        check: str = "value") -> Iterator[tuple[int, int, set[str]]]:
        """The parts of "30 s production, 90 s staging", each with its environment."""
        text = self.plain[start:end]
        if check != "value" or not compare.environments(text):
            yield start, end, environments
            return
        position = 0
        for match in [*re.finditer(r"[;()]|,(?!\d{3}\b)|\s/\s|\band\b|<br\s*/?>|$", text)]:
            part = text[position:match.start()]
            found = compare.environments(part)
            if re.search(r"\d|\bnone\b", part) and len(found) <= 1:
                yield start + position, start + match.start(), found or environments
            position = match.end()

    def _unknown_keys(self, start: int, end: int, service: int | None,
                      how: str) -> Iterator[_Statement]:
        """Configuration keys that no captured manifest or program holds."""
        if service is None:
            return
        for match in _CONFIG_KEY.finditer(self.plain, start, end):
            if match.group() not in self.known.key_holders and not self.known.in_sources(match.group()):
                line = self.plain[self.plain.rfind("\n", 0, match.start()) + 1:]
                yield self._statement("config_key", service, how, "configuration key", *match.span(),
                                      key=line.partition("\n")[0])

        if not self.known.has_read_settings:
            return
        for match in _LOWER_KEY.finditer(self.text, start, end):
            key = match[1]
            if len(_key_parts(key)) < 3 or key == key.upper():
                continue
            if key not in self.known.key_holders and not self.known.is_written(_last_part(key)):
                line = self.plain[self.plain.rfind("\n", 0, match.start()) + 1:]
                yield self._statement("config_key", service, how, "configuration key", *match.span(1),
                                      key=line.partition("\n")[0])

    def _dependency_list(self, label: str, start: int, end: int, service: int,
                         how: str) -> Iterator[_Statement]:
        if _FORBIDDEN_HEADING.search(self.place.heading_path):
            self._skip("under a heading about what is not allowed", "dependencies", start)
            return
        listed = self.known.names.find(self.plain, start, end)
        other = max((match.start() for match in _AFTER_LIST.finditer(self.plain, start, end)), default=0)
        if listed and other:
            for match in re.compile(r"[.;](?=\s)").finditer(self.plain, listed[0].end, other):
                end = match.start()             # "... and osmund. It must not call thornby."
                break
        text = self.plain[start:end]
        names = self.known.names.find(self.plain, start, end)
        leftover = _leftover(text, start, names)
        says_none = re.fullmatch(r"none|nothing|nobody|no one|no other services?|none of (?:our|these|them)|-|\u2013|\u2014", leftover)
        if not names and not says_none:
            self._skip("the list names no known service", "dependencies", start)
            return
        yield self._statement(
            "dependencies", service, how, label, start, end,
            is_complete=not leftover or bool(says_none),
            services=tuple(dict.fromkeys(name.service for name in names)))

    def _key_value(self, key: str, start: int, end: int, service: int | None, how: str,
                   environments: set[str]) -> Iterator[_Statement]:
        holders = self.known.key_holders[key]
        if len(holders) == 1:
            service, how = next(iter(holders)), "key"
        if service is None:
            self._skip("no single service", "value", start)
        elif not self.known.names.find(self.plain, start, end):     # an address is a port check
            for a, b, stated in self._by_environment(start, end, environments):
                b = a + len(_KEY_REMARK.sub("", self.plain[a:b]).rstrip())         # "(`theKey`)."
                yield self._statement("value", service, how, key, a, b, stated, kind="key", key=key)

    def _endpoints(self, start: int, end: int, service: int | None,
                   how: str) -> Iterator[_Statement]:
        for match in sysmap.PATH_TOKEN.finditer(self.plain, start, end):
            if match[1] is None:
                continue
            stop = match.start(2) + len(match[2].rstrip(".:"))
            subject, by = service, how
            if subject is None:
                subject, by = self._service_of_path(match[1], self.plain[match.start(2):stop]), "path"
            if subject is None:
                self._skip("no single service", "endpoint", match.start(1))
                continue
            line = self.plain[self.plain.rfind("\n", 0, start) + 1:max(end, stop)]
            line += self.plain[max(end, stop):].partition("\n")[0]
            yield self._statement("endpoint", subject, by, "endpoint", match.start(1), stop,
                                  is_complete=not _denies(line, match[1], self.plain[match.start(2):stop]))

    def _service_of_path(self, method: str, path: str) -> int | None:
        """The one service whose description covers the collection that a path belongs to."""
        wanted = sysmap.endpoint_norm(method, path)
        found = {service for service, facts in self.known.endpoints.items()
                 if any(_same_resource(wanted, fact.norm) for fact in facts)}
        return found.pop() if len(found) == 1 else None

    # ---- prose

    def _sentences(self) -> Iterator[tuple[int, int]]:
        start = 0
        # Searched in the text with its marks: a sentence may begin with a name in backticks.
        for match in _SENTENCE_BREAK.finditer(self.text):
            if re.search(r"\b(?:e\.g|i\.e|etc|vs|approx|no|nr)\.$", self.text[start:match.start()], re.I) \
                    and self.text[match.end():match.end() + 1] == "`" and match.start() - start > 4:
                continue
            yield start, match.start()
            start = match.end()
        yield start, len(self.plain)

    def _labelled_line(self, start: int, end: int) -> list[_Statement]:
        """``- **Owner:** team-a``. Empty when the label is not one of the known ones.

        One line may hold several, as in ``Owner: team-a \u00b7 Port: 8080``.
        """
        parts = [match.start() for match in re.finditer(
            r"[\u00b7\u2022|](?=\s*[A-Za-z][\w ()/-]{1,40}?\s*:\s)", self.plain[start:end])]
        if parts:
            edges = [start, *(start + part for part in parts), end]
            return [found for a, b in zip(edges, edges[1:])
                    for found in self._labelled_line(a + (a != start), b)]
        match = _LABEL_LINE.match(self.plain, start, end)
        if match is None or "\n" in self.plain[match.end():end].strip():
            return []
        label = match[1]
        name = _split_label(label)[0]
        listed = self._listed_service(match)
        if listed is not None:
            heading = self.place.heading_path.rsplit(" > ", 1)[-1]
            return list(self._cell(heading, match.end(), end, listed, "list item",
                                   compare.environments(label)))
        if not (_check_of(name) or _OTHER_RELATION.search(name) or relations.is_relation_label(name) or label in self.known.key_holders
                or self.known.teams.is_owner_label(name)):
            return []
        return list(self._cell(label, match.end(), end, self.place.title_service, "title", ()))

    def _listed_service(self, match: re.Match[str]) -> int | None:
        """The service of "- name: value" below a heading that says what is listed ("Ports")."""
        names = self.known.names.find(self.plain, *match.span(1))
        services = {name.service for name in names}
        heading = _split_label(self.place.heading_path.rsplit(" > ", 1)[-1])[0]
        singular = heading[:-1] if heading.endswith("s") else heading
        is_label = _check_of(heading) or self.known.teams.is_owner_label(singular)
        if len(services) != 1 or not is_label or _leftover(match[1], match.start(1), names):
            return None
        return services.pop()

    def _subject(self, start: int, end: int) -> tuple[int | None, str, str]:
        """(service, how, why not) for a sentence."""
        names = self.known.names.find(self.plain, start, end)
        services = {name.service for name in names}
        page = self.place.title_service
        if not services:
            return page, "title", "no single service"
        if len(services) > 1:
            return None, "", "the sentence names several services"
        service = next(iter(services))
        if page is not None and service != page:
            return None, "", "the sentence names another service than the title"
        if page is None and not any(name.is_strong for name in names):
            return None, "", "the service name may be an ordinary word"
        return service, "sentence", ""

    def _sentence(self, start: int, end: int) -> Iterator[_Statement]:
        sentence = self.plain[start:end]
        yield from relations.sentence(self, start, end)
        yield from relations.checks(self, start, end)
        if _NOT_PRESENT.search(sentence):
            for check, _, at, _ in self._wordings(start, end):
                self._skip("not about the present state", check, at)
            return
        service, how, why_not = self._subject(start, end)
        yield from self._endpoints(start, end, service, how)
        yield from self._called_services(start, end)
        yield from self._unknown_keys(start, end, service, how)
        environments = compare.environments(sentence)
        named = _SET_BY.search(self.plain, start, end)
        if named and named[1] in self.known.key_holders and re.search(r"\d", self.plain[start:named.start()]):
            yield from self._key_value(named[1], start, named.start(), service, how, set())
            return
        for check, kind, at, stop in self._wordings(start, end):
            if service is None:
                self._skip(why_not, check, at)
            else:
                # "requests_per_minute" says the time unit that the number itself lacks.
                yield self._statement(check, service, how, kind or check, at, stop, environments,
                                      kind="rate" if kind.startswith("requests_per_") else kind)

    def _wordings(self, start: int, end: int) -> Iterator[tuple[str, str, int, int]]:
        """(check, kind, start, end) of the values stated in one of the fixed wordings."""
        for match in _LISTEN_PORT.finditer(self.plain, start, end):
            yield "port", "", *match.span(1)
        for match in _OWNED_BY.finditer(self.plain, start, end):
            team = self.known.teams.at(self.plain, _skip_blanks(self.plain, match.end()), end)
            if team:
                yield "owner", "", *team.span()
        for match in _NO_RETRY.finditer(self.plain, start, end):
            if not self._is_advice(start, match):
                yield "value", "retries", *match.span()
        for pattern, kind in ((_RETRY_COUNT, "retries"), (_REPLICA_COUNT, "replicas"),
                              (_TIMEOUT_VALUE, "timeout"), (_RATE_VALUE, "requests_per_"),
                              (_MEMORY_VALUE, "memory_limit"), (_BODY_VALUE, "max_body"),
                              (_VERSION_VALUE, "version")):
            for match in pattern.finditer(self.plain, start, end):
                found = match.groupdict()
                group = next(name for name in ("n", "m", "o") if found.get(name))
                yield "value", kind + (found.get("p") or "").lower(), *match.span(group)

    def _is_advice(self, start: int, match: re.Match[str]) -> bool:
        """Whether "do not retry" tells a person what to do, or the sentence is about who calls."""
        before = self.plain[start:match.start()].rstrip()
        if _OTHER_RETRIER.search(before):
            return True
        words = " ".join(match.group().lower().split())
        if not (words.startswith("do not") or words == "never retry"):
            return False
        if re.search(r"\b(?:we|they|services)$", before, re.I):
            return False
        return not any(name.end >= start + len(before) for name in self.known.names.find(self.plain, start, match.start()))

    def _called_services(self, start: int, end: int) -> Iterator[_Statement]:
        """"<service> calls a, b and c". Prose need not be complete, so only extras count."""
        for verb in _CALLS_VERB.finditer(self.plain, start, end):
            if verb.start() in self.taken:
                continue
            before = self.known.names.find(self.plain, start, verb.start())
            listed = self._run_of_names(verb.end(), end)
            if not listed:
                continue
            if _NEGATED_VERB.search(self.plain[start:verb.start()]) \
                    or _FORBIDDEN_HEADING.search(self.place.heading_path):
                self._skip("another relation (not allowed, or called by)", "dependencies",
                           verb.start())
                continue
            subject, how = self.place.title_service, "title"
            if before:
                adjacent = not self.plain[before[-1].end:verb.start()].strip()
                subject = before[0].service if len(before) == 1 and adjacent else None
                how = "sentence"
            if subject is None:
                self._skip("no single service", "dependencies", verb.start())
                continue
            yield self._statement(
                "dependencies", subject, how, "calls", listed[0].start, listed[-1].end,
                kind="prose", is_complete=False,
                services=tuple(dict.fromkeys(n.service for n in listed)))

    def _run_of_names(self, start: int, end: int) -> list[_Name]:
        """Service names that directly follow each other, separated by commas and "and"."""
        run: list[_Name] = []
        position = start
        for name in self.known.names.find(self.plain, start, end):
            between = self.plain[position:name.start]
            if not re.fullmatch(r"[\s,]*(?:and\s+)?" if run else r"\s*", between):
                break
            run.append(name)
            position = name.end
        return run


def _denies(line: str, method: str, path: str) -> bool:
    """Whether the words beside an endpoint may say that it does not exist.

    "There is no DELETE" beside a POST denies another call, so it is not counted. Words in quotation
    marks are the name of something and deny nothing.
    """
    def other_call(match: re.Match[str]) -> str:
        same_path = match[2] is None or match[2].rstrip(".:") == path
        return match.group() if match[1] == method and same_path else " "

    line = re.sub(r"\"[^\"\n]*\"|\u201c[^\u201d\n]*\u201d", " ", line)      # a button called "Not now"
    return _DENIED.search(_DENIED_CALL.sub(other_call, line)) is not None


def _skip_blanks(text: str, position: int) -> int:
    while position < len(text) and text[position].isspace():
        position += 1
    return position


def _cells(offset: int, line: str) -> list[tuple[int, int]]:
    """(start, end) of each cell of a table row. An escaped bar does not end a cell."""
    bars = [match.start() for match in re.finditer(r"(?<!\\)\|", line)]
    stripped = line.strip()
    if not bars:
        return []
    if not stripped.startswith("|"):
        bars.insert(0, -1)
    if not stripped.endswith("|") or len(bars) == 1:
        bars.append(len(line))
    return [(offset + a + 1, offset + b) for a, b in zip(bars, bars[1:])]


def _leftover(text: str, offset: int, names: list[_Name]) -> str:
    """What a cell says besides service names and list punctuation."""
    for name in names:
        a, b = name.start - offset, name.end - offset
        text = text[:a] + " " * (b - a) + text[b:]
    text = re.sub(r"\([^)]*\)|<br\s*/?>|\b(?:and|the|service|services)\b|[,;/&.]", " ", text)
    return " ".join(text.lower().split())


def _value_kind(label: str) -> str:
    """The kind of value a label names. Every word of the label must be accounted for."""
    text = re.sub(r"\b(?:time[ -](?:out|limit|budget)s?|max(?:imum)? wait(?:ing)?(?: time)?|patience"
                  r"|gives up after)\b", "timeout", label)
    text = re.sub(r"\b(timeout|deadline|version|release)s\b", r"\1", text)
    text = re.sub(r"\b(\w+) (?=\1\b)", "", text)
    for kind, (names, beside) in _VALUE_WORDS.items():
        named = [name for name in names if re.search(rf"\b{name}\b", text)]
        words = set(text.split())
        if named and words <= beside | {word for name in named for word in name.split()}:
            return kind
    return ""


def _kind_of(name: str, unit: str) -> str:
    """``_value_kind``, and "Rate (per minute)", whose unit says what kind of rate it is."""
    period = unit.lower().startswith(("per ", "rp"))
    return _value_kind(name) or ("rate" if period and name in ("rate", "limit", "request rate", "throttle") else "")


def _is_about_time(heading: str) -> bool:
    """Whether a heading such as "Time limits and retries" announces timeouts."""
    return re.search(r"\b(?:time[ -]?outs?|time limits?|deadlines?)\b", heading, re.I) is not None


def _check_of(label: str) -> str | None:
    """The check a label belongs to. The whole label must be known."""
    for check, pattern in (("owner", _OWNER_LABEL), ("port", _PORT_LABEL),
                           ("dependencies", _CALLS_LABEL)):
        if pattern.fullmatch(label):
            return check
    return "value" if _value_kind(label) else None


# --------------------------------------------------------------------------- judging

@dataclass(frozen=True)
class _Difference:
    """A statement that the map contradicts."""

    here: str                   # shown text of the document's side
    fact: _Fact                 # the map's side
    there: str                  # shown text of the map's side
    type: str
    norm_here: str = ""
    norm_there: str = ""
    unit: str = ""
    hidden_because: str = ""
    to_check: str = ""          # why the difference is probable and not certain


class _Judge:
    """Compares statements with the map. Returns None for agreement, a text when undecided."""

    def __init__(self, known: _Map) -> None:
        self.known = known

    def judge(self, statement: _Statement,
              siblings: list[_Statement]) -> list[_Difference] | str | None:
        if statement.check == "owner":
            return self._owner(statement, siblings)
        if statement.check == "endpoint":
            return self._endpoint(statement, siblings)
        if statement.check == "port":
            return self._port(statement)
        if statement.check == "dependencies":
            return self._dependencies(statement)
        if statement.check == "config_key":
            return self._config_key(statement, siblings)
        return self._value(statement)

    def _owner(self, statement: _Statement,
               siblings: list[_Statement]) -> list[_Difference] | str | None:
        owners = self.known.owners[statement.service]
        if not owners:
            return "the map knows no owner"
        from kblayer import shapes
        roster, doubt = self.known.roster, ""
        stated = self.known.teams.find(statement.raw) or [
            match.group() for match in roster.find(_plain(statement.raw), bare_in_any_case=True)]
        if statement.reading:
            # The reader said that this is an owner, so a name that no source holds any more counts too.
            stated = stated or [statement.raw]
            if any(self.known.teams.may_be_same(team, fact.text) for team in stated for fact in _judged_by(owners)):
                return None
        if statement.label == "contact" and statement.raw.startswith("#"):
            stated = self.known.teams.find(statement.raw)          # a channel is not an owner
        if not stated:
            if statement.label == "contact" or not shapes.is_team_form(statement.raw):
                return "no recognisable team name"
            stated, doubt = [statement.raw], shapes.UNKNOWN_TEAM
        if shapes.same_team(roster, stated, _judged_by(owners)):
            return None
        if {self.known.teams.key(team) for team in stated} & {
                fact.norm for fact in _judged_by(owners)}:
            return None
        if any(fact.origin == "proposed" for fact in owners):
            if any(self.known.teams.abbreviates(team, fact.text) for team in stated for fact in _judged_by(owners)):
                return None
            owners = self._one_name_each(owners)
        here = stated[0].rsplit("/", 1)[-1]
        shares_row = any(other.check == "owner" and other.start == statement.start
                         and other.service != statement.service for other in siblings)
        if shares_row:
            here += f" for {self.known.nodes[statement.service]['name']}"
        owners, hidden = _weigh(owners)
        there = ", ".join(dict.fromkeys(fact.text for fact in owners))
        if owners[0].origin:
            return [_Difference(here, owners[0], there, "owner", self.known.teams.key(stated[0]),
                                owners[0].norm, "", hidden)]
        names = [self.known.nodes[fact.node_id]["name"] for fact in owners if not fact.origin]
        if all(name.startswith("@") and "/" not in name for name in names):
            hidden = "CODEOWNERS names people, the document a team"
        elif any((f.root_id, f.path, f.line) in self.known.catch_all
                 and f.root_id not in self.known.single_service_roots for f in owners):
            hidden = "only the catch-all line of CODEOWNERS covers the service"
        return [_Difference(here, owners[0], there, "owner", self.known.teams.key(stated[0]),
                            owners[0].norm, "", hidden or doubt)]

    def _one_name_each(self, owners: list[_Fact]) -> list[_Fact]:
        """Owners with one norm for a name that different files write in different lengths."""
        found: list[_Fact] = []
        for fact in owners:
            same = next((one for one in found if self.known.teams.abbreviates(one.text, fact.text)), None)
            found.append(replace(fact, text=same.text, norm=same.norm) if same else fact)
        return found

    def _config_key(self, statement: _Statement,
                    siblings: list[_Statement]) -> list[_Difference] | str | None:
        """A key that exists nowhere, while the service has one that differs in a single word.

        "SMTP_READ_LIMIT" beside "SMTP_SEND_LIMIT" may simply be another key. It is taken for
        the old name only when the text gives it the value that the present key has.
        """
        if not _CONFIG_KEY.fullmatch(statement.raw):
            return self._lower_case_key(statement)
        words = statement.raw.split("_")
        stated = {other.raw for other in siblings if other.check == "config_key"}
        facts = {fact.key: fact for fact in reversed(self.known.values[statement.service])}
        close = [fact for key, fact in sorted(facts.items())
                 if len(key.split("_")) == len(words) >= 3
                 and sum(a != b for a, b in zip(key.split("_"), words)) == 1]
        if not close:
            from kblayer import shapes
            found, same = shapes.renamed_setting(self.known, statement)
            if found is None:
                return "no captured file holds the key, and none is close to it"
            unsure = _NOT_PRESENT.search(statement.key) or _DENIED.search(statement.key)
            return [_Difference(statement.raw, found, found.key, "identifier", statement.raw, found.key, "",
                                shapes.UNSURE_TIME if unsure else "" if same else shapes.OTHER_NAME)]
        hidden = ""
        if len(close) > 1:
            hidden = "several configuration keys are close"
        elif any(key != statement.raw and len(key.split("_")) == len(words)
                 and sum(a != b for a, b in zip(key.split("_"), close[0].key.split("_"))) == 1
                 for key in stated):
            hidden = "several unknown keys are close to the same one"
        elif close[0].key.split("_")[-1] != words[-1] or not any(
                self._states_value(statement.key, fact)
                for fact in self.known.values[statement.service] if fact.key == close[0].key):
            hidden = "it may be another key: the text does not give it the same value"
        if hidden.startswith("it may be another key") and not any(
                atom.type in ("duration", "size", "number") for atom in atoms.extract(statement.key)):
            from kblayer import shapes
            found, same = shapes.renamed_setting(self.known, statement)
            if same and found.key == close[0].key:
                hidden = ""             # the line gives no value that could belong to another setting
        return [_Difference(statement.raw, close[0], close[0].key, "identifier", statement.raw,
                            close[0].key, "", hidden)]

    def _lower_case_key(self, statement: _Statement) -> list[_Difference] | str | None:
        """The same for a key such as ``desk.retryWaitMs``, known only through readings of the settings.

        It is the old name when the text gives it the present key's value, or when both keys name
        the same kind of value ("timeout") and the service has a single key of that kind: then no
        other key of the service can be meant.
        """
        words = _key_parts(statement.raw)
        facts = {tuple(_key_parts(fact.key)): fact for fact in reversed(self.known.values[statement.service])}
        close = [fact for parts, fact in sorted(facts.items())
                 if len(parts) == len(words) >= 3 and sum(a != b for a, b in zip(parts, words)) == 1]
        if not close:
            return "no captured file holds the key, and none is close to it"
        found, hidden = close[0], ""
        kind = generic.classify("_".join(words))
        of_kind = [parts for parts in facts if generic.classify("_".join(parts)) == kind]
        same = [fact for fact in self.known.values[statement.service] if _key_parts(fact.key) == _key_parts(found.key)]
        if len(close) > 1:
            hidden = "several configuration keys are close"
        elif _key_parts(found.key)[-1] != words[-1] or not (
                kind and len(of_kind) == 1 or any(self._states_value(statement.key, fact) for fact in same)):
            hidden = "it may be another key: neither its value nor its kind shows that it is the same"
        return [_Difference(statement.raw, found, found.key, "identifier", statement.raw, found.key, "", hidden)]

    @staticmethod
    def _states_value(line: str, fact: _Fact) -> bool:
        """Whether a line gives a value that is telling enough and equal to the map's."""
        if fact.origin == "proposed" and re.fullmatch(r"\d{2,}", fact.text) \
                and re.search(rf"(?<![\w.,]){fact.text}(?![\w.,]*\d)", line):
            return True                 # a table gives the unit elsewhere; the old and new key share it
        held = _fact_atom("key", fact)
        if held is None or held.type == "number" and int(held.norm) < 10:
            return False
        return any(_same_value(atom, held) for atom in atoms.extract(line))

    def _endpoint(self, statement: _Statement,
                  siblings: list[_Statement]) -> list[_Difference] | str | None:
        method, path = statement.raw.split(None, 1)
        wanted = sysmap.endpoint_norm(method, path.strip())
        own = self.known.endpoints[statement.service]
        if any(fact.norm == wanted for fact in own):
            return None
        if any(fact.norm == wanted for facts in self.known.endpoints.values() for fact in facts):
            return "the endpoint belongs to another service"
        if not own:
            return "the map knows no endpoints of the service"
        close = [fact for fact in own if _one_segment_apart(wanted, fact.norm)]
        shown = f"{method} {path.strip()}"
        if any(_same_below_prefix(wanted, fact.norm) for fact in own):
            return "the specification has the path under another prefix"
        if not close and any(_same_resource(wanted, fact.norm) for fact in own):
            if not statement.is_complete:
                return "the text may deny the endpoint"
            # The description covers the resource, so what it lacks there is a difference.
            # A file cannot be cited for what it lacks, so it is cited without a line.
            covering = next((fact for fact in own if _same_resource(wanted, fact.norm) and not fact.origin), None)
            if covering is None:
                covering = next(fact for fact in own if _same_resource(wanted, fact.norm))
            else:
                covering = own[0]
            source = _Fact("", "", covering.root_id, covering.path, 0, origin=covering.origin, reading=covering.reading)
            hidden = ""
            if covering.origin == "proposed" and self.known.may_offer(method, path.strip()):
                hidden = "a file writes the path and the method near each other; the reader may have missed the call"
            return [_Difference(shown, source, f"no {shown}", "endpoint", wanted, "", "", hidden)]
        if not close:
            return [_Difference(shown, own[0], "", "endpoint", wanted, "", "",
                                "not in any captured specification")]
        hidden = ""
        stated = {sysmap.endpoint_norm(*other.raw.split(None, 1))
                  for other in siblings if other.check == "endpoint"}
        if len({fact.norm for fact in close}) > 1:
            hidden = "several endpoints of the specification are close"
        elif close[0].norm in stated:
            hidden = "the document states the specified endpoint as well"
        elif not _is_renaming(wanted, close[0].norm):
            hidden = "the differing path segments are unrelated words"
        return [_Difference(shown, close[0], close[0].text, "endpoint", wanted, close[0].norm, "",
                            hidden)]

    def _port(self, statement: _Statement) -> list[_Difference] | str | None:
        ports = self.known.ports[statement.service]
        if not ports:
            return "the map knows no port"
        if any(fact.text == statement.raw for fact in _judged_by(ports)):
            return None
        applicable = _in_environment(ports, statement.environments)
        if not applicable:
            return "only other environments are known"
        applicable, hidden = _weigh(applicable)
        ports = {fact.text for fact in applicable}
        there = ", ".join(sorted(ports, key=lambda t: (len(t), t)))
        if hidden:
            pass
        elif len(ports - {"80", "443"}) > 1:        # those two are the door in front of the real port
            hidden = "the sources give the service several ports, and the page may mean one that they do not list"
        elif self.known.has_other_port(statement.service, statement.raw):
            hidden = "a source names this port for the service as well, in another role"
        return [_Difference(statement.raw, applicable[0], there, "port", statement.raw,
                            applicable[0].text, "", hidden)]

    def _dependencies(self, statement: _Statement) -> list[_Difference] | str | None:
        if statement.kind in relations.KINDS:
            return relations.judge(self.known, statement)
        facts = self.known.dependencies[statement.service]
        if not facts:
            # Without a single address the manifests may simply not say whom it calls.
            if statement.services and self.known.deployments.get(statement.service):
                return relations.judge(self.known, replace(statement, kind="callees", is_complete=False))
            return "the map knows no calls of the service" if statement.services else None
        facts = [fact for fact in facts if fact.origin == "declared"] or facts
        called = {fact.node_id: fact for fact in reversed(facts) if fact.node_id}
        sure = self._agreed_calls(facts, {
            fact.node_id for fact in facts if fact.witness in ("", "address") and not fact.doubt
            and self.known.is_own_file(statement.service, fact.path)})
        extra = [s for s in statement.services if s not in called and s != statement.service]
        absent = [service for service in called
                  if service not in statement.services and service in self.known.in_estate]
        # A service that the lines do name was overlooked by the reader or is mentioned otherwise.
        absent = [service for service in absent if service not in statement.named]
        missing = [service for service in absent if service in sure]
        found = []
        if extra:
            # A list cannot be cited for what it lacks, so the file is cited without a line.
            source = replace(facts[0], text="", norm="", line=0, key="", node_id=0)
            if source.origin == "proposed":
                source = replace(source, written="")
            names = self._names(extra)
            hidden = "" if any(not fact.doubt for fact in facts) else facts[0].doubt
            if all(fact.origin == "proposed" for fact in facts if not fact.doubt) \
                    and any(self.known.own_files_name(statement.service, other, facts) for other in extra):
                hidden = hidden or "a file about the service names the other one; the reader may have missed the call"
            found.append(_Difference(names, source, f"no {names}", "dependency", names, "", to_check=hidden))
        if absent and not missing and statement.is_complete:
            names = self._names(absent)
            # An address that several services load does not say that this one calls it: stays hidden.
            why = "the files do not agree on whom the service calls"
            shared = all(called[service].witness == "shared" for service in absent)
            found.append(_Difference(f"no {names}", called[absent[0]], names, "dependency", "", names,
                                     hidden_because=why if shared else "", to_check="" if shared else why))
        if missing and statement.is_complete:
            names = self._names(missing)
            found.append(_Difference(f"no {names}", called[missing[0]], names, "dependency", "",
                                     names))
        elif missing and not found and statement.kind != "prose":
            if statement.reading or relations._OPEN.search(statement.raw):
                return "the list may be incomplete or uses other names"
            names = self._names(missing)
            found.append(_Difference(f"no {names}", called[missing[0]], names, "dependency", "", names,
                                     to_check="the list may be incomplete or uses other names"))
        return found or None

    @staticmethod
    def _agreed_calls(facts: list[_Fact], own: set[int] = frozenset()) -> set[int]:
        """The called services that no evidence leaves open.

        A list claims to name every call, so what it lacks is in doubt. A single address or
        start order claims nothing about others: it adds a call only where nothing else speaks.
        An address in settings that several services load ("shared") says that one of them may
        call it, not which. It can confirm a call and never shows that one is missing.

        ``own`` are the calls whose address stands in a file of the calling service itself. A list
        elsewhere that lacks one of them does not put it in doubt: the list is a second copy.
        """
        groups: dict[str, set[int]] = defaultdict(set)
        for fact in facts:
            if not fact.doubt:
                groups[fact.witness].add(fact.node_id)
        sure = groups[""] or groups["address"] or groups["list"]
        if groups["list"]:
            sure = sure & (groups["list"] | own)
        return sure - {0}

    def _names(self, services: list[int]) -> str:
        return ", ".join(sorted(self.known.nodes[service]["name"] for service in services))

    # ---- values

    def _value(self, statement: _Statement) -> list[_Difference] | str | None:
        facts = self._value_facts(statement)
        several_keys = facts == "several configuration keys could be meant"
        if several_keys:
            pattern = _VALUE_KEYS[statement.kind]
            facts = [fact for fact in self.known.values[statement.service]
                     if pattern.search(sysmap.key_words(fact.key))]
        if isinstance(facts, str) or not facts:
            return facts or "the map holds no such setting"
        doubt = "several configuration keys could be meant, and none has the value" if several_keys else ""
        stated = _stated_atoms(statement, facts[0])
        if not stated:
            expected = {"timeout": "duration", "memory_limit": "size", "max_body": "size"}.get(statement.kind)
            stated = [atom for atom in atoms.extract(statement.raw) if atom.type == expected]
            if len({atom.norm for atom in stated}) < 2:
                return "no single value of the expected kind"
        pairs = [(fact, _fact_atom(statement.kind, fact)) for fact in facts]
        pairs = [(fact, atom) for fact, atom in pairs
                 if atom and any(atoms.comparable(one, atom) for one in stated)]
        if not pairs:
            return "the manifest value has another form"
        if statement.environments:
            applicable = _in_environment([fact for fact, _ in pairs], statement.environments)
            pairs = [(fact, atom) for fact, atom in pairs if fact in applicable]
            if not pairs:
                return "only other environments are known"
        judged = _judged_by([fact for fact, _ in pairs])
        loosely = any(atoms.same_size_loosely(one, atom) for one in stated for fact, atom in pairs if fact in judged)
        if any(_same_value(one, atom) for one in stated for fact, atom in pairs if fact in judged):
            return None
        if len({one.norm for one in stated}) > 1:
            doubt = "the text gives several values, and none is the one in the sources"
        # The number in an API description may be the version of the interface only.
        own = [(fact, atom) for fact, atom in pairs if fact.key != "api_version"]
        kept, hidden = self._weigh_values(own or pairs, statement.kind)
        own, pairs = kept if own else [], kept
        hidden = atoms.LOOSE_NOTATION if loosely else hidden or doubt
        fact, atom = pairs[0]
        if hidden:
            pass
        elif len({atom.norm for _, atom in own or pairs}) > 1:
            hidden = "the manifests give several values"
        elif not own and not self._version_from_spec(statement, pairs):
            hidden = "only the API description gives a version"
        here, there = (_with_noun(statement.kind, side) for side in (stated[0], atom))
        return [_Difference(here, fact, there, stated[0].type, stated[0].norm, atom.norm,
                            stated[0].unit, hidden)]

    def _version_from_spec(self, statement: _Statement, pairs: list[tuple[_Fact, Atom]]) -> bool:
        """Whether a difference from the version of an API description is shown.

        It is when the page says that it takes the version from there, or when nothing else gives the
        service a version, the description lies in the service's own folder and its number is not
        one that descriptions commonly never change.
        """
        if _FROM_SPEC.search(statement.context):
            return True
        if any(fact.key == "version" for fact in self.known.settings[statement.service]) \
                or any("VERSION" in (words := sysmap.key_words(fact.key).split("_")) and "API" not in words
                       for fact in self.known.values[statement.service]):
            return False
        return all(self.known.is_own_file(statement.service, fact.path)
                   and not _PLACEHOLDER_VERSION.fullmatch(atom.norm) for fact, atom in pairs)

    @staticmethod
    def _weigh_values(pairs: list[tuple[_Fact, Atom]],
                      kind: str) -> tuple[list[tuple[_Fact, Atom]], str]:
        """``_weigh`` by the values that are compared, not by how they are written."""
        by_value = {replace(fact, norm=atom.norm): (fact, atom) for fact, atom in pairs}
        kept, hidden = _weigh(list(by_value), other_key=kind in ("timeout", "retries"))
        return [by_value[fact] for fact in kept], hidden

    def _value_facts(self, statement: _Statement) -> list[_Fact] | str:
        """The map's values that a statement is about, or why there are none."""
        values = self.known.values[statement.service]
        if statement.kind == "key":
            return [fact for fact in values if fact.key == statement.key] or \
                "the map holds no value for the key"
        settings = _SETTINGS_OF.get(statement.kind, (statement.kind,))
        facts = [fact for fact in self.known.settings[statement.service] if fact.key in settings]
        pattern = _VALUE_KEYS.get(statement.kind)
        if any(fact.origin == "proposed" and not fact.doubt for fact in facts):
            # The reader has said which value is meant; the name of another key is a weaker hint.
            # The same key in the file of another environment is the same setting.
            meant = {sysmap.key_words(one.written) for one in facts if one.written}
            values = [fact for fact in values if any(
                f"_{sysmap.key_words(fact.key)}".endswith(f"_{key}") for key in meant)]
        keyed = [fact for fact in values if pattern and pattern.search(sysmap.key_words(fact.key))
                 and not _OTHER_SUBJECT.search(sysmap.key_words(fact.key))]
        # Keys that only the generic reader found must not blur what the other readers know.
        known = [fact for fact in keyed if not fact.origin]
        if len({fact.key for fact in known or keyed}) > 1:
            return "several configuration keys could be meant"
        if known:
            keyed = [fact for fact in keyed if not fact.origin or fact.key == known[0].key]
        return facts + keyed or "the map holds no such setting"


def _judged_by(facts: list[_Fact]) -> list[_Fact]:
    """Facts that can confirm a statement: a doubtful one only where there is nothing better."""
    return [fact for fact in facts if fact.origin == "declared"] \
        or [fact for fact in facts if not fact.doubt] or facts


def _in_environment(facts: list[_Fact], environments: Iterable[str]) -> list[_Fact]:
    """Facts for the stated environments. A fact without one is a base that applies unless the
    same key is set for the environment itself."""
    wanted = set(environments)
    if not wanted:
        return facts
    exact = [fact for fact in facts if fact.environments & wanted]
    keys = {fact.key for fact in exact}
    return [fact for fact in facts
            if fact in exact or (not fact.environments and fact.key not in keys)]


def _static_prefix(endpoint: str) -> list[str]:
    """The path segments before the first parameter."""
    segments = endpoint.split(" ", 1)[1].split("/")[1:]
    return segments[:segments.index("{}")] if "{}" in segments else segments


def _same_resource(left: str, right: str) -> bool:
    """Whether two endpoints work on one named collection: ``/v1/orders`` and ``/v1/orders/{}``."""
    a, b = _static_prefix(left), _static_prefix(right)
    has_name = any(not re.fullmatch(r"v\d+|api|rest", segment) for segment in a)
    return bool(a) and has_name and a == b


def _same_below_prefix(left: str, right: str) -> bool:
    """``GET /orders/{}`` and ``GET /api/v1/orders/{}``: a server or a router adds the rest."""
    (left_method, a), (right_method, b) = left.split(" ", 1), right.split(" ", 1)
    longer, shorter = (a, b) if len(a) > len(b) else (b, a)
    return left_method == right_method and longer != shorter and longer.endswith(shorter) \
        and re.search(r"/[^/{}]", shorter) is not None


def _one_segment_apart(left: str, right: str) -> bool:
    """Same method, and one path segment changed, added or removed."""
    (left_method, left_path), (right_method, right_path) = left.split(" ", 1), right.split(" ", 1)
    a, b = left_path.split("/")[1:], right_path.split("/")[1:]
    if left_method != right_method or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    longer, shorter = (a, b) if len(a) > len(b) else (b, a)
    return any(longer[:i] + longer[i + 1:] == shorter for i in range(len(longer)))


def _is_renaming(left: str, right: str) -> bool:
    """Whether a changed segment is a variant of the other: "refund-claims", "refund-requests".

    ``/v1/health`` and ``/v1/orders`` also differ in one segment, but are simply two endpoints.
    An added or removed segment needs two common ones.
    """
    a, b = left.split("/")[1:], right.split("/")[1:]
    if len(a) != len(b):
        return min(len(a), len(b)) >= 2
    old, new = next((x, y) for x, y in zip(a, b) if x != y)
    if "{}" in (old, new):
        return False
    if re.fullmatch(r"v\d+", old) and re.fullmatch(r"v\d+", new):
        return len(a) >= 2
    stems = [{word.rstrip("s") for word in re.split(r"[-_.]", segment)} for segment in (old, new)]
    return bool(stems[0] & stems[1]) \
        or SequenceMatcher(None, old, new).ratio() >= 0.7


#: What a bare count is a count of, so that "4 here; 0 there" can be understood.
_NOUNS = {"retries": ("retry", "retries"), "replicas": ("replica", "replicas")}


def _with_noun(kind: str, atom: Atom) -> str:
    noun = _NOUNS.get(kind)
    if noun is None:
        return atom.raw
    count = {"0": "no"}.get(atom.norm, atom.norm)
    return f"{count} {noun[atom.norm != '1']}"


def _number_atom(raw: str, digits: str) -> Atom:
    return Atom("number", raw, str(int(digits)), "", 0, len(raw))


def _single_atom(text: str, types: tuple[str, ...]) -> Atom | None:
    found = [atom for atom in atoms.extract(text) if atom.type in types]
    return found[0] if len(found) == 1 else None


def _key_unit(key: str) -> str:
    return next((unit for pattern, unit in _KEY_UNITS if pattern.search(sysmap.key_words(key))), "")


def _period(name: str) -> str:
    """The time unit in a label or key: "m" for "requests per minute" and ``LIMIT_RPM``."""
    match = _PERIOD_IN_NAME.search(name)
    return (match[1] or match[2]).lower() if match else ""


def _rate_atoms(text: str, period: str) -> list[Atom]:
    """Rates as requests per minute. ``period`` holds where a number has no time unit itself."""
    found = []
    for match in _RATE_NUMBER.finditer(text):
        short, long = match[2], match[3]
        unit = (short[-1] if short else long[0] if long else period).lower()
        if not unit:
            return []                   # the time unit is not stated
        number = re.sub(r"[,\u00a0\u202f]", "", match[1])
        per_minute = Fraction(number) * _PER_MINUTE[unit]
        word = {"s": "second", "m": "minute", "h": "hour"}[unit]
        found.append(Atom("number", f"{number} requests per {word}", str(per_minute),
                          "request/minute", match.start(), match.end()))
    return found


def _stated_atoms(statement: _Statement, fact: _Fact) -> list[Atom]:
    """The value of the document's side; more than one when it is given in several units."""
    raw = " ".join(statement.raw.split())
    unit = statement.unit
    if statement.kind == "retries":
        from kblayer import shapes
        if shapes.says_no_retry(raw):
            return [_number_atom(raw, "0")]
    if statement.kind == "rate":
        return _rate_atoms(raw, _period(unit) or _period(statement.label))
    if statement.kind in ("timeout", "max_body", "memory_limit") \
            and unit.lower() in (_DURATION_UNITS if statement.kind == "timeout" else _SIZE_UNITS):
        bare = " ".join(word for word in raw.split()
                        if word not in ("in", "on", "for") and not compare.environments(word))
        if re.fullmatch(r"\d+(?:\.\d+)?", bare):
            raw = f"{bare} {unit}"
    if statement.kind == "version":
        # "11.2.4 (.NET 9.0)": what stands in brackets is something else.
        outside = re.sub(r"\([^)]*\)", " ", raw)
        found = {match[1] for match in _VERSION_NUMBER.finditer(outside)} \
            or {match[1] for match in _VERSION_NUMBER.finditer(raw)}
        shown = outside.strip(" *.") if _VERSION_NUMBER.search(outside) else raw
        return [Atom("version", shown, version, "", 0, len(shown)) for version in found] \
            if len(found) == 1 else []
    if statement.kind in ("timeout", "max_body", "memory_limit"):
        kind = "duration" if statement.kind == "timeout" else "size"
        found = [atom for atom in atoms.extract(raw) if atom.type == kind]
        return found if len({atom.norm for atom in found}) == 1 or len(found) == 2 else []
    if statement.kind == "key":
        atom = _key_atom(raw, fact.key)
    elif _NOT_SET.search(raw) and not _NO_RETRY.fullmatch(raw):
        return []                       # "none configured" says that nobody decided
    elif statement.kind == "retries" and (
            re.match(r"(?:none|never)\b", raw, re.I) or _NO_RETRY.fullmatch(raw)):
        atom = _number_atom(raw, "0")
    else:
        atom = _count_atom(raw)
    return [atom] if atom else []


def _key_atom(raw: str, key: str) -> Atom | None:
    """The value of a named configuration key; a bare number has the unit of the key's name."""
    raw = " ".join(word for word in re.split(r"[\s:]+", raw)
                   if word not in ("in", "on", "for") and not compare.environments(word))
    if re.fullmatch(r"\d+", raw):
        unit = _key_unit(key)
        return _single_atom(f"{raw} {unit}", ("duration", "size")) if unit else _number_atom(raw, raw)
    return _single_atom(raw, ("duration", "size"))


def _count_atom(raw: str) -> Atom | None:
    """A count such as "4", "up to four times" or "3 in production"."""
    text = re.sub(r"\([^)]*\)", " ", raw.lower())
    text = " ".join(word for word in re.split(r"[\s:]+", text) if not compare.environments(word))
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", _COUNT_WORDS.sub(" ", text)).strip(" .")
    digits = _NUMBER_WORDS.get(text, text)
    if re.fullmatch(r"\d+", digits):
        return _number_atom(raw, digits)
    # "6, then the error is logged": a remark after the count, without a number of its own.
    first, _, remark = raw.partition(",")
    is_remark = remark and not re.search(rf"\d|\b(?:{'|'.join(_NUMBER_WORDS)}|or|but|except|unless|if|for)\b", remark, re.I)
    return _count_atom(first) if is_remark and not compare.environments(remark) else None


def _fact_atom(kind: str, fact: _Fact) -> Atom | None:
    """The value of the map's side. ``raw`` is what is shown."""
    if kind in ("memory_limit", "max_body") and fact.key == kind:
        size = int(fact.norm)
        raw = f"{size // 1024**2} MiB" if size and size % 1024**2 == 0 else f"{size} bytes"
        return Atom("size", raw, fact.norm, "byte", 0, len(raw))
    text = fact.text.strip()
    if kind == "rate":
        period = _period(fact.key.replace(".", "_").replace("-", "_"))
        found = _rate_atoms(text, period or _period(sysmap.key_words(fact.key)))
        return found[0] if len(found) == 1 else None
    if kind == "version":
        return Atom("version", text, fact.norm, "", 0, len(text))
    if not re.fullmatch(r"\d+", text):
        return _single_atom(text, ("duration", "size"))
    unit = _key_unit(fact.key) if kind not in ("retries", "replicas") else ""
    if unit:
        return _single_atom(f"{text} {unit}", ("duration", "size"))
    if kind in ("timeout", "memory_limit", "max_body"):
        return None                     # a bare number without a unit in the key
    return _number_atom(text, text)


def _same_value(stated: Atom, known: Atom) -> bool:
    """Equal values. "512 MB" against 512 MiB is no equal value and no difference: see ``_Judge._value``."""
    return atoms.same_value(stated, known)


# --------------------------------------------------------------------------- findings

class _Writer:
    """Turns differences into ``finding`` rows."""

    def __init__(self, conn: sqlite3.Connection, scan_id: int, known: _Map) -> None:
        self.conn = conn
        self.known = known
        self.blobs = {(row["root_id"], row["path"]): row["sha256"] for row in conn.execute(
            "SELECT root_id, path, sha256 FROM item WHERE scan_id = ? AND state = 'captured'",
            (scan_id,))}
        self.labels = {row["root_id"]: row["label"] for row in conn.execute("SELECT * FROM root")}
        self.declared = {
            (row["a_id"], row["b_id"]) if row["direction"] == "a_from_b" else
            (row["b_id"], row["a_id"])
            for row in conn.execute(
                "SELECT a_id, b_id, direction FROM link WHERE level = 'doc'"
                " AND basis = 'declared' AND direction <> 'unknown'")}
        self.already_shown = self._shown_elsewhere()

    def _shown_elsewhere(self) -> dict[str, list[tuple[int, int]]]:
        """Offsets of the values for which another stage already shows a finding."""
        spans: dict[str, list[tuple[int, int]]] = defaultdict(list)
        for row in self.conn.execute(
            "SELECT left_hash, right_hash, detail_json, type FROM finding WHERE display = 1"
            " AND detector NOT LIKE 'conformance.%'"
            " AND type IN ('value_differs', 'contested', 'stale')"
        ):
            detail = json.loads(row["detail_json"])
            if row["type"] == "contested" and not detail.get("both_originals"):
                # Two pages disagree and it is not known which is right. A source answers that.
                continue
            sides = ("left", "right") if row["type"] == "contested" else ("left",)
            for side in sides:
                value = detail.get(side) or {}
                if value.get("start") is not None and value.get("end") is not None:
                    spans[row[f"{side}_hash"]].append((value["start"], value["end"]))
        return spans

    def finding(self, place: _Place, text: str, statement: _Statement,
                difference: _Difference) -> dict:
        fact = difference.fact
        source_sha = self.blobs.get((fact.root_id, fact.path), "")
        is_original = place.origin == "declared_original"
        detail = {
            "check": statement.check,
            "aligned_by": "system_map",
            "attributed_by": statement.attributed_by,
            "service": self.known.nodes[statement.service]["name"],
            "node_id": statement.service,
            "basis": "declared" if fact.origin == "declared"
                     or (place.sha256, source_sha) in self.declared else "inferred",
            "left": {"type": difference.type, "raw": difference.here,
                     "norm": difference.norm_here, "unit": difference.unit,
                     "label": statement.label, "start": statement.start, "end": statement.end},
            "left_at": {"root_id": place.root_id, "root": place.root, "path": place.path,
                        "line": place.start_line + text.count("\n", 0, statement.start)},
            "right": {"type": difference.type, "raw": difference.there,
                      "norm": difference.norm_there, "unit": difference.unit,
                      "label": fact.written or fact.key or statement.label},
            "right_at": {"root_id": fact.root_id, "root": self.labels[fact.root_id],
                         "path": fact.path, "line": fact.line},
            "scope": {side: {"environment": sorted(found)} if found else {} for side, found in (
                ("left", statement.environments), ("right", fact.environments))},
        }
        if is_original:
            detail["both_originals"] = True
        if fact.origin:
            detail["found_by"] = {"declared": "declared source", "proposed": "assisted reader"}.get(
                fact.origin, "generic reader")
        reading = readings.by_ident(self.conn, fact.reading) if fact.origin == "proposed" else None
        if reading is not None:
            detail["reader"] = reading.reader
            if fact.line:
                detail["reading"] = reading.ident
                if reading.unit_stated_by_reader:
                    detail["unit_stated_by_reader"] = reading.unit_stated_by_reader
                if reading.stated_in_words:
                    detail["stated_in_words"] = True
            else:
                detail["absent_in_reading"] = True      # the reader reported no such entry of this file
        if statement.reading:
            detail |= {"recognised_by": "assisted reader", "page_reader": statement.reader,
                       "page_reading": statement.reading}
            if statement.check == "dependencies" and statement.is_complete and statement.services:
                detail["complete_by_reader"] = True     # that the page lists all calls is the reader's judgement
        # About calls each difference says for itself how certain it is (``relations``).
        probable = "" if statement.check == "dependencies" else statement.to_check.replace("{owner}", difference.there)
        hidden = difference.hidden_because or probable
        if (not hidden or probable) and any(start < statement.end and statement.start < end
                              for start, end in self.already_shown.get(place.body_hash, ())):
            hidden = SHOWN_ELSEWHERE
        if hidden:
            detail["hidden_because"] = hidden
        elif difference.to_check:
            detail["to_check"] = difference.to_check
        kind = "contested" if is_original else "value_differs"
        right_hash = self._passage_at(source_sha, fact.line)
        detector = PREFIX + statement.check
        identity = [kind, place.body_hash, right_hash, detector, statement.service,
                    statement.start, difference.here, difference.there]
        return {"finding_id": store.digest(identity), "type": kind, "left_hash": place.body_hash,
                "right_hash": right_hash, "detail": detail, "detector": detector}

    def _passage_at(self, sha256: str, line: int) -> str:
        """The passage of a source file that holds a line (its first passage for line 0)."""
        passages = verdicts.passages_of_blob(self.conn, sha256) if sha256 else []
        for passage in passages:
            if passage["start_line"] <= max(line, 1) <= passage["end_line"]:
                return passage["body_hash"]
        return ""

    def prefer_declared(self, sha256: str, facts: list[_Fact]) -> list[_Fact]:
        """Facts from files the document declares as its source come first."""
        return sorted(facts, key=lambda fact: (
            sha256, self.blobs.get((fact.root_id, fact.path), "")) not in self.declared)


# --------------------------------------------------------------------------- run

#: Names of files that describe the folder they lie in.
_FOLDER_PAGE = re.compile(r"readme|index|overview|_index", re.I)


def _title_service(known: _Map, heading_path: str, title: str, path: str = "") -> int | None:
    """The service that the title, the headings above a passage and the file name agree on."""
    parts = path.split("/")
    stem = parts[-1].rsplit(".", 1)[0]
    if _FOLDER_PAGE.fullmatch(stem) and len(parts) > 1:
        stem = parts[-2]
    named = known.names.exactly(stem)
    services = set() if named is None else {named}
    for part in [title, *heading_path.split(" > ")]:
        service, several = known.names.only(_plain(part))
        if several:
            return None
        if service is not None:
            services.add(service)
    return services.pop() if len(services) == 1 else None


def _documents(conn: sqlite3.Connection, scan_id: int) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT i.root_id, r.label, i.path, i.sha256 FROM item i JOIN root r USING (root_id)"
        " WHERE i.scan_id = ? AND i.state = 'captured' AND i.kind = 'doc'"
        " ORDER BY r.label, i.root_id, i.path", (scan_id,)).fetchall()


def _passages(conn: sqlite3.Connection, known: _Map, declarations: verdicts.Declarations,
              document: sqlite3.Row) -> Iterator[tuple[_Place, str]]:
    """The passages of a document that can hold statements, with their texts."""
    origin = declarations.origin_of(document["root_id"], document["path"], document["sha256"])
    title = ""
    for row in verdicts.passages_of_blob(conn, document["sha256"]):
        text = store.get_body(conn, row["body_hash"]) or ""
        if row["kind"] == "frontmatter":
            match = re.search(r"^title:[ \t]*(.*?)[ \t]*$", text, re.MULTILINE)
            title = match[1].strip("'\"") if match else ""
        if row["kind"] not in ("table", "list", "para", "heading", "code"):
            continue
        yield _Place(
            document["root_id"], document["label"], document["path"], document["sha256"],
            row["start_line"], row["kind"], row["heading_path"], row["body_hash"],
            _title_service(known, row["heading_path"], title, document["path"]), origin), text


def _is_historical(place: _Place, known: _Map) -> bool:
    """Whether the path or a heading announces a report of the past or a decision.

    The heading "Ledger: archive of all bookings" describes a service and announces nothing.
    """
    headings = [part for part in place.heading_path.split(" > ")
                if not known.names.entitles(_plain(part)) or _EVENT.search(part)]
    readable = re.sub(r"[-_/.]", " ", place.path) + " " + " ".join(headings)
    return _HISTORICAL.search(readable) is not None


def _collect(conn: sqlite3.Connection, scan_id: int, tally: _Tally) -> list[dict]:
    """All findings, with ``display`` decided."""
    known = _Map(conn)
    tally.known = known
    if not known.group:
        return []                       # no service is known, so nothing can be checked
    writer = _Writer(conn, scan_id, known)
    declarations = verdicts.Declarations(conn)
    versions = revisions.Membership(conn)
    added = _AddedStatements(conn, known)
    found: dict[str, dict] = {}
    places_of_finding: dict[str, set[tuple]] = defaultdict(set)
    places_of_body: dict[str, set[tuple]] = defaultdict(set)
    for document in _documents(conn, scan_id):
        preferred = _Preferred(known, writer, document["sha256"], document["root_id"], document["path"])
        superseded = versions.all_superseded([(document["root_id"], document["path"])])
        passages = list(_passages(conn, known, declarations, document))
        current = [] if superseded else [(p, t) for p, t in passages if not _is_historical(p, known)]
        preferred.page = relations.Page(preferred, current)
        preferred.page.read_claims(preferred, current)
        for place, text in passages:
            at = (place.root_id, place.path, place.start_line)
            places_of_body[place.body_hash].add(at)
            if superseded or _is_historical(place, known):
                if place.kind == "heading":
                    continue                    # its section is counted, not the line itself
                if not superseded and added.reads(place):
                    # The reader was told to leave out what is history, which is finer than a heading.
                    for finding in _check_passage(preferred, writer, place, text, tally, added, by_rules=False):
                        found.setdefault(finding["finding_id"], finding)
                        places_of_finding[finding["finding_id"]].add(at)
                tally.skipped["passages of superseded documents" if superseded
                              else "passages about the past or a decision"] += 1
                continue
            for finding in _check_passage(preferred, writer, place, text, tally, added):
                found.setdefault(finding["finding_id"], finding)
                places_of_finding[finding["finding_id"]].add(at)
    for finding_id, finding in found.items():
        if places_of_finding[finding_id] != places_of_body[finding["left_hash"]]:
            finding["detail"].setdefault(
                "hidden_because", "the same text also stands where this does not apply")
    return list(found.values())


class _AddedStatements:
    """Statements of pages that an assisted reader recognised, in the form of the rules' own."""

    def __init__(self, conn: sqlite3.Connection, known: _Map) -> None:
        self.known = known
        self._pages = readings.PageReadings(conn)
        self._services = generic.Names(node["norm"] for node in known.nodes.values() if node["type"] == "service")
        #: Services of which some page says that they call another one.
        self._callers = {self._service(reading) for reading in self._pages.all()
                         if reading.proposed_kind == "dependency" and reading.norm}

    def of(self, reader: _PassageReader, own: list[_Statement]) -> list[_Statement]:
        """The statements of a passage that the rules did not recognise. ``own`` are the rules' ones."""
        place, text = reader.place, reader.text
        last = place.start_line + text.rstrip("\n").count("\n")
        found: list[_Statement] = []
        calls: dict[tuple[int, int, bool], list[_Statement]] = defaultdict(list)
        on_own_machine = _OWN_MACHINE.search(place.heading_path.rsplit(" > ", 1)[-1])
        for reading in self._pages.of(place.root_id, place.path):
            if not place.start_line <= reading.line <= last or on_own_machine and not reading.environment:
                continue
            service = self._service(reading)
            if service is None:
                continue
            statement = self._statement(reading, service, reader)
            if statement is None or any(self._same_place(statement, other, text) for other in own):
                continue
            if statement.check == "config_key" and any(
                    (one.check, one.raw, one.start) == ("config_key", statement.raw, statement.start) for one in found):
                continue                    # the same key once more, with the value of another environment
            if statement.check == "dependencies":
                # A list may go over several lines; a call mentioned by the way stands for itself.
                calls[0 if reading.is_complete else reading.line, service, reading.is_complete].append(statement)
            else:
                found.append(statement)
        return found + [self._one_list(statements, complete, reader) for (_, _, complete), statements in calls.items()]

    def reads(self, place: _Place) -> bool:
        """Whether a reader recognised anything on the page."""
        return bool(self._pages.of(place.root_id, place.path))

    def _service(self, reading: readings.Reading) -> int | None:
        return self.known.names.exactly(self._services.resolve(reading.service[1]))

    def contradicts(self, own: _Statement, others: list[_Statement], reader: _PassageReader) -> bool:
        """Whether a reader says that the value of a rule's statement is another service's or of another kind.

        A value may hold for several services at once, such as an owner in a row for two of them. When
        the reader confirms it for one, the rules' statements for the others stay. Settings do not
        count: a key and its value can also be a port or a time limit.
        """
        place = reader.place
        said = []
        for reading in self._pages.of(place.root_id, place.path):
            if reading.proposed_kind == "setting" or (reading.proposed_kind == "dependency") != (own.check == "dependencies") \
                    or not place.start_line <= reading.line <= place.start_line + reader.text.count("\n"):
                continue
            span = readings.value_in(reader.text, reading, place.start_line)
            if span and span[0] < own.end and own.start < span[1]:
                said.append((self._service(reading), reading.proposed_kind))
        sharing = [own, *(other for other in others if (other.start, other.end, other.check) == (own.start, own.end, own.check))]
        return bool(said) and not any(self._agrees(statement, *one) for statement in sharing for one in said)

    @staticmethod
    def _agrees(own: _Statement, service: int | None, kind: str) -> bool:
        if service is None:
            return True                 # nothing is known of that service, so nothing is said against the rule
        if own.check == "value":
            return own.service == service and (own.kind == "key" or own.kind == kind)
        check = {"dependency": "dependencies"}.get(kind, kind)
        return own.service == service and check == own.check

    @staticmethod
    def _same_place(added: _Statement, own: _Statement, text: str) -> bool:
        """Whether the rules have a statement of this kind for the same value, or for the service on the line."""
        if added.check == own.check == "dependencies" and added.is_complete and added.services \
                and (not own.is_complete or own.to_check):
            return False                # the reader's says more: that the page lists all calls
        if (added.check, added.kind if added.check == "value" else "") != (own.check, own.kind if own.check == "value" else ""):
            # "30 s" may be read as the value of a key and as the time limit: one value, one statement.
            return added.check == own.check == "value" and added.start < own.end and own.start < added.end
        if added.start < own.end and own.start < added.end:
            return True
        same_line = text.count("\n", 0, added.start) == text.count("\n", 0, own.start)
        return same_line and added.service == own.service and added.check != "endpoint" \
            and (added.environments == own.environments or not added.environments)

    def _statement(self, reading: readings.Reading, service: int, reader: _PassageReader) -> _Statement | None:
        start, end = readings.place_in(reader.text, reading, reader.place.start_line)
        kind = reading.proposed_kind
        common = {"service": service, "attributed_by": "assisted reader", "label": kind.replace("_", " "),
                  "start": start, "end": end, "reading": reading.ident, "reader": reading.reader,
                  "environments": reading.environment or reader.heading_environments}
        if kind == "owner":
            head = reader.column_head(start)
            if head and not self.known.teams.is_owner_label(head) and _TO_CALL.search(head):
                return None             # whom to wake or to ask need not be the owner
            return _Statement("owner", raw=reading.text, **common)
        if kind == "port":
            return _Statement("port", raw=reading.text, **common)
        if kind == "endpoint":
            line = reader.plain[reader.plain.rfind("\n", 0, start) + 1:].partition("\n")[0]
            method, path = reading.text.split(" ", 1)
            return _Statement("endpoint", raw=reading.text, is_complete=not _denies(line, method, path), **common)
        if kind == "dependency":
            called = self.known.names.exactly(self._services.resolve(reading.norm)) if reading.norm else None
            if reading.norm and called is None:
                return None
            doubt = "" if called is not None or service not in self._callers else \
                "the reader reports calls of the service on other lines, so this may mean something else"
            return _Statement("dependencies", raw=reading.value, doubt=doubt, is_complete=not reading.norm or reading.is_complete,
                              services=() if called is None else (called,), **common)
        if kind == "setting":
            return self._setting(reading, reader, common)
        raw = f"{reading.norm} {reading.kind.replace('_', ' ').removeprefix('requests ')}" if kind == "rate" else reading.text
        if kind in ("memory_limit", "max_body") and reading.unit_stated_by_reader and int(reading.norm) % 1024**2 == 0:
            raw = f"{int(reading.norm) // 1024**2} MiB"         # not a number of bytes that nobody wrote
        if kind == "rate":
            raw = raw.replace(" per ", " requests per ")
        return _Statement("value", raw=raw, kind=kind, **common)

    def _setting(self, reading: readings.Reading, reader: _PassageReader, common: dict) -> _Statement | None:
        """A key with its value, or a key that no source holds any more."""
        key, common = reading.key, {**common, "label": reading.key}
        key = self.known.held_key(key, common["service"])
        holders = self.known.key_holders.get(key, ())
        if holders:
            if len(holders) == 1 and not self._stands_on_line(common["service"], common["start"], reader):
                common["service"] = next(iter(holders))
            elif common["service"] not in holders:
                return None
            if not reading.value:
                return None
            raw = f"{reading.value} {reading.unit_stated_by_reader}".strip()
            return _Statement("value", raw=raw, kind="key", key=key, **common)
        if len(_key_parts(key)) < 3 or self.known.is_written(_last_part(key)):
            return None
        begin = reader.plain.rfind("\n", 0, common["start"]) + 1
        line = reader.plain[begin:].partition("\n")[0]
        common["label"] = "configuration key"
        if key in line:                     # the statement is the key, wherever its value stands
            common["start"] = begin + line.index(key)
            common["end"] = common["start"] + len(key)
        return _Statement("config_key", raw=key, key=line, **common)

    def _stands_on_line(self, service: int, start: int, reader: _PassageReader) -> bool:
        """Whether the line of a value names the service to which the reader gives it.

        In ``| key | desk, till | 4, 3 |`` the reader pairs names and values. That only one of the
        two services holds the key today does not make the other one's value its value.
        """
        begin = reader.plain.rfind("\n", 0, start) + 1
        stop = reader.plain.find("\n", start)
        return any(name.service == service for name in self.known.names.find(
            reader.plain, begin, len(reader.plain) if stop < 0 else stop))

    def _one_list(self, statements: list[_Statement], complete: bool, reader: _PassageReader) -> _Statement:
        """The calls that a line, or a list that the reader calls complete, states for one service.

        Otherwise they are never taken for all its calls. A row "caller | callee" names one of them,
        and nothing in it says whether the page lists the others elsewhere. So a call that the page
        lacks is reported only from a list that the rules recognised, from one that the reader says
        to be complete, or when the page says that the service calls nothing.
        """
        first = min(statements, key=lambda one: one.start)
        services = tuple(dict.fromkeys(service for one in statements for service in one.services))
        if not services:
            return first
        if complete:
            begin = reader.plain.rfind("\n", 0, first.start) + 1
            last = max(one.end for one in statements)
            stop = reader.plain.find("\n", last)
            names = self.known.names.find(reader.plain, begin, len(reader.plain) if stop < 0 else stop)
            return replace(first, services=services, is_complete=True, end=last,
                           named=tuple({name.service for name in names} - {first.service}))
        return replace(first, services=services, is_complete=False, kind="prose",
                       end=max(one.end for one in statements))


def _check_passage(known: "_Preferred", writer: _Writer, place: _Place, text: str,
                   tally: _Tally, added: _AddedStatements, by_rules: bool = True) -> Iterator[dict]:
    """The findings of a passage. ``by_rules`` is False where only a reader's statements count."""
    reader = _PassageReader(known, place, text, tally)
    statements = sorted(reader.read(), key=lambda one: bool(one.to_check))   # the certain ones first
    if not by_rules:
        statements = []
    judge = _Judge(known)
    results = [(statement, judge.judge(statement, statements)) for statement in statements]
    if added.reads(place):
        results = _settle(reader, results, added, tally)
        # A statement of the rules stands when it could be compared with something.
        standing = [statement for statement, result in results if not isinstance(result, str)]
        more = added.of(reader, standing)
        whole = {one.service for one in more if one.check == "dependencies" and one.is_complete and one.services}
        results = [(statement, result) for statement, result in results
                   if not (statement.check == "dependencies" and statement.service in whole and (not statement.is_complete or statement.to_check))]
        yield from _check_added(judge, writer, place, text, tally, [one for one, _ in results], more)
    for statement, result in results:
        if result is None:
            tally.agree[statement.check] += 1
            _note_statement(tally, judge, place, statement, None)
        elif isinstance(result, str):
            tally.skip(result, statement.check, place, text, statement.start)
            _note_statement(tally, judge, place, statement, result)
        else:
            made = [writer.finding(place, text, statement, _for_page(known, statement, difference))
                    for difference in result]
            _note_statement(tally, judge, place, statement, made)
            yield from made


def _account_kind(statement: _Statement) -> str:
    """The kind of a statement in the words of ``facts``."""
    if statement.check != "value":
        return {"endpoint": "endpoints", "dependencies": "calls", "config_key": "setting"}.get(
            statement.check, statement.check)
    if statement.kind.startswith("requests_per_"):
        return "rate"
    if statement.kind == "key":
        words = sysmap.key_words(statement.key)
        found = next((kind for kind, pattern in _VALUE_KEYS.items() if pattern.search(words)), "setting")
    else:
        found = statement.kind
    return {"max_body": "body", "memory_limit": "memory"}.get(found, found)


def _source_of(judge: _Judge, statement: _Statement) -> tuple[_Fact | None, Atom | None]:
    """The fact that a statement without a difference was compared with, or nothing."""
    known, service = judge.known, statement.service
    if statement.check == "owner":
        named = known.teams.find(statement.raw) or [statement.raw]
        keys = {known.teams.key(team) for team in named}
        facts = _judged_by(known.owners[service]) if known.owners[service] else []
        return next((fact for fact in facts if fact.norm in keys or any(
            known.teams.may_be_same(team, fact.text) or known.teams.abbreviates(team, fact.text) for team in named)),
            None), None
    if statement.check == "port":
        return next((fact for fact in known.ports[service] if fact.text == statement.raw), None), None
    if statement.check == "endpoint":
        method, path = statement.raw.split(None, 1)
        wanted = sysmap.endpoint_norm(method, path.strip())
        return next((fact for fact in known.endpoints[service] if fact.norm == wanted), None), None
    if statement.check == "dependencies":
        facts = known.dependencies[service]
        return next((fact for fact in facts if fact.node_id in statement.services),
                    facts[0] if facts and not statement.services else None), None
    if statement.check == "value":
        facts = judge._value_facts(statement)
        if isinstance(facts, str) or not facts:
            return None, None
        stated = _stated_atoms(statement, facts[0])
        for fact in facts:
            atom = _fact_atom(statement.kind, fact)
            if atom and any(_same_value(one, atom) for one in stated):
                return fact, atom
    return None, None


def _note_statement(tally: _Tally, judge: _Judge, place: _Place, statement: _Statement,
                    result: list[dict] | str | None) -> None:
    """Keep what happened to a statement for ``account``. A difference is taken from the finding
    table afterwards; here it is only said why a hidden one is not decided."""
    state, reason, source, finding_id, compared = account.NOT_CHECKED, "", "", "", None
    if isinstance(result, str):
        reason = result
    elif result is None:
        fact, compared = _source_of(judge, statement)
        if fact is None:
            reason = account.NO_SOURCE
        elif statement.check == "dependencies" and (rest := relations.lacks(judge.known, statement)):
            # Each name is right, but whoever takes this for the list of calls goes without one.
            reason = f"the sources also show {rest}, which is not named here"
        else:
            state = account.AGREES
            source = f"{fact.path}:{fact.line}" if fact.line else fact.path
    else:
        detail = result[0]["detail"] if result else {}
        finding_id = result[0]["finding_id"] if result else ""
        at = detail.get("right_at") or {}
        reason = f"differs from {at.get('path', 'a source')}, not decided"
        if detail.get("hidden_because"):
            reason += f": {detail['hidden_because']}"
    tally.noted(place)["statements"].append({
        "start": statement.start, "end": statement.end, "state": state, "reason": reason, "source": source,
        "finding_id": finding_id, "compared": compared, "is_value": statement.check == "value",
        "service": judge.known.nodes[statement.service]["name"], "kind": _account_kind(statement)})


def _account_passages(conn: sqlite3.Connection, scan_id: int, known: _Map) -> Iterator[tuple]:
    """Every passage of every page, with why it was not read ('' for one that was)."""
    declarations = verdicts.Declarations(conn)
    versions = revisions.Membership(conn)
    for document in _documents(conn, scan_id):
        superseded = versions.all_superseded([(document["root_id"], document["path"])])
        title = ""
        origin = declarations.origin_of(document["root_id"], document["path"], document["sha256"])
        for row in verdicts.passages_of_blob(conn, document["sha256"]):
            text = store.get_body(conn, row["body_hash"]) or ""
            if row["kind"] == "frontmatter":
                match = re.search(r"^title:[ \t]*(.*?)[ \t]*$", text, re.MULTILINE)
                title = match[1].strip("'\"") if match else ""
            place = _Place(document["root_id"], document["label"], document["path"], document["sha256"],
                           row["start_line"], row["kind"], row["heading_path"], row["body_hash"],
                           _title_service(known, row["heading_path"], title, document["path"]), origin)
            history = account.SUPERSEDED if superseded else account.PAST if _is_historical(place, known) else ""
            yield place, text, _plain(text), history


def _for_page(known: "_Preferred", statement: _Statement, difference: _Difference) -> _Difference:
    """The difference, hidden when it is with another deployment than the one the page lies beside."""
    reason = "" if difference.hidden_because else known.outside(statement.service, difference.fact)
    return replace(difference, hidden_because=reason) if reason else difference


def _settle(reader: _PassageReader, results: list[tuple], added: _AddedStatements, tally: _Tally) -> list[tuple]:
    """The rules' statements without those that an assisted reader contradicts."""
    own = [statement for statement, _ in results]
    kept = []
    for statement, result in results:
        if added.contradicts(statement, own, reader):
            why = "an assisted reader says that the value is about something else"
            tally.skip(why, statement.check, reader.place, reader.text, statement.start)
            tally.noted(reader.place)["skips"].append((statement.start, why))
        else:
            kept.append((statement, result))
    return kept


def _check_added(judge: _Judge, writer: _Writer, place: _Place, text: str, tally: _Tally,
                 own: list[_Statement], added: list[_Statement]) -> Iterator[dict]:
    """Findings from statements that an assisted reader recognised; one value is shown once."""
    shown: list[_Statement] = []
    # A statement of the kind itself comes before the same value read as a setting.
    for statement in sorted(added, key=lambda one: one.kind == "key"):
        result = judge.judge(statement, own + added)
        if result is None:
            tally.agree[statement.check] += 1
            _note_statement(tally, judge, place, statement, None)
        elif isinstance(result, str):
            tally.skip(result, statement.check, place, text, statement.start)
            _note_statement(tally, judge, place, statement, result)
        else:
            made = []
            twice = any(one.service == statement.service and one.start < statement.end and statement.start < one.end
                        and one.check == statement.check for one in shown)
            for difference in result:
                difference = _for_page(judge.known, statement, difference)
                if statement.doubt and not difference.hidden_because:
                    difference = replace(difference, hidden_because=statement.doubt)
                if twice and not difference.hidden_because:
                    difference = replace(difference, hidden_because="the same value is shown as another statement")
                elif not difference.hidden_because:
                    shown.append(statement)
                made.append(writer.finding(place, text, statement, difference))
            _note_statement(tally, judge, place, statement, made)
            yield from made


class _Preferred:
    """The map with each service's facts ordered for one document (declared sources first)."""

    _ORDERED = ("owners", "endpoints", "ports", "dependencies", "values", "settings")

    def __init__(self, known: _Map, writer: _Writer, sha256: str, root_id: int, path: str) -> None:
        self._known, self._writer, self._sha256 = known, writer, sha256
        self._folder = root_id, path.rpartition("/")[0]

    def is_variant(self, service: int) -> bool:
        """Whether the page lies beside a manifest that deploys the service, which is deployed elsewhere too.

        Such a page describes this deployment: the README of a demo beside its Compose file says
        nothing about the cluster.
        """
        deployments = self._known.deployments.get(service, set())
        return bool(self._folder[1]) and self._folder in deployments and not all(self._inside(*one) for one in deployments)

    def _inside(self, root_id: int, path: str) -> bool:
        return root_id == self._folder[0] and f"{path}/".startswith(f"{self._folder[1]}/")

    def outside(self, service: int, fact: _Fact) -> str:
        """Why a difference from this fact is not shown on this page, or ''."""
        if self.is_variant(service) and not self._inside(fact.root_id, fact.path):
            return "the page lies in the folder of one deployment, and the value is from another one"
        return ""

    def __getattr__(self, name: str):
        """Reached once per attribute: ordered facts are then stored on the instance."""
        facts = getattr(self._known, name)
        if name not in self._ORDERED:
            return facts
        ordered = defaultdict(list)
        for service, entries in facts.items():
            entries = self._writer.prefer_declared(self._sha256, entries)
            if self.is_variant(service):
                entries = [fact for fact in entries if self._inside(fact.root_id, fact.path)] or entries
            ordered[service] = entries
        setattr(self, name, ordered)
        return ordered


def _store_findings(conn: sqlite3.Connection, scan_id: int, findings: list[dict]) -> None:
    """Replace this module's findings; those of other detectors are left alone."""
    from kblayer import shapes
    conn.execute("DELETE FROM finding WHERE detector LIKE 'conformance.%'")
    for finding in findings:
        if shapes.level(finding["detail"]) == 2:
            finding["detail"].setdefault("to_check", finding["detail"].get("hidden_because", ""))
    conn.executemany(
        "INSERT INTO finding(finding_id, type, left_hash, right_hash, detail_json, detector,"
        " display, scan_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [(f["finding_id"], f["type"], f["left_hash"], f["right_hash"],
          store.canonical_json(f["detail"]), f["detector"],
          shapes.level(f["detail"]), scan_id)
         for f in sorted(findings, key=lambda f: f["finding_id"])])


def run(conn: sqlite3.Connection) -> dict:
    """Check the documents of the latest finished scan. The caller commits.

    Runs after ``compare.run``, so that a difference is not shown twice. Returns, per
    check, the findings shown and hidden and the statements that agree with the map;
    ``skipped`` counts what was not decided, by check and reason, and ``undecided`` lists
    the places (at most ``MAX_UNDECIDED``).
    """
    from kblayer import shapes

    sysmap.ensure_schema(conn)
    scan_id = store.latest_scan_id(conn)
    tally = _Tally()
    findings = [] if scan_id is None else _collect(conn, scan_id, tally)
    _store_findings(conn, scan_id, findings)
    known = tally.known
    account.write(conn, scan_id, known, tally.notes,
                  [] if scan_id is None else _account_passages(conn, scan_id, known))
    checks = {}
    for check in CHECKS:
        own = [f["detail"] for f in findings if f["detail"]["check"] == check]
        hidden = sum("hidden_because" in detail for detail in own)
        to_check = sum(shapes.level(detail) == 2 for detail in own)
        checks[check] = {"shown": sum(shapes.level(detail) == 1 for detail in own), "hidden": hidden, "agree": tally.agree[check]}
        if to_check:
            checks[check]["to_check"] = to_check
    return {"scan_id": scan_id, "checks": checks,
            "shown": sum(c["shown"] for c in checks.values()),
            "hidden": sum(c["hidden"] for c in checks.values()),
            "to_check": sum(c.get("to_check", 0) for c in checks.values()),
            "skipped": dict(sorted(tally.skipped.items())), "undecided": tally.undecided}
