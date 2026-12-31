"""What the source files say about one service: the system map as an answer.

An agent goes through a service, a kind of fact and an environment instead of searching pages.
Everything here is read from the map that a scan has built; no file is opened and nothing is decided.
Where files disagree, all their values are shown.

Copied text stays in the fields that ``api.DATA_NOTICE`` names. Generated sentences take names
through ``verdicts.show_name`` only.
"""

from __future__ import annotations

import difflib
import json
import re
import sqlite3
from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace

from kblayer import account, conformance, generic, prose, readings, store, sysmap, verdicts

#: Kinds in the order of an answer: name, what a person calls it, words that ask for it.
KINDS = (
    ("owner", "owner", r"who (?:owns|maintains|runs|looks after)|own(?:s|er|ers|ed|ership)?|teams?|squads?|maintain(?:s|ed|er|ers)?|responsible"),
    ("version", "version", r"versions?|releases?"),
    ("port", "port", r"ports?|listens?"),
    ("timeout", "time limit", r"time[ _-]?outs?|time[ _-]limits?|deadlines?|limits?|how long"),
    ("retries", "retries", r"retr(?:y|ies)|max[ _-]retries"),
    ("rate", "rate limit", r"rates?|rate[ _-]limits?|limits?|requests[ _]per[ _](?:second|minute|hour)|rps|rpm"),
    ("body", "largest request body", r"(?:max(?:imum)?[ _-]|largest )?(?:request[ _-])?(?:body|payload)(?:[ _-](?:size|limit))*|limits?"),
    ("memory", "memory limit", r"memory(?:[ _-](?:limit|size))?|ram|limits?"),
    ("replicas", "replicas", r"replicas?|replica[ _-]count|instances|copies"),
    ("calls", "calls", r"calls?|depend(?:s on|s|ency|encies)|downstream"),
    ("forbidden", "must not call", r"forbidden|must (?:not|never) call"),
    ("forbidden_callers", "must not be called by", r"(?:forbidden|barred|banned) callers?|must not be called by"),
    ("endpoints", "endpoints", r"endpoints?|routes?|api|method and path"),
    ("callers", "called by", r"callers?|called by|who calls|upstream"),
    ("setting", "settings", r"settings?|config(?:uration)?(?:[ _-]keys?)?|keys?"),
    ("errors", "error codes", r"error[ _-]?codes?|(?:log|fault|failure|exception)[ _-]codes?|errors|codes? (?:in|on) the logs?"
                              r"|(?:which|what) (?:error|exception)"),
)
_TITLES = {name: title for name, title, _ in KINDS}
#: Who the asker is in "how do I ...".
_ASKER = r"(?:i|we|one|you|a client)"
#: What a question says when it asks for a kind without using its name. Every gap is bounded.
#: A phrase is taken out of the text before the words of ``KINDS`` are looked for, so that
#: "who do I call about" asks for the owner and not for the calls.
_PHRASES = tuple((kind, re.compile(rf"(?<![\w-])(?:{words})(?![\w-])")) for kind, words in (
    ("owner", rf"(?:who|whom) (?:do|should|can|would|must) {_ASKER} (?:call|ask|contact|page|phone|ping|reach|tell)(?: about)?"
              r"|who(?:m)? to (?:call|ask|contact|page|reach)|who(?:'s| is)? on[ -]call|on[ -]call|who handles|point of contact"),
    ("callers", r"(?:which|what|how many)(?: of (?:our|the))?(?: other)?(?: services?| apps?| programs?)? (?:calls?|uses?|depends? (?:up)?on) §"
                r"|who (?:uses|depends (?:up)?on)"),
    ("calls", r"depend(?:s|ed|ing)? (?:up)?on|talks? to"),
    ("timeout", r"time budget|(?:max(?:imum)?|longest) wait(?:ing)?(?: time)?|wait(?:s)? (?:at most|for at most|no longer than)"
                r"|after (?:what|how much) time|after how (?:long|many (?:milli)?seconds|many minutes)|how much time"
                r"|giv(?:e|es|ing) up(?: after| on)?|gave up|cut(?:s|ting)?[ -]?off|abort(?:s|ed|ing)?|abandon(?:s|ed)?"),
    ("retries", r"how often (?:does|do|will|can|is|are) (?:[\w'§-]+ ){0,4}?(?:try|tries|tried|retry|retries|retried|attempt(?:s|ed)?)"
                r"(?: again)?|(?:tries|try|tried) again|retried|retrying|re-?attempts?|how many (?:times|attempts)"),
    ("rate", r"how many (?:requests|calls)(?: (?:a|each|every|per) (?:second|minute|hour))?"
             r"|(?:requests|calls) (?:a|each|every|per) (?:second|minute|hour)|throttl(?:e|es|ed|ing)"),
    ("body", r"(?:largest|biggest|max(?:imum)?) (?:[\w-]+ )?(?:upload|request body|payload|request size)(?: size)?"
             r"|upload (?:size|limit)|how (?:large|big) (?:[\w'§-]+ ){0,3}?(?:uploads?|requests?|body|payloads?)"),
    ("replicas", r"how many pods"),
    ("version", r"image tag"),
    ("endpoints", r"(?:which|what) (?:http )?(?:method|verb|path|url)|http (?:method|verb)"
                  rf"|(?:do|does) {_ASKER} call|how (?:do|does|can|would|should) {_ASKER} (?:create|fetch|read|get|retrieve|cancel|delete|withdraw|list)"),
))
#: A question for the name under which something is set.
_ASKS_KEY = re.compile(
    r"(?<![\w-])(?:under (?:what|which) name"
    r"|(?:what|which) (?:is the )?(?:name of the )?(?:(?:config(?:uration)?|environment|env) )?"
    r"(?:key|variable|var|setting|option|parameter|property)"
    r"|name of the (?:(?:config(?:uration)?|environment|env) )?(?:key|variable|setting)"
    r"|(?:key|variable|setting|property) (?:that )?(?:holds|sets|controls|configures))(?![\w-])")
#: The kinds whose value stands under a key.
_KEYED = ("version", "port", "timeout", "retries", "rate", "body", "memory", "replicas")
#: What a question wants done with an item, the more telling words first.
_ACTIONS = tuple((action, re.compile(rf"(?<![\w-])(?:{words})(?![\w-])")) for action, words in (
    ("cancel", r"cancel(?:s|led|ling)?|delete[sd]?|withdraws?|remove[sd]?|revoke[sd]?"),
    ("create", r"creates?|add(?:s)?|submits?|make(?:s)? a new|post a new"),
    ("list", r"list(?:s)?"),
    ("read", r"fetch(?:es)?|read(?:s)?|get(?:s)?|retrieves?|look(?:s)? up|view(?:s)?"),
))
_CANCEL_PATH = re.compile(r"cancel|delete|withdraw|remove|revoke", re.I)
#: A question about a prohibition, and the words that say which side of it is asked for.
_BARRED = re.compile(
    r"(?<![\w-])(?:forbidden|barred|banned|prohibited|off[ -]limits|(?:must|may|should|shall|can)(?: §)?(?: ?not| never|n't)"
    r"|not (?:be )?(?:allowed|permitted)|keep(?:s|ing)? (?:[\w'§-]+ ){0,4}?away)(?![\w-])")
_CALLING = re.compile(r"(?<![\w-])(?:call(?:s|ed|ing|ers?)?|invok\w*|reach\w*|talk\w*|contact\w*|depend\w*|connect\w*"
                      r"|off[ -]limits|away)(?![\w-])")
_TOWARDS = re.compile(
    r"(?<![\w-])(?:(?:call(?:ing)?|invok(?:e|ing)|reach(?:ing)?|talk(?:ing)? to|contact(?:ing)?|connect(?:ing)? to"
    r"|depend(?:ing)? (?:up)?on|away from) (?:the )?§|(?:forbidden|barred|banned) callers?"
    r"|§ (?:[\w-]+ ){0,3}?(?:not|never) be (?:directly )?(?:called|invoked|reached|contacted))")
_FROM = re.compile(r"(?:must|may|should|shall|can) § (?:not|never) (?:call|invoke|reach|talk|contact)"
                   r"|§ (?:[\w'-]+ ){0,4}?(?:(?:not|never)(?: be)? (?:allowed to |permitted to )?(?:call|invoke|reach|talk|contact)"
                   r"|(?:barred|banned|forbidden|prohibited) (?:from|to))|(?<![\w-])off[ -]limits (?:to|for) (?:the )?§")
_QUESTION = re.compile(
    r"\s*(?:(?:what|which|who|whom|where|when|why|how|does|do|is|are|can|could|will|would|describe|explain)\b"
    r"|(?:tell|show|give) me\b|(?:under|with|after|at|in|for|to) (?:what|which|whom)\b)", re.I)
#: Kinds that are given only when they are asked for.
ON_REQUEST = ("callers", "setting", "errors")
#: Kinds that are also read from the words of pages and files (``prose``).
_BANS = ("forbidden", "forbidden_callers")
#: Most error codes in one answer, and most files that are read for the words of a question.
MAX_CODES, MAX_FILES_READ = 30, 300
#: The names under which ``conformance`` knows the kinds that are values.
_VALUES = {"version": "version", "timeout": "timeout", "retries": "retries", "rate": "rate",
           "body": "max_body", "memory": "memory_limit", "replicas": "replicas"}
_SINGLE = ("owner", "version", "timeout", "retries", "rate", "body", "memory", "replicas", "setting")
#: Two keys of these kinds may be two settings, so that different values need not disagree.
_BY_KEY = ("timeout", "retries", "setting")
_ENVIRONMENT_NAMES = {"prod": "production", "dev": "development"}
_FILLER = frozenset(
    "a an the of for in on at to is are was be does do has have it its what which who whom when how many much long "
    "service app component and value values current currently now set configured please show me tell about".split())
_ENDPOINT = re.compile(r"(?:(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+)?(/\S*)", re.I)

MAX_TEXT_CHARS = 140
#: The same when the answer would otherwise be cut.
SHORT_TEXT_CHARS = 60
MAX_VALUE_CHARS = 160
MAX_PAGES = 6
#: Characters kept free for what is added when values are left out.
_RESERVE = 300

MEANING = ("This is what the source files say, not what is true. A kind that is not listed was not read or is not stated in a file "
           "that was read; that never means 'none'. Under 'rests_on', 'fixed rule' means that the layer knows this kind of file, "
           "'general rule' that it only knows the notation, and 'text checked' that the quoted text stands on that line; what it "
           "means is the reader's judgement.")
UNSURE_SHARED = "settings that several services load; no file of this service names the key"


# --------------------------------------------------------------------------- the question

@dataclass(frozen=True)
class Question:
    """What a text asks for, as far as it can be read without guessing."""

    service: int | None
    several: tuple[int, ...] = ()       # when the text names more than one service
    kinds: tuple[str, ...] = ()
    environment: str = ""
    is_plain: bool = False              # nothing but the service, a kind and an environment
    key: str = ""                       # a configuration key of the service
    wants_key: bool = False             # asks under which name a value is set
    action: str = ""                    # what is to be done through an endpoint: see ``_ACTIONS``
    mentioned: int | None = None        # the service that a sentence names only by an ordinary word
    about: str = ""                     # the text without the names, for what a code is asked for


def kinds_of(text: str) -> tuple[str, ...]:
    """The kinds that a word or name means: "time limit", "memory_limit", "limits"."""
    flat = " ".join(re.split(r"[\s_-]+", text.strip().lower()))
    return tuple(name for name, title, words in KINDS if flat in (name, title) or re.fullmatch(words, flat))


#: Ends the key of an other name that counts wherever a text says it, not only before "service" or "app".
WHOLE = "\0"
#: Words beside a service's name that say what the page is, not what the service is called.
_KIND_OF_PAGE = re.compile(
    r"\b(?:release|notes|changelog|runbook|readme|reference|guide|overview|manual|operations|configuration|settings|limits"
    r"|architecture|design|decisions?|faq|questions|introduction|history|status|checklist|migration|incidents?|on call)\b")


def understand(known: conformance._Map, text: str, aliases: dict[str, set[int]] | None = None) -> Question:
    """The service, kinds and environment that a query names.

    ``aliases``: other names of services, from the titles of pages (``Sheet.aliases``). A part of a title
    counts only where the text says "... service" or "... app".
    """
    plain = conformance._plain(text).strip()
    whole = known.names.exactly(plain.strip(" ?.!,:;'\""))
    if whole is not None:
        return Question(whole, is_plain=True)
    names = known.names.find(plain)
    found = [(name.start, name.end, name.service) for name in names]
    called = _by_alias(plain, aliases or {}, found)
    found = sorted(found + called)
    services = tuple(dict.fromkeys(service for _, _, service in found))
    rest = plain
    for start, end, _ in reversed(found):
        rest = rest[:start] + " § " + rest[end:]
    rest = " ".join(rest.lower().split())
    wants_key = _ASKS_KEY.search(rest) is not None
    action = next((action for action, pattern in _ACTIONS if pattern.search(rest)), "")
    about = rest
    barred = _barred_kinds(rest)
    kinds, rest = _kinds_in(rest)
    if "callers" in kinds and re.search(r"(?<!\w)(?:called by|who calls|callers?|upstream)", plain.lower()):
        kinds = [kind for kind in kinds if kind not in ("calls", "owner")]
    if wants_key:
        kinds = [kind for kind in kinds if kind in _KEYED] or ["setting"]
    if barred:
        kinds = [kind for kind in kinds if kind not in ("calls", "callers", "owner", *_BANS)] + barred
    if "errors" in kinds:       # "which error for the time limit" asks for the code, not for the limit
        kinds, wants_key = ["errors"], False
    if "endpoints" not in kinds:
        action = ""
    left, environment = [], ""
    for word in re.findall(r"[\w.-]+", rest):
        word = word.strip(".-")
        if sysmap.environment_word(word):
            environment = environment or sysmap.environment_word(word)
        elif word and word not in _FILLER:
            left.append(word)
    if len(services) != 1:
        return Question(None, services, _in_order(kinds), environment)
    service = services[0]
    is_plain, held = not left, {sysmap.key_words(conformance._last_part(fact.key))
                                for fact in known.values.get(service, ())}
    key = next((word for word in left if "_" in (words := sysmap.key_words(conformance._last_part(word))) and words in held), "")
    if key:
        return Question(service, (), ("setting",), environment, len(left) == 1, key)
    if not is_plain and (barred or kinds == ["errors"]):
        is_plain = False
    if not is_plain and not kinds and not called and not any(name.is_strong for name in names):
        return Question(None, services, (), environment, mentioned=service)     # an ordinary word in a sentence
    return Question(service, (), _in_order(kinds), environment, is_plain,
                    wants_key=wants_key and kinds != ["setting"], action=action, about=about)


def _barred_kinds(rest: str) -> list[str]:
    """Which side of a prohibition a text asks for: who must not call §, or whom § must not call."""
    if not _BARRED.search(rest) or not (_CALLING.search(rest) or re.search(r"forbidden|barred", rest)):
        return []
    if _FROM.search(rest):
        return ["forbidden"]
    if _TOWARDS.search(rest):
        return ["forbidden_callers"]
    return ["forbidden", "forbidden_callers"]


def _kinds_in(rest: str) -> tuple[list[str], str]:
    """The kinds that a lower-case text asks for, and the text without the words that ask."""
    by_phrase = []
    for kind, pattern in _PHRASES:
        if pattern.search(rest):
            by_phrase.append(kind)
            rest = pattern.sub(" § " if " §" in pattern.pattern else " ", rest)
    kinds = list(by_phrase)
    for kind, _, words in sorted(KINDS, key=lambda entry: -max(map(len, entry[2].split("|")))):
        if kind not in kinds and re.search(rf"(?<![\w-])(?:{words})(?![\w-])", rest):
            kinds.append(kind)
    exact = [kind for kind in kinds if kind in by_phrase or kind not in ("timeout", "rate", "body", "memory")
             or not re.search(r"(?<![\w-])limits?(?![\w-])", rest)
             or re.search(rf"(?<![\w-])(?:{_without_limit(kind)})(?![\w-])", rest)]
    for _, _, words in KINDS:
        rest = re.sub(rf"(?<![\w-])(?:{words})(?![\w-])", " ", rest)
    return exact or kinds, rest


def _by_alias(plain: str, aliases: dict[str, set[int]], named: list[tuple]) -> list[tuple[int, int, int]]:
    """Places where the text says another name of a service before "service" or "app"."""
    found = []
    for alias in sorted((alias for alias in aliases if alias.endswith(WHOLE)), key=lambda a: (-len(a), a)):
        words = r"\W+(?:the |a |an |our )?".join(map(re.escape, alias.removesuffix(WHOLE).split()))
        for match in re.finditer(rf"(?<![\w-]){words}(?![\w-])", plain, re.I):
            if not any(start < match.end() and match.start() < end for start, end, _ in [*named, *found]):
                found += [(match.start(), match.end(), service) for service in sorted(aliases[alias])]
    aliases = {alias: services for alias, services in aliases.items() if not alias.endswith(WHOLE)}
    if not aliases:
        return found
    named = [*named, *found]
    names = "|".join("[-_ ]+".join(map(re.escape, alias.split())) for alias in sorted(aliases, key=lambda a: (-len(a), a)))
    for match in re.finditer(rf"(?<![\w-])({names})(?=[ -](?:service|app)(?![\w-]))", plain, re.I):
        if any(start < match.end() and match.start() < end for start, end, _ in named):
            continue
        alias = " ".join(re.split(r"[-_ ]+", match[1].lower()))
        found += [(match.start(), match.end(), service) for service in sorted(aliases.get(alias, ()))]
    return found


def asks(text: str) -> bool:
    """Whether a query is worded as a question."""
    return text.rstrip().endswith("?") or _QUESTION.match(text) is not None


def _fit_of(action: str, endpoint: str) -> int:
    """How far an endpoint is from what is to be done: 0 fits."""
    method, _, path = endpoint.partition(" ")
    method, last = method.upper(), path.rstrip("/").rsplit("/", 1)[-1]
    one_item = last.startswith(("{", ":", "<"))
    cancels = _CANCEL_PATH.search(path) is not None
    if action == "create":
        return (1 if one_item or cancels else 0) if method == "POST" else 2
    if action == "read":
        return (0 if one_item else 1) if method == "GET" else 2
    if action == "list":
        return 0 if method == "GET" and not one_item else 2
    if action == "cancel":
        return 0 if method == "DELETE" or method in ("POST", "PUT", "PATCH") and cancels else 2
    return 0


def _without_limit(kind: str) -> str:
    words = next(words for name, _, words in KINDS if name == kind)
    return "|".join(part for part in _alternatives(words) if part != "limits?")


def _alternatives(words: str) -> list[str]:
    """The alternatives of a pattern at its top level."""
    parts, depth, start = [], 0, 0
    for at, char in enumerate(words):
        depth += (char == "(") - (char == ")")
        if char == "|" and not depth:
            parts.append(words[start:at])
            start = at + 1
    return [*parts, words[start:]]


def _in_order(kinds: Iterable[str]) -> tuple[str, ...]:
    wanted = set(kinds)
    return tuple(name for name, _, _ in KINDS if name in wanted)


# --------------------------------------------------------------------------- places

@dataclass
class _Group:
    """The places that give one value."""

    norm: str
    label: str
    facts: list[conformance._Fact] = field(default_factory=list)
    environments: set[str] = field(default_factory=set)         # "" for a place that names none
    unsure: str = ""
    used_at: tuple | None = None        # for a setting that several services load: where this one names its key

    @property
    def places(self) -> set[tuple]:
        return {(fact.root_id, fact.path, fact.line) for fact in self.facts}


def has_map(conn: sqlite3.Connection) -> bool:
    """Whether a scan has built the system map in this state."""
    return conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name IN ('sysmap_fact', 'sysmap_scope')"
                        ).fetchone()[0] == 2


class Sheet:
    """Answers questions about the services of one scan."""

    def __init__(self, conn: sqlite3.Connection, allows: Callable[[int, str], bool] | None = None) -> None:
        """``allows`` limits every answer to some files; services are still known from all."""
        self.conn = conn
        self.allows = allows
        self.known = conformance._Map(conn)
        self.scan_id = store.latest_scan_id(conn)
        self.labels = {row["root_id"]: row["label"] for row in conn.execute("SELECT * FROM root")}
        self.files = {(row["root_id"], row["path"]): row for row in conn.execute(
            "SELECT * FROM item WHERE scan_id = ? AND state = 'captured'", (self.scan_id,))}
        if allows:
            self.files = {place: row for place, row in self.files.items() if allows(*place)}
            for table in (self.known.owners, self.known.endpoints, self.known.ports, self.known.dependencies,
                          self.known.values, self.known.settings):
                for service in list(table):
                    table[service] = [fact for fact in table[service] if allows(fact.root_id, fact.path)]
                    if not table[service]:
                        del table[service]
        self._own: dict[int, set[tuple[int, str]]] = {}
        self._titles: dict[tuple[int, str], int | None] = {}
        self._bans: dict[int, list[tuple[int, conformance._Fact]]] = {}
        self._lines: dict[tuple[int, str], list[str]] = {}
        self._readers: dict[str, readings.Reading | None] = {}
        self._paths: dict[str, str] = {}        # by the place as shown
        self.row_paths: list[str] = []          # the files of the rows of a table (``across``)
        #: Addresses and settings that a file gives to several services at once.
        holders: dict[tuple, set[int]] = defaultdict(set)
        for table in (self.known.dependencies, self.known.values):
            for service, facts in table.items():
                for fact in facts:
                    if not fact.origin and fact.line:
                        holders[(fact.root_id, fact.path, fact.line)].add(service)
        self.shared = {place for place, services in holders.items() if len(services) > 1}
        self._used: dict[tuple[int, str], tuple | None] = {}
        self._best: dict[int, conformance._Fact] = {}       # by the id of the entry made from it
        self.forbidden: dict[int, list[conformance._Fact]] = defaultdict(list)
        for row in conn.execute("SELECT * FROM sysmap_fact WHERE kind = 'forbidden' ORDER BY root_id, path, line"):
            service, target = self.known.group.get(row["service_id"]), self.known.group.get(row["target_id"])
            if service is not None and target is not None and (not allows or allows(row["root_id"], row["path"])):
                self.forbidden[service].append(conformance._Fact(
                    self.name(target), str(target), row["root_id"], row["path"], row["line"], "", target,
                    row["origin"], row["doubt"], row["witness"], row["key"], reading=row["reading"]))

    def name(self, service: int) -> str:
        return self.known.nodes[service]["name"]

    def titles(self) -> Iterable[tuple[int, str, str, int | None]]:
        """(root, path, title, service or None) of every captured page with a heading."""
        rows = self.conn.execute(
            "SELECT i.root_id, i.path, p.heading_path, MIN(p.ord) FROM item i JOIN doc_text d ON d.sha256 = i.sha256"
            " JOIN passage p ON p.doc_text_id = d.doc_text_id WHERE i.scan_id = ? AND i.state = 'captured' AND i.kind = 'doc'"
            " AND p.heading_path <> '' GROUP BY i.root_id, i.path", (self.scan_id,))
        for root_id, path, headings, _ in rows:
            title = headings.split(" > ")[0]
            yield root_id, path, title, conformance._title_service(self.known, title, "", path)

    def aliases(self, text: str) -> dict[str, set[int]]:
        """Other names of services: what the title of a service's page says beside the name.

        A title that sets the other name apart, as in "Solano, the app backend" or "Letter desk (fenwright)", gives
        it whole, under a key that ends with ``WHOLE``.
        """
        short = re.search(r"(?<![\w])(?:service|app)(?![\w])", text, re.I) is not None
        said = f" {' '.join(re.findall(r'\w+', text.lower()))} "
        found: dict[str, set[int]] = defaultdict(set)
        for _, _, title, service in self.titles():
            if service is None:
                continue
            rest = conformance._plain(title)
            whole = self._set_apart(rest)
            if whole and f" {whole} " in said:
                found[whole + WHOLE].add(service)
            if not short:
                continue                        # see ``understand``
            for name in reversed(self.known.names.find(rest)):
                rest = rest[:name.start] + " " + rest[name.end:]
            words = [word for word in re.findall(r"\w+", rest.lower()) if word not in ("the", "a", "an", "service", "app")]
            if len(words) > 1:                  # one word is too ordinary to be a name
                found[" ".join(words)].add(service)
        return found

    def _set_apart(self, title: str) -> str:
        """The other name of a service in a title, two words or more, or ''."""
        names = self.known.names.find(title)
        if len(names) != 1:
            return ""
        before, after = title[:names[0].start].strip(), title[names[0].end:].strip()
        if after[:1] in (",", ":", "(", "-", "\u2013", "\u2014") and not before:
            other = after[1:]
        elif before.endswith(("(", ":", ",", "-", "\u2013", "\u2014")) and after in ("", ")"):
            other = before[:-1]
        else:
            return ""
        words = [word for word in re.findall(r"\w+", other.lower()) if word not in ("the", "a", "an", "our")]
        return " ".join(words) if 2 <= len(words) <= 4 and not _KIND_OF_PAGE.search(" ".join(words)) else ""

    def understood_from(self, text: str, service: int) -> dict:
        """Says so when only the title of a page led from the text to the service; {} when the text names it."""
        plain = conformance._plain(text).strip()
        if self.known.names.exactly(plain.strip(" ?.!,:;'\"")) == service \
                or any(name.service == service for name in self.known.names.find(plain)):
            return {}
        for root_id, path, title, own in self.titles():
            if own == service and self._set_apart(conformance._plain(title)):
                return {"understood_from": f'the title of a page: "{verdicts.one_line(title, 100)}", {self.at(root_id, path, 0)}'}
        return {}

    def named_service(self, text: str) -> int | None:
        """The one service that a query names, also by an ordinary word."""
        question = understand(self.known, text, self.aliases(text))
        return question.service if question.service is not None else question.mentioned

    def name_of_owner(self, service: int) -> str:
        return next((verdicts.one_line(fact.text, 80) for fact in self.known.owners.get(service, ()) if not fact.doubt), "")

    def key_at(self, service: int, fact: conformance._Fact) -> str:
        """The name of the setting on the line of a fact, or ''."""
        place = fact.root_id, fact.path, fact.line
        key = fact.written or next((other.key for other in self.known.values.get(service, ())
                                    if (other.root_id, other.path, other.line) == place), "")
        return conformance._last_part(key) if key else ""

    # ---- one place

    def at(self, root_id: int, path: str, line: int) -> str:
        shown = f"{self.labels[root_id]}/{path}" if len(self.labels) > 1 else path
        shown = verdicts.one_line(shown, 300) + (f":{line}" if line else "")
        self._paths[shown] = path
        return shown

    def served(self, value: object) -> list[str]:
        """The files whose lines are in a finished answer, in its order."""
        return list(dict.fromkeys([*self._served(value), *self.row_paths]))

    def _served(self, value: object) -> list[str]:
        if isinstance(value, dict):
            own = [self._paths[value[key]] for key in ("at", "used_at") if value.get(key) in self._paths]
            value = value.values()
        elif isinstance(value, list):
            own = []
        else:
            return []
        return list(dict.fromkeys([*own, *(path for item in value for path in self._served(item))]))

    def _lines_of(self, place: tuple[int, str]) -> list[str]:
        if place not in self._lines:
            row = self.files.get(place)
            self._lines[place] = ((row and readings._stored_text(self.conn, row["sha256"])) or "").split("\n")
        return self._lines[place]

    def own_files(self, service: int) -> set[tuple[int, str]]:
        """Captured files that are no documents and lie in a folder, or have a name, called like the service."""
        if service not in self._own:
            self._own[service] = self._named_like(service)
        return self._own[service]

    def own_pages(self, service: int) -> set[tuple[int, str]]:
        """Documents that lie in a folder, or have a name, called like the service."""
        return self._named_like(service, pages=True)

    def _named_like(self, service: int, pages: bool = False) -> set[tuple[int, str]]:
        names = {self.known.nodes[node]["norm"] for node, one in self.known.group.items() if one == service}
        roots = {root for root, label in self.labels.items() if sysmap.canonical(label) in names}
        return {place for place, row in self.files.items() if (row["kind"] == "doc") is pages and (
            place[0] in roots or any(sysmap.canonical(part) in names for part in re.split(r"[/.]", place[1])))}

    def use_of(self, service: int, facts: list[conformance._Fact]) -> tuple | None:
        """Where a file of the service names the key under which a shared setting stands."""
        places = {(fact.root_id, fact.path, fact.line) for fact in facts}
        # From the table, because the value of a key may be withheld as a secret while its name is not.
        keys = {row["name"] for place in places for row in self.conn.execute(
            "SELECT n.name FROM sysmap_value v JOIN map_node n ON n.node_id = v.node_id"
            " WHERE v.root_id = ? AND v.path = ? AND v.line = ?", place)}
        for key in sorted(keys):
            if (service, key) not in self._used:
                pattern = re.compile(rf"(?<![\w.-]){re.escape(key)}(?![\w-])")
                self._used[service, key] = next(
                    ((*place, number) for place in sorted(self.own_files(service))
                     for number, line in enumerate(self._lines_of(place), start=1)
                     if key in line and pattern.search(line) and (*place, number) not in places), None)
            if self._used[service, key]:
                return self._used[service, key]
        return None

    def _text_at(self, fact: conformance._Fact, most: int = MAX_TEXT_CHARS) -> str:
        """The file's own line, cut around the value."""
        lines = self._lines_of((fact.root_id, fact.path))
        if not 0 < fact.line <= len(lines):
            return ""
        line = " ".join(verdicts.strip_controls(lines[fact.line - 1]).split())
        if len(line) > most:
            middle = max(line.find(fact.text), 0)
            start = max(0, min(middle - most // 3, len(line) - most))
            line = line[start:start + most]
        return verdicts.one_line(line, most)

    def shorten(self, entry: dict) -> None:
        """Cut the quoted line of an entry further."""
        if len(entry.get("text", "")) > SHORT_TEXT_CHARS and id(entry) in self._best:
            entry["text"] = self._text_at(self._best[id(entry)], SHORT_TEXT_CHARS)

    def _reading(self, fact: conformance._Fact) -> readings.Reading | None:
        if fact.reading not in self._readers:
            self._readers[fact.reading] = readings.by_ident(self.conn, fact.reading) if fact.reading else None
        return self._readers[fact.reading]

    def _rests_on(self, facts: list[conformance._Fact]) -> str:
        """Who says that this line gives this value."""
        parts = []
        if any(fact.origin == "declared" for fact in facts):
            parts.append("declared as the original")
        if any(not fact.origin for fact in facts):
            parts.append("fixed rule")
        if any(fact.origin == "words" for fact in facts):
            parts.append("read from the words of the line, fixed rule")
        read = next((fact for fact in facts if fact.origin == "proposed"), None)
        if read is not None:
            reading = self._reading(read)
            who = verdicts.show_name(reading.reader) if reading else "an assisted reader"
            parts.append(f"read by {who}, text checked")
            unit = reading.unit_stated_by_reader if reading else ""
            if unit:
                parts.append(f"unit {verdicts.show_name(unit)} not shown on the line")
        if not parts:
            parts.append("general rule")
        return "; ".join(parts)

    # ---- the facts of a kind

    def _value(self, kind: str, fact: conformance._Fact) -> tuple[str, str]:
        """(value as shown with its unit, comparable form)."""
        if kind == "endpoints":                 # ``/crates/:no`` and ``/crates/{no}`` are one path
            return fact.text, re.sub(r"/:[A-Za-z_]\w*", "/{}", fact.norm)
        if kind not in _VALUES:
            return fact.text, fact.norm
        name = _VALUES[kind]
        if name in ("memory_limit", "max_body") and fact.key == name and not fact.norm.isdigit():
            return fact.text, fact.norm
        try:
            atom = conformance._fact_atom(name, fact)
        except ValueError:
            atom = None
        if atom is None:
            return fact.text, fact.norm
        return conformance._with_noun(name, atom), atom.norm

    # ---- what the words of files say

    def title_service(self, place: tuple[int, str]) -> int | None:
        """The service that the first heading of a page is about."""
        if place not in self._titles:
            row = self.conn.execute(
                "SELECT p.heading_path FROM item i JOIN doc_text d ON d.sha256 = i.sha256"
                " JOIN passage p ON p.doc_text_id = d.doc_text_id WHERE i.scan_id = ? AND i.root_id = ? AND i.path = ?"
                " AND p.heading_path <> '' ORDER BY d.doc_text_id DESC, p.ord LIMIT 1", (self.scan_id, *place)).fetchone()
            self._titles[place] = None if row is None else conformance._title_service(
                self.known, row[0].split(" > ")[0], "", place[1])
        return self._titles[place]

    def subject_of(self, place: tuple[int, str]) -> int | None:
        """The service that a file belongs to: by its title, else by a folder or its own name."""
        row = self.files[place]
        if row["kind"] == "doc" and (service := self.title_service(place)) is not None:
            return service
        parts = place[1].split("/")
        for part in [parts[-1].split(".")[0], *reversed(parts[:-1]), self.labels[place[0]]]:
            if (service := self.known.names.exactly(part)) is not None:
                return service
        return None

    def naming(self, service: int) -> list[tuple[int, str]]:
        """The service's own files, then the other captured files that hold its name."""
        words = {tuple(re.findall(r"\w+", self.known.nodes[node]["norm"]))
                 for node, one in self.known.group.items() if one == service}
        expression = " OR ".join('"' + " ".join(name) + '"' for name in sorted(words) if name)
        found = dict.fromkeys([*sorted(self.own_files(service)), *sorted(self.own_pages(service))])
        if expression:
            for row in self.conn.execute(
                    "SELECT DISTINCT i.root_id, i.path FROM passage_fts JOIN body b ON b.body_id = passage_fts.rowid"
                    " JOIN passage p ON p.body_hash = b.body_hash JOIN doc_text d ON d.doc_text_id = p.doc_text_id"
                    " JOIN item i ON i.sha256 = d.sha256 AND i.scan_id = ? AND i.state = 'captured'"
                    " WHERE passage_fts MATCH ? LIMIT ?", (self.scan_id, expression, MAX_FILES_READ)):
                if (row["root_id"], row["path"]) in self.files:
                    found[row["root_id"], row["path"]] = None
        return list(found)[:MAX_FILES_READ]

    def bans(self, service: int) -> list[tuple[int, conformance._Fact]]:
        """(caller, fact) for what the words of files forbid and that concerns the service."""
        if service not in self._bans:
            found = []
            for place in self.naming(service):
                lines, subject = self._lines_of(place), self.subject_of(place)
                text = "\n".join(lines)
                is_doc = self.files[place]["kind"] == "doc"
                for ban in [*prose.prohibitions(lines, is_doc, self.known.names.find, subject),
                            *prose.denying_policies(place[1], text, self.known.names.find)]:
                    if service in (ban.caller, ban.callee):
                        found.append((ban.caller, conformance._Fact(
                            self.name(ban.callee), str(ban.callee), *place, ban.line, "", ban.callee,
                            origin="words", doubt=ban.doubt)))
            self._bans[service] = found
        return self._bans[service]

    def _with_words(self, service: int, kind: str, facts: list[conformance._Fact]) -> list[conformance._Fact]:
        """The map's prohibitions and those that the words of files state."""
        stated = {(fact.root_id, fact.path, fact.line, fact.node_id) for fact in facts}
        if kind == "forbidden":
            return facts + [fact for caller, fact in self.bans(service)
                            if caller == service and (fact.root_id, fact.path, fact.line, fact.node_id) not in stated]
        stated = {(fact.root_id, fact.path, fact.line, fact.node_id) for fact in facts}
        return facts + [replace(fact, text=self.name(caller), norm=str(caller), node_id=caller)
                        for caller, fact in self.bans(service)
                        if fact.node_id == service and (fact.root_id, fact.path, fact.line, caller) not in stated]

    def errors(self, service: int, about: str) -> list[dict]:
        """The error codes near the service, those that speak of what is asked first."""
        own = self.own_files(service)
        wanted = [prose.SUBJECTS[name][0] for name in prose.subjects_of(about)]
        names = {self.known.nodes[node]["norm"] for node, one in self.known.group.items() if one == service}
        named = re.compile(rf"(?<![\w-])(?:{'|'.join('[-_ ]?'.join(map(re.escape, n.split('-'))) for n in sorted(names))})(?![\w-])", re.I)
        found: dict[str, list] = {}
        for place in self.naming(service):
            kind = self.files[place]["kind"]
            whole = place in own or self.subject_of(place) == service
            lines = self._lines_of(place)
            if generic._is_tooling(place[1]):
                continue
            for code, line, words in prose.error_codes(lines, "doc" if kind == "doc" else kind):
                if not whole and not named.search(words):
                    continue
                score = sum(bool(pattern.search(f"{code} {words}")) for pattern in wanted)
                rank = (-score, kind == "doc", place, line)
                if code not in found:
                    found[code] = [rank, place, line, words, {(place, line)}]
                else:
                    found[code][4].add((place, line))
                    if rank < found[code][0]:
                        found[code][:4] = [rank, place, line, words]
        entries = []
        for code, (_, place, line, words, places) in sorted(found.items(), key=lambda item: (item[1][0], item[0])):
            text = " ".join(verdicts.strip_controls(words).split())
            start = max(0, min(text.find(code) - MAX_TEXT_CHARS // 3, len(text) - MAX_TEXT_CHARS))
            entry = {"value": verdicts.one_line(code, 100), "at": self.at(*place, line),
                     "text": verdicts.one_line(text[start:start + MAX_TEXT_CHARS], MAX_TEXT_CHARS)}
            if self.files[place]["kind"] == "doc":
                entry["only_a_page_says_so"] = True
            if len(places) > 1:
                entry["same_in_other_places"] = len(places) - 1
            entries.append(entry)
        return entries

    def _limit_keys(self, service: int, listed: list[conformance._Fact]) -> list[conformance._Fact]:
        """The keys under which a limit was read that are not among the settings, as settings."""
        places = {(fact.root_id, fact.path, fact.line) for fact in listed}
        plain = {"", *_VALUES.values(), *(name for names in conformance._SETTINGS_OF.values() for name in names)}
        found = []
        for kind in ("timeout", "retries", "rate", "body", "memory"):
            for fact in self.facts_of(service, kind):
                place = fact.root_id, fact.path, fact.line
                key = fact.written or fact.key
                if place not in places and key not in plain:
                    places.add(place)
                    found.append(replace(fact, key=key, text=self._value(kind, fact)[0]))
        return found

    def facts_of(self, service: int, kind: str) -> list[conformance._Fact]:
        """The map's facts of one kind, with those that only the name of a key suggests marked by a doubt."""
        known = self.known
        if kind == "errors":
            return []                           # no facts of the map: see ``errors``
        if kind == "forbidden_callers":
            return [replace(fact, text=self.name(caller), norm=str(caller), node_id=caller)
                    for caller, facts in self.forbidden.items() if caller != service
                    for fact in facts if fact.node_id == service]
        if kind == "callers":
            return [replace(fact, text=self.name(caller), norm=str(caller), node_id=caller)
                    for caller, facts in known.dependencies.items() if caller != service
                    for fact in facts if fact.node_id == service]
        table = {"owner": known.owners, "port": known.ports, "calls": known.dependencies, "forbidden": self.forbidden,
                 "endpoints": known.endpoints, "setting": known.values}.get(kind)
        if table is not None:
            facts = list(table[service]) if service in table else []
            if kind == "setting":
                facts += self._limit_keys(service, facts)
            if kind == "owner" and service in known.owners:
                facts = [replace(fact, doubt="only the line of CODEOWNERS for everything covers the service")
                         if not fact.origin and (fact.root_id, fact.path, fact.line) in known.catch_all
                         and fact.root_id not in known.single_service_roots else fact for fact in facts]
            return facts
        name = _VALUES[kind]
        wanted = conformance._SETTINGS_OF.get(name, (name,))
        facts = [fact for fact in known.settings.get(service, ()) if fact.key in wanted]
        places = {(fact.root_id, fact.path, fact.line) for fact in facts}
        pattern = conformance._VALUE_KEYS.get(name)
        meant = {sysmap.key_words(conformance._last_part(fact.written)) for fact in facts if fact.written}
        for fact in known.values.get(service, ()) if pattern else ():
            words = sysmap.key_words(fact.key)
            if (fact.root_id, fact.path, fact.line) in places or not pattern.search(words) \
                    or conformance._OTHER_SUBJECT.search(words):
                continue
            if conformance._fact_atom(name, fact) is None:
                if fact.text.strip().isdigit():
                    reading = self._reading(fact) if fact.reading else None
                    unit = reading.unit_stated_by_reader if reading else ""
                    stated = replace(fact, text=f"{fact.text.strip()} {unit}")
                    facts.append(stated if unit and conformance._fact_atom(name, stated)
                                 else replace(fact, doubt="the file gives no unit"))
                continue
            same = sysmap.key_words(conformance._last_part(fact.key)) in meant
            doubt = "" if same or not facts else "only the name of the key suggests this"
            facts.append(replace(fact, doubt=fact.doubt or doubt))
        return facts

    def _label(self, kind: str, fact: conformance._Fact) -> str:
        if kind == "setting":
            return fact.key
        key = fact.written or (fact.key if fact.key not in _VALUES.values() else "")
        if kind == "version":
            return "version in the API description" if fact.key == "api_version" else ""
        return conformance._last_part(key) if kind in _BY_KEY else ""

    def groups(self, service: int, kind: str, environment: str = "") -> tuple[list[_Group], set[str]]:
        """One group for each value, and the environments that are known when the wanted one is not."""
        facts = self.facts_of(service, kind)
        if kind in _BANS:
            facts = self._with_words(service, kind, facts)
        if environment and facts:
            others = set().union(*(fact.environments for fact in facts))
            facts = conformance._in_environment(facts, [environment])
            if not facts:
                return [], others
        descriptions = {(f.root_id, f.path, f.line) for f in facts if f.key == "api_version"}
        found: dict[tuple, _Group] = {}
        for fact in facts:
            label = self._label(kind, fact)
            if (fact.root_id, fact.path, fact.line) in descriptions:
                label = "version in the API description"
            norm = self._value(kind, fact)[1]
            by_key = sysmap.key_words(label) if kind in _BY_KEY else label
            # One key in two environments is two values, also when they happen to be equal.
            group = found.setdefault((norm, by_key), _Group(norm, label))
            group.facts.append(fact)
            group.environments |= fact.environments or {""}
        for group in found.values():
            certain = [fact for fact in group.facts if not fact.doubt]
            if not certain:
                group.unsure = group.facts[0].doubt
            elif kind in ("calls", "callers", "setting") and all((f.root_id, f.path, f.line) in self.shared for f in certain):
                holder = certain[0].node_id if kind == "callers" else service
                group.used_at = self.use_of(holder, certain)
                group.unsure = "" if group.used_at else UNSURE_SHARED
        if kind in _VALUES:                     # "the file gives no unit" is settled when a reader stated it
            settled = {place for group in found.values() if not group.unsure for place in group.places}
            found = {key: group for key, group in found.items() if not group.unsure or group.places - settled}
        return sorted(found.values(), key=lambda g: self._order(kind, g)), set()

    def _order(self, kind: str, group: _Group) -> tuple:
        declared = any(fact.origin == "declared" for fact in group.facts)
        environments = [e for e in ("prod", "", "staging") if e in group.environments]
        rank = {"prod": 0, "": 1, "staging": 2}.get(environments[0], 3) if environments else 3
        text = group.facts[0].text
        if kind == "endpoints":
            return bool(group.unsure), text.split(" ", 1)[-1], text
        return (bool(group.unsure), not declared, group.label.lower() if kind in _BY_KEY else "", rank, -len(group.places), text)

    def entry(self, kind: str, group: _Group, service: int, with_key: bool = False) -> dict:
        """One value with its best place; ``with_key`` names the setting also where the kind alone would not."""
        own = self.known.names

        def rank(fact: conformance._Fact) -> tuple:
            in_own = any(own.exactly(part) == service for part in [self.labels[fact.root_id], *fact.path.split("/")])
            shows_path = kind != "endpoints" or fact.text.split(" ", 1)[-1] in self._text_at(fact, 10_000)
            return (bool(fact.doubt), fact.origin != "declared", not in_own, not shows_path, not fact.line, fact.origin == "generic", fact.origin == "proposed",
                    fact.path.count("/"), fact.path, fact.line)

        best = min(group.facts, key=rank)
        place = best.root_id, best.path, best.line
        here = [fact for fact in group.facts if (fact.root_id, fact.path, fact.line) == place]
        value = self._value(kind, best)[0]
        if kind in ("calls", "forbidden") and not best.node_id:
            value = "calls no other service"
        made: dict = {"value": verdicts.one_line(value, MAX_VALUE_CHARS) or "(value not shown)"}
        stated = sorted(group.environments - {""}, key=lambda e: (e != "prod", e != "staging", e))
        if stated:
            names = [_ENVIRONMENT_NAMES.get(e, e) for e in stated]
            made["environment"] = ", ".join(names + (["not stated"] if "" in group.environments else []))
        label = group.label or (self.key_at(service, best) if with_key else "")
        if label:
            made["label"] = verdicts.one_line(label, 100)
        made["at"] = self.at(*place)
        text = self._text_at(best)
        if text:
            made["text"] = text
        made["rests_on"] = self._rests_on([fact for fact in here if bool(fact.doubt) == bool(best.doubt)])
        if group.used_at:
            made["used_at"] = self.at(*group.used_at)
        if kind in _BANS and all(self.files.get((f.root_id, f.path), {"kind": ""})["kind"] == "doc" for f in group.facts):
            made["only_a_page_says_so"] = True
        if group.unsure:
            made["unsure"] = verdicts.one_line(group.unsure, 160)
        more = len(group.places) - 1
        if more:
            made["same_in_other_places"] = more
        self._best[id(made)] = best
        return made

    # ---- what the answer says about a kind

    def remark(self, kind: str, groups: list[_Group], service: int) -> str:
        """Whether files disagree; for calls, whether the list is known to be whole."""
        if kind == "calls":
            return self._about_calls(service, groups)
        if kind == "endpoints" and groups:
            return "Only what a file states with method and path; there may be more."
        certain = [group for group in groups if not group.unsure and group.label != "version in the API description"]
        if kind not in _SINGLE:
            return ""
        clashes: dict[str, int] = {}
        for environment in sorted(set().union(*(group.environments for group in certain)) if certain else ()):
            by_key: dict[str, set[str]] = defaultdict(set)
            for group in certain:
                if environment in group.environments:
                    by_key[sysmap.key_words(group.label) if kind in _BY_KEY else ""].add(group.norm)
            most = max(map(len, by_key.values()))
            if most > 1:
                clashes[environment] = most
        if not clashes:
            return ""
        where = ", ".join(f"{_ENVIRONMENT_NAMES.get(e, e) or 'places that name no environment'}: {count} values"
                          for e, count in clashes.items())
        return f"The files disagree ({where}). This layer does not choose; look at the places."

    def _about_calls(self, service: int, groups: list[_Group]) -> str:
        facts = [fact for fact in self.known.dependencies.get(service, ()) if not fact.doubt]
        listed = {fact.norm for fact in facts if fact.witness == "list"}
        sure = {group.norm for group in groups if not group.unsure}
        if listed and listed >= sure:
            return "A file gives this as its list of calls, and no other file adds one."
        if groups and all(not fact.node_id for fact in facts) and facts:
            return "A file says so, and no other file names a call."
        return "Not known to be the whole list: an address in a file shows a call, and a call without one is not seen."

    # ---- pages

    def pages(self, service: int) -> dict[str, list[dict]]:
        """What pages say where a shown finding says that it differs, by kind."""
        kinds: dict[tuple, str] = {}
        for kind, _, _ in KINDS:
            if kind not in ("callers", "forbidden_callers"):
                for fact in self.facts_of(service, kind):
                    kinds.setdefault((fact.root_id, fact.path, fact.line), kind)
        others = {(f.root_id, f.path, f.line) for table in (self.known.settings, self.known.values, self.known.ports)
                  for one, facts in table.items() if one != service for f in facts}
        found: dict[str, dict[tuple, dict]] = defaultdict(dict)
        for row in self.conn.execute(
                "SELECT * FROM finding WHERE type IN ('value_differs', 'contested', 'stale')"
                " AND (detector LIKE 'conformance.%' OR display = 1 AND detector = 'compare.values')"):
            detail = json.loads(row["detail_json"])
            if row["display"] not in (1, 2) and detail.get("hidden_because") != conformance.SHOWN_ELSEWHERE:
                continue
            to_check = row["display"] == 2
            left, right = detail.get("left") or {}, detail.get("right") or {}
            page, source = detail.get("left_at") or {}, detail.get("right_at") or {}
            place = source.get("root_id"), source.get("path"), source.get("line")
            if self.allows and not all(self.allows(at.get("root_id"), at.get("path", "")) for at in (source, page) if at.get("path")):
                continue
            check = detail.get("check", "")
            if check:
                if detail.get("node_id") != service:
                    continue
                kind = {"owner": "owner", "endpoint": "endpoints", "port": "port", "dependencies": "calls"}.get(
                    check) or kinds.get(place, "setting")
            elif row["type"] == "contested" or place not in kinds or place in others:
                continue
            else:
                kind = kinds[place]
            if not page.get("path"):
                continue
            value = verdicts.one_line(str(left.get("raw", "")), MAX_VALUE_CHARS)
            if kind == "calls":
                value = f"does not name {value[3:]}" if value.startswith("no ") else f"names {value}"
            made = {"at": "", "value": value, "_source": place}
            if to_check:
                made["_to_check"] = True
                if detail.get("to_check"):
                    made["why"] = verdicts.one_line(str(detail["to_check"]), MAX_TEXT_CHARS)
            stated = ((detail.get("scope") or {}).get("left") or {}).get("environment") or []
            stated = [stated] if isinstance(stated, str) else stated
            if stated:
                made["environment"] = ", ".join(_ENVIRONMENT_NAMES.get(e, e) for e in stated)
                made["_environments"] = set(stated)
            if check == "config_key":
                made["label"] = "name of the setting"
            for at in self._everywhere(row["left_hash"], page):
                found[kind].setdefault((at, value), {**made, "at": at})
        return {kind: sorted(entries.values(), key=lambda entry: entry["at"]) for kind, entries in found.items()}

    def not_checked(self, service: int) -> dict[str, list[dict]]:
        """What pages say about the service on lines that were not checked, by kind ('' where it is not known)."""
        if not account.built(self.conn, self.scan_id):
            return {}
        found: dict[str, dict[tuple, None]] = defaultdict(dict)
        for row in self.conn.execute(
                "SELECT root_id, path, line, value, kind FROM account WHERE service = ? AND state = ?"
                " ORDER BY root, path, line, start", (self.known.nodes[service]["name"], account.NOT_CHECKED)):
            if self.allows and not self.allows(row["root_id"], row["path"]):
                continue
            found[row["kind"]].setdefault((row["root_id"], row["path"], row["line"], row["value"]))
        # Only the places that can be shown are written out; the others are counted.
        return {kind: [{"at": self.at(*place[:3]), "value": verdicts.one_line(place[3], MAX_TEXT_CHARS),
                        "_page": place[:2]} if number < MAX_PAGES else {"_page": place[:2]}
                       for number, place in enumerate(places)] for kind, places in found.items()}

    def _everywhere(self, body_hash: str, page: dict) -> list[str]:
        """All pages that hold the passage of a finding; the finding itself names one of them."""
        places = [place for place in verdicts.places_of(self.conn, self.scan_id, body_hash) if place.item_kind == "doc"]
        first = next((place for place in places if (place.root_id, place.path) == (page["root_id"], page["path"])
                      and place.start_line <= page.get("line", 0) <= place.end_line), None)
        if first is None:
            return [self.at(page["root_id"], page["path"], page.get("line", 0))]
        offset = page["line"] - first.start_line
        return [self.at(place.root_id, place.path, place.start_line + offset) for place in places]

    def only_on_pages(self, service: int, kind: str, environment: str) -> list[dict]:
        """What readers found on pages about a kind for which no source is known. Nothing confirms it."""
        stored = {"calls": ("dependency",), "endpoints": ("endpoint",), "owner": ("owner",), "port": ("port",)}.get(
            kind) or conformance._SETTINGS_OF.get(_VALUES.get(kind, ""), (_VALUES.get(kind, ""),))
        if not readings.any_imported(self.conn):
            return []
        names = {self.known.nodes[node]["norm"] for node, one in self.known.group.items() if one == service}
        found: dict[str, dict] = {}
        for row in self.conn.execute(
                "SELECT DISTINCT f.root_id, f.path, f.line, f.service, f.kind, f.text, f.norm, f.environment FROM readings_fact f"
                " JOIN item i ON i.root_id = f.root_id AND i.path = f.path AND i.sha256 = f.sha256 AND i.scan_id = ?"
                " AND i.state = 'captured' WHERE f.role = 'statement' AND f.doubt = '' ORDER BY f.root_id, f.path, f.line",
                (self.scan_id,)):
            if self.allows and not self.allows(row["root_id"], row["path"]) or row["service"] not in names or row["kind"] not in stored or not row["text"] \
                    or environment and row["environment"] not in ("", environment):
                continue
            fact = conformance._Fact(row["text"], row["norm"], row["root_id"], row["path"], row["line"], row["kind"])
            value, norm = self._value(kind, fact)
            entry = found.setdefault(f"{norm} {row['environment']}", {
                "value": verdicts.one_line(value, MAX_VALUE_CHARS), "at": self.at(row["root_id"], row["path"], row["line"])})
            if row["environment"]:
                entry["environment"] = _ENVIRONMENT_NAMES.get(row["environment"], row["environment"])
        return list(found.values())[:4]

    # ---- how much was read

    def reading_state(self, service: int) -> str:
        """How many of the service's source files have a current reading."""
        places = self.own_files(service)
        for kind, _, _ in KINDS:
            if kind not in ("callers", "forbidden_callers"):
                places |= {(f.root_id, f.path) for f in self.facts_of(service, kind) if (f.root_id, f.path) in self.files}
        total = len(places)
        about = f"{total} source files name {verdicts.show_name(self.name(service))} in their path or gave a fact here"
        if not readings.any_imported(self.conn):
            return f"{about}; none has a reading by an assisted reader, so only what fixed rules recognise is known."
        done = {tuple(row) for row in self.conn.execute("SELECT DISTINCT root_id, path, sha256 FROM readings_file")}
        read = sum((root, path, self.files[root, path]["sha256"]) in done for root, path in places)
        text = f"{about}; {read} of them have a current reading by an assisted reader"
        return text + ("." if read == total else ", the others are known only as far as fixed rules go.")

    # ---- names

    def nearest(self, text: str, most: int = 6) -> list[dict]:
        """Known services whose name, or the title of whose page, is like the text."""
        flat = sysmap.canonical(" ".join(conformance._plain(text).split()))
        by_norm = {node["norm"]: self.known.group[node_id] for node_id, node in self.known.nodes.items() if node_id in self.known.group}
        words = {word for word in re.findall(r"\w+", text.lower()) if word not in _FILLER and len(word) > 2}
        found: dict[int, dict] = {}
        for norm in difflib.get_close_matches(flat, by_norm, n=most, cutoff=0.6):
            found.setdefault(by_norm[norm], {"service": self.name(by_norm[norm]), "because": "similar name"})
        for norm, service in by_norm.items():
            if words & set(norm.split("-")):
                found.setdefault(service, {"service": self.name(service), "because": "a common word"})
        for root_id, path, title, service in self.titles() if words else ():
            if service is not None and words <= set(re.findall(r"\w+", title.lower())):
                found[service] = {"service": self.name(service), "because": "title of a page",
                                  "title": verdicts.one_line(title, 100), "at": self.at(root_id, path, 0)}
        return sorted(found.values(), key=lambda entry: entry["because"] != "title of a page")[:most]


# --------------------------------------------------------------------------- the answer

def commands(subject: str, kind: str = "") -> str:
    """The two forms in which an agent asks for facts."""
    name = f'"{subject}"' if re.search(r"\s", subject) else subject
    shell = f"kblayer facts {name}" + (f" --kind {kind}" if kind else "")
    return f'{shell} (or kb_facts with subject "{subject}"' + (f' and kind "{kind}")' if kind else ")")


def answer(sheet: Sheet, subject: str, kind: str | None, environment: str | None, cap: int,
           size: Callable[[dict], int], head: dict, skip: int = 0) -> dict:
    """The result of ``api.facts`` on top of ``head``, at most ``cap`` characters by ``size``."""
    known, text = sheet.known, " ".join(verdicts.strip_controls(subject).split())
    from kblayer import across          # imported late: it uses this module

    if text.lower().strip(" \"'") in across.EVERY and known.names.exactly(text) is None:
        kinds = kinds_of(kind) if kind else ()
        if len(kinds) != 1 or kinds[0] not in across.KINDS:
            return {**head, "message": f"For all services give one kind: {', '.join(across.KINDS)}.", "truncated": False}
        wanted = environment and (sysmap.environment_word(environment) or environment.strip().lower())
        return across.table(sheet, kinds[0], wanted or "", cap, size, head, skip=max(0, skip))
    question = understand(known, text, sheet.aliases(text))
    if environment and not (wanted := sysmap.environment_word(environment)):
        wanted = environment.strip().lower()
    elif not environment:
        wanted = question.environment
    if question.service is None:
        return _other_subject(sheet, text, question, cap, size, head)
    service = question.service
    kinds, key = question.kinds, question.key
    if kind:
        question = replace(question, wants_key=False, action="")
        kinds, key = kinds_of(kind), ""
        question = replace(question, about=question.about or text.lower())
        if not kinds:
            kinds, key = ("setting",), kind
    result = {**head, "service": sheet.name(service), **sheet.understood_from(text, service), "meaning": MEANING,
              "read": sheet.reading_state(service)}
    if wanted:
        result["environment"] = _ENVIRONMENT_NAMES.get(wanted, wanted)
        result["about_environment"] = "Values that name no environment are given too; they may hold for all."
    return _fill(sheet, result, service, kinds, key, wanted, cap, size, question)


def _fill(sheet: Sheet, result: dict, service: int, kinds: tuple[str, ...], key: str, environment: str,
          cap: int, size: Callable[[dict], int], question: Question) -> dict:
    """Add the facts, and cut from the end what does not fit."""
    asked = kinds or tuple(name for name, _, _ in KINDS if name not in ON_REQUEST)
    pages = sheet.pages(service)
    unchecked = sheet.not_checked(service)
    blocks, nothing, only_pages, silent = [], [], [], []
    if not kinds and pages.get("setting"):
        asked += ("setting",)                   # only the settings about which a page says something else
    for kind in asked:
        if kind == "errors":
            entries = sheet.errors(service, question.about)
            if entries:
                block = {"kind": _TITLES[kind], "sources": entries[:MAX_CODES],
                         "about": "Codes written near words about errors; choose by the words. Not compared with pages."}
                if len(entries) > MAX_CODES:
                    block["values_left_out"] = len(entries) - MAX_CODES
                blocks.append((kind, block))
            else:
                nothing.append(_TITLES[kind])
                silent.append((kind, set()))
            continue
        groups, others = sheet.groups(service, kind, environment)
        differing = [entry for entry in pages.get(kind, ()) if not environment
                     or not entry.get("_environments") or environment in entry["_environments"]]
        open_lines = [] if key else unchecked.get(kind, [])
        if key:
            wanted = sysmap.key_words(key)
            groups = [group for group in groups if wanted in (
                sysmap.key_words(group.label), sysmap.key_words(conformance._last_part(group.label)))]
            places = set().union(*(group.places for group in groups))
            differing = [entry for entries in pages.values() for entry in entries if entry["_source"] in places]
        elif kind == "setting" and not kinds:
            places = {entry["_source"] for entry in differing}
            groups = [group for group in groups if group.places & places]
        if not groups and not (differing and not key):
            if kinds or kind not in _BANS:      # few files say it, so its absence is no news
                nothing.append(_nothing(kind, others, key))
                if kinds:
                    silent.append((kind, others))
                claims = [] if key or others else sheet.only_on_pages(service, kind, environment)
                if claims:
                    only_pages.append({"kind": _TITLES[kind], "pages": claims})
            if open_lines:          # no source, but pages say something that was not checked
                block = {"kind": _TITLES[kind], "sources": [],
                         "about": "No source read so far states it; these lines were not checked."}
                _add_pages(block, "pages_not_checked", open_lines)
                blocks.append((kind, block))
            continue
        if question.action and kind == "endpoints":
            groups = sorted(groups, key=lambda group: _fit_of(question.action, group.facts[0].text))
        block: dict = {"kind": _TITLES[kind], "sources": [sheet.entry(kind, group, service, question.wants_key) for group in groups]}
        remark = sheet.remark(kind, groups, service)
        if remark:
            block["about"] = remark
        _add_pages(block, "pages_that_differ", [e for e in differing if "_to_check" not in e])
        _add_pages(block, "pages_to_check", [e for e in differing if "_to_check" in e])
        _add_pages(block, "pages_not_checked", open_lines)
        blocks.append((kind, block))
    if silent:
        result["no_source"] = _no_source(sheet.name(service), silent, key)
    result["facts"] = [block for _, block in blocks]
    if nothing:
        result["not_found"] = nothing
        result["about_not_found"] = "Not read, or not stated in a file that was read. That is not 'none'."
    if only_pages:
        result["only_pages_say"] = only_pages
        result["about_only_pages"] = "Read on pages; no source file that was read confirms or contradicts it."
    if not kinds:
        result["on_request"] = (f"Settings and callers: {commands(sheet.name(service), 'setting')}, kind callers, or the name of a key "
                                "as the kind. One environment: --environment production.")
    return _fit(sheet, result, blocks, service, key, cap, size)


def _add_pages(block: dict, name: str, entries: list[dict]) -> None:
    if not entries:
        return
    block[name] = [{k: v for k, v in entry.items() if k[0] != "_"} for entry in entries[:MAX_PAGES]]
    if len(entries) > MAX_PAGES:
        block[f"more_{name}"] = len(entries) - MAX_PAGES
        block["all_of_them"] = "kblayer unchecked" if name != "pages_that_differ" else "kblayer alerts"


def _nothing(kind: str, others: set[str], key: str) -> str:
    title = f"a setting named {verdicts.show_name(key)}" if key else _TITLES[kind]
    if others:
        return f"{title} (only for {', '.join(sorted(_ENVIRONMENT_NAMES.get(e, e) for e in others))})"
    return title


_ASKED_AS = {"calls": "what it calls", "callers": "who calls it", "forbidden": "what it must not call",
             "forbidden_callers": "who must not call it", "errors": "an error code",
             "endpoints": "an endpoint", "setting": "a setting"}


def _no_source(name: str, silent: list[tuple[str, set[str]]], key: str) -> str:
    """One line about what was asked and is in no source."""
    things = [f"a setting named {verdicts.show_name(key)}" if key else _ASKED_AS.get(kind) or f"the {_TITLES[kind]}"
              for kind, _ in silent]
    others = sorted({_ENVIRONMENT_NAMES.get(e, e) for _, found in silent for e in found})
    elsewhere = f" It is stated only for {', '.join(others)}." if others else ""
    return (f"For {verdicts.show_name(name)}, no source file read so far states {' or '.join(things)}"
            f"{' for this environment' if others else ''}.{elsewhere}")


def _make_compact(block: dict) -> None:
    """A list without quoted lines, and with the ground said once when it is the same for all."""
    for entry in block["sources"]:
        entry.pop("text", None)
    block["quoted_lines_left_out"] = True
    grounds = {entry["rests_on"] for entry in block["sources"]}
    if len(grounds) == 1:
        block["all_rest_on"] = grounds.pop()
        for entry in block["sources"]:
            del entry["rests_on"]


def _fit(sheet: Sheet, result: dict, blocks: list[tuple[str, dict]], service: int, key: str, cap: int,
         size: Callable[[dict], int]) -> dict:
    """First the quoted lines of long lists go, then all are cut shorter, then whole kinds go from the end, then values."""
    result["truncated"] = False
    if size(result) <= cap:
        return result
    for claim in result.get("only_pages_say", ()):
        claim["pages"] = claim["pages"][:2]
    for most in (3, 1):
        if size(result) <= cap:
            return result
        for _, block in blocks:
            for name in ("pages_not_checked", "pages_to_check", "pages_that_differ"):
                if len(block.get(name, ())) > most:
                    block[f"more_{name}"] = block.get(f"more_{name}", 0) + len(block[name]) - most
                    block[name] = block[name][:most]
                    block["all_of_them"] = "kblayer unchecked"
    for least in (4, 2):
        for kind, block in blocks:
            if kind in ("endpoints", "calls", "callers", "setting") and len(block["sources"]) >= least \
                    and "quoted_lines_left_out" not in block:
                _make_compact(block)
        if size(result) <= cap:
            return result
    for _, block in blocks:
        for entry in block["sources"]:
            sheet.shorten(entry)
    if size(result) <= cap:
        return result
    for kind, block in blocks:                  # a list of calls is worth more whole than explained
        if kind in ("calls", "callers"):
            for entry in block["sources"]:
                for name in ("text", "rests_on", "same_in_other_places"):
                    entry.pop(name, None)
            block["grounds_left_out"] = True
    if size(result) <= cap:
        return result
    result["truncated"] = True
    left_out: dict[str, int] = {}
    name = sheet.name(service)
    while len(blocks) > 1 and size(result) + _RESERVE > cap:
        kind, block = blocks.pop()
        result["facts"].pop()
        left_out = {kind: len(block["sources"]), **left_out}
        result["left_out"] = left_out           # kind, as the command takes it, and number of values
        result["for_the_rest"] = f"{commands(name, next(iter(left_out)))}; the same for each kind under 'left_out'."
    kind, block = blocks[-1]
    total = len(block["sources"])
    dropped: list[str] = []
    while len(block["sources"]) > 1 and size(result) + _RESERVE + sum(len(one) + 4 for one in dropped[-25:]) > cap:
        dropped.append(block["sources"].pop().get("label", ""))
    missing = total - len(block["sources"])
    if missing and kind == "errors":
        block["values_left_out"] = block.get("values_left_out", 0) + missing
    elif missing:
        block["values_left_out"] = missing
        labels = sorted(dict.fromkeys(filter(None, dropped[-25:])))
        if kind == "setting" and labels:
            block["keys_left_out"] = labels
        block["ask"] = ("give one environment, or the name of a key as the kind: " if kind == "setting" else "give one environment: ") \
            + commands(name, "KEY" if kind == "setting" else kind)
    return result


def _other_subject(sheet: Sheet, text: str, question: Question, cap: int, size: Callable[[dict], int], head: dict) -> dict:
    """A team, an endpoint, several services, or nothing that is known."""
    known = sheet.known
    result = {**head, "asked": verdicts.one_line(text, 200)}
    if len(question.several) > 1:
        return {**result, "message": "The subject names several services; ask for one of them.",
                "services": [sheet.name(service) for service in question.several[:20]], "truncated": False}
    match = _ENDPOINT.fullmatch(text)
    entries: list[dict] = []
    if match:
        method, wanted = (match[1] or "").upper(), sysmap.endpoint_norm(match[1] or "GET", match[2])
        for service in known.endpoints:
            for group in sheet.groups(service, "endpoints")[0]:
                one = group.norm if method else "GET " + group.norm.split(" ", 1)[-1]
                if one == wanted or conformance._same_below_prefix(one, wanted):
                    entries.append({"service": sheet.name(service), **sheet.entry("endpoints", group, service)})
        about = "Services that offer it, as far as a file that was read says so."
    else:
        keys = {known.teams.key(team) for team in known.teams.find(text)}
        for service in known.owners:
            for group in sheet.groups(service, "owner")[0]:
                if group.norm in keys:
                    entries.append({"service": sheet.name(service), **sheet.entry("owner", group, service)})
        about = "Services that name it as their owner, as far as a file that was read says so."
    if entries:
        entries.sort(key=lambda entry: entry["service"])
        result |= {"meaning": MEANING, "about": about, "services": entries, "truncated": False}
        while len(entries) > 1 and size(result) > cap:
            entries.pop()
            result |= {"truncated": True, "values_left_out": result.get("values_left_out", 0) + 1}
        return result
    result |= {"message": "No known service, owner or endpoint has this name. Nothing was guessed.", "truncated": False}
    near = sheet.nearest(text)
    if near:
        result["nearest"] = near
    names = sorted(sheet.name(service) for service in set(known.group.values()))
    result["known_services"] = names[:40]
    if len(names) > 40:
        result["more_known_services"] = len(names) - 40
    return result


def lead(sheet: Sheet, query: str, cap: int, size: Callable[[dict], int]) -> dict | None:
    """The part of a fact sheet that a search query asks for, or None when it asks for something else.

    A question that names one service and no kind of fact gets a short sheet of that service.
    """
    from kblayer import across          # imported late: it uses this module

    question = understand(sheet.known, query, sheet.aliases(query))
    if question.service is None and not question.several:
        return across.lead(sheet, query, question, cap, size)
    if question.service is None or not (question.is_plain or question.kinds):
        service = question.service if question.service is not None else question.mentioned
        return _short_sheet(sheet, service, question.environment, cap, size) if service is not None and asks(query) else None
    result = {"service": sheet.name(question.service), **sheet.understood_from(query, question.service), "meaning": MEANING}
    if question.environment:
        result["environment"] = _ENVIRONMENT_NAMES.get(question.environment, question.environment)
    filled = _fill(sheet, result, question.service, question.kinds, question.key, question.environment, cap, size, question)
    if not filled["facts"] and not question.kinds:
        return None
    filled.pop("on_request", None)
    filled["all_facts"] = commands(sheet.name(question.service))
    return filled


#: The kinds of a short sheet, and what it keeps of an entry.
_SHORT_KINDS = ("owner", "version", "port", "timeout", "calls")
_SHORT_FIELDS = ("value", "environment", "label", "at", "used_at", "unsure")


def _short_sheet(sheet: Sheet, service: int, environment: str, cap: int, size: Callable[[dict], int]) -> dict | None:
    """Owner, version, port, time limits, calls and the number of pages that differ."""
    blocks, nothing = [], []
    for kind in _SHORT_KINDS:
        groups, _ = sheet.groups(service, kind, environment)
        if not groups:
            nothing.append(_TITLES[kind])
            continue
        entries = [sheet.entry(kind, group, service) for group in groups]
        block = {"kind": _TITLES[kind], "sources": [{k: v for k, v in e.items() if k in _SHORT_FIELDS} for e in entries]}
        if remark := sheet.remark(kind, groups, service):
            block["about"] = remark
        blocks.append(block)
    if not blocks:
        return None
    pages = {entry["at"].rsplit(":", 1)[0] for entries in sheet.pages(service).values() for entry in entries
             if "_to_check" not in entry}
    open_pages = {entry["_page"] for entries in sheet.not_checked(service).values() for entry in entries}
    result = {"service": sheet.name(service), "meaning": MEANING, "facts": blocks, "not_found": nothing,
              "number_of_pages_that_differ": len(pages),
              **({"number_of_pages_with_unchecked_lines": len(open_pages)} if open_pages else {}), "all_facts": commands(sheet.name(service))}
    # Values of the other kinds go before calls, so that the list of calls stays whole.
    while size(result) > cap:
        longest = max((b for b in blocks if b["kind"] != _TITLES["calls"]), key=lambda b: len(b["sources"]), default=None)
        if longest is None or len(longest["sources"]) == 1:
            longest = max(blocks, key=lambda b: len(b["sources"]))
        if len(longest["sources"]) == 1:
            blocks.pop()
        else:
            longest["sources"].pop()
            longest["values_left_out"] = longest.get("values_left_out", 0) + 1
    return result
