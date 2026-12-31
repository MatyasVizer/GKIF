"""Further shapes in which pages state owners, values, endpoints and settings.

``conformance.py`` reads fixed wordings and labelled cells. This module adds the shapes that
real wikis use beside them: lists of services per team, names of teams in every form, whom to
call, tables of caller and callee, values in brackets, columns without a telling head, retries
in words, and endpoints that a page only implies. It makes statements only; ``conformance``
judges them with the same code as its own.

A statement with ``to_check`` is a probable one: a difference from it is stored at level 2
(``display = 2``) with that sentence.
"""

from __future__ import annotations

import re
from dataclasses import replace
from typing import Iterable, Iterator

from kblayer import compare, conformance as c, sysmap

#: Words of a team's name that do not tell teams apart.
GENERIC_TEAM_WORDS = frozenset(
    "sq eng engineering team teams squad crew guild tribe dev developers help support oncall on call".split())
_SUFFIX = r"(?:[-_ ](?:eng|engineering|team|squad|crew|guild|tribe|help|support|oncall|on-call))"
#: Team names that only a page writes, in forms that can be nothing else.
_PAGE_TEAM = re.compile(
    r"(?<![\w/.-])(?:@[\w.-]+/(?P<a>[A-Za-z][\w-]*)|team[-_](?P<b>[A-Za-z][\w-]*)"
    r"|(?P<c>[A-Za-z][A-Za-z0-9]*)[-_]eng(?![\w-])|(?P<d>[A-Z][a-z]+) Engineering(?![\w-]))")
_NOBODY = re.compile(
    r"\b(?:tbd|todo|none|nobody|unknown|unclear|n/?a|see|any|all|every|whoever|shared|same|above|below"
    r"|the|a|an|not|no|yes)\b|[?<>{}]|\d", re.I)

#: Reasons under which a difference is true or unknowable and needs nobody to look.
QUIET = frozenset((
    "the same value is shown as another statement",
    "the page lies in the folder of one deployment, and the value is from another one",
    "CODEOWNERS names people, the document a team",
))
UNKNOWN_TEAM = "the page names an owner that no source knows"
CALL = "the page says whom to call; the owner is {owner} now"
UNSURE_TIME = "the sentence may not speak about the present"
OTHER_NAME = "neither the name nor the value shows that it is the same setting"
TYPE_ONLY = "only the type of the values says what the column holds"


def level(detail: dict) -> int:
    """``display`` of a finding: 1 certain, 2 to check, 0 nothing to look at."""
    reason = detail.get("hidden_because")
    if not reason:
        return 2 if detail.get("to_check") else 1
    return 0 if reason in QUIET or reason == c.SHOWN_ELSEWHERE or reason == c.atoms.LOOSE_NOTATION else 2


# --------------------------------------------------------------------------- teams

def _words_of(name: str) -> list[str]:
    name = name.strip().rsplit("/", 1)[-1].lstrip("@#").split("@")[0]
    return [word for word in re.split(r"[-_ .]+", name.lower()) if word]


def core(name: str) -> str:
    """"south" for ``south-eng``, "South Engineering", ``@x/south``, ``#south-help``, south-eng@x.example."""
    words = _words_of(name)
    kept = [word for word in words if word not in GENERIC_TEAM_WORDS]
    return "-".join(kept or words)


class Roster:
    """Every team that a source or a page names, by the word that tells it from the others."""

    def __init__(self, known, texts: Iterable[str]) -> None:
        owners = [node["name"] for node in known.nodes.values() if node["type"] == "owner"]
        owners += [fact.text for facts in known.owners.values() for fact in facts]
        services = {node["norm"] for node in known.nodes.values() if node["type"] == "service"}
        self.cores = {core(owner) for owner in owners}
        for text in texts:
            for match in _PAGE_TEAM.finditer(text):
                name = core(next(group for group in match.groups() if group))
                if len(name) > 2 and sysmap.canonical(name) not in services \
                        and not _NOBODY.fullmatch(name) and name not in GENERIC_TEAM_WORDS:
                    self.cores.add(name)
        self.cores = {name for name in self.cores if len(name) > 1 and sysmap.canonical(name) not in services}
        names = "|".join("[-_ ]".join(map(re.escape, name.split("-")))
                         for name in sorted(self.cores, key=lambda n: (-len(n), n)))
        self.pattern = re.compile(
            rf"(?<![\w/.-])(?P<pre>@[\w.-]+/|#|(?:team|squad|sq|crew|guild|tribe)[-_ ])?(?P<core>{names})(?![A-Za-z0-9])"
            rf"(?P<post>{_SUFFIX}{{0,2}})(?P<mail>@[\w.-]*\w)?(?![\w-])", re.I) if names else None

    def find(self, plain: str, start: int = 0, end: int | None = None,
             bare_in_any_case: bool = False) -> list[re.Match[str]]:
        """Mentions of teams. A bare word counts in prose only when it is written as a name."""
        if self.pattern is None:
            return []
        found = []
        for match in self.pattern.finditer(plain, start, len(plain) if end is None else end):
            bare = not (match["pre"] or match["post"] or match["mail"])
            if bare and not bare_in_any_case and not match["core"][0].isupper():
                continue
            found.append(match)
        return found

    def one(self, plain: str, start: int, end: int, bare_in_any_case: bool = True) -> re.Match[str] | None:
        """The one team that a cell names, however often."""
        found = self.find(plain, start, end, bare_in_any_case)
        return found[0] if found and len({core(m.group()) for m in found}) == 1 else None


def looks_like_team(raw: str) -> bool:
    """A short name where an owner is expected: "East", "east-ops", "Data Platform"."""
    text = " ".join(raw.split()).strip(" .")
    return bool(text) and len(text.split()) <= 3 and not _NOBODY.search(text) \
        and re.fullmatch(r"[@#]?[A-Za-z][\w@./ &-]*", text) is not None \
        and (text[0].isupper() or bool(re.search(r"[-_@#/]", text)))


def is_team_form(raw: str) -> bool:
    """Whether a name is written as teams are, and not as a person: "East", "east-ops", "Data Platform Team"."""
    words = raw.split()
    return looks_like_team(raw) and (len(words) == 1 or words[-1].strip(".").lower() in GENERIC_TEAM_WORDS)


def same_team(roster: Roster, stated: list[str], facts: list) -> bool:
    theirs = {core(fact.text) for fact in facts}
    cores = [core(one) for one in stated]
    if len(theirs) != len({" ".join(_words_of(fact.text)) for fact in facts}):
        return False                    # two owners of the sources differ only in a generic word
    return bool(set(cores) & theirs)


def split_by_head(plain: str, start: int, end: int, head: str) -> list[tuple[int, int, set[str]]]:
    """"10 s / 25 s" under a head such as "Prod / Staging": one part for each environment."""
    heads, text = head.split("/"), plain[start:end]
    if len(heads) != 2 or text.count("/") != 1:
        return []
    left, right = (set(compare.environments(half)) for half in heads)
    if not left or not right or left == right:
        return []
    cut = start + text.index("/")
    return [(start, cut, left), (cut + 1, end, right)]


def says_no_retry(raw: str) -> bool:
    return bool(_NEVER_RETRIES.fullmatch(raw) or _WHY_NOT.fullmatch(raw)
                or re.fullmatch(r"makes?\s+no\s+(?:outgoing\s+)?calls\s*\.?", raw, re.I))


# --------------------------------------------------------------------------- patterns

_PAST = re.compile(
    r"\b(?:was|were|had|used\s+to|formerly|previously|originally|until|no\s+longer"
    r"|will|would|planned|proposed|example|suppose)\b", re.I)
_OWNS = re.compile(
    r"\s*(?:,\s*)?(?:also\s+|now\s+)?(?:looks?\s+after|owns?|maintains?|operates?|runs?|takes?\s+care\s+of"
    r"|is\s+(?:responsible\s+for|in\s+charge\s+of|the\s+owner\s+of))\s+(?:the\s+)?(?:services?\s+)?", re.I)
_BELONGS = re.compile(
    r"\s*(?:\)\s*)?(?:,\s*)?(?:(?:both\s+|all\s+)?belongs?\s+to|(?:is|are)\s+(?:(?:owned|maintained|looked\s+after|run|operated)\s+by"
    r"|with|in\s+the\s+hands\s+of))\s+(?:the\s+)?", re.I)
_BELONGS_TO = re.compile(r"\b(?:belongs?\s+to|(?:is\s+|are\s+)?(?:looked\s+after|run)\s+by)\s+(?:the\s+)?", re.I)
_TO_WAKE = re.compile(
    r"\b(?:page|call|wake(?:\s+up)?|ask|escalate(?:\s+(?:it|this))?\s+to|contact|ping|notify|alert|phone|raise\s+it\s+with)\s+"
    r"(?:the\s+)?(?:on[- ]call\s+(?:of|for|in)\s+)?", re.I)
_SERVICES_OF = re.compile(r"\s+services?\b\s*(?:[:(\u2013\u2014-]|are\b)?\s*", re.I)
_LIST_MARK = re.compile(r"[ \t]*(?:[-*+]|\d{1,3}[.)])?[ \t]*(?:\[[ xX]\][ \t]*)?")

_OBJECT = r"(?!\s+(?:if|when|unless|except|on|for|more|after|before|until)\b)"
#: "does not retry failed writes" is a rule about some calls; "never retries a transfer" is about all.
_NEVER_RETRIES = re.compile(
    r"\b(?:never\s+retr(?:y|ies)" + _OBJECT +
    r"|(?:does\s+not|doesn't|do\s+not|don't)\s+retry" + _OBJECT + r"(?=\s*(?:[.;,:)]|$))"
    r"|makes?\s+no\s+retr(?:y|ies)|there\s+are\s+no\s+retries|(?:the\s+)?(?:absence|lack)\s+of\s+retries)\b", re.I)
_WHY_NOT = re.compile(r"\bwhy\s+(?:does|do|is)\b[^?.]{0,60}?\b(?:not|never|no)\s+retr(?:y|ies|ied)\b", re.I)
_RETRIED = re.compile(
    rf"\b(?:(?:are|is|get|gets|be)\s+retried|retr(?:y|ies|ied)(?=\s+(?:up\s+to|at\s+most|a\s+maximum)))"
    rf"\s+(?:(?:up\s+to|at\s+most|a\s+maximum\s+of)\s+)?(?P<n>{c._NUMBER})\s+times\b", re.I)
#: Words of ``conformance._NOT_PRESENT`` that may as well speak of the present.
_MAYBE_PRESENT = re.compile(r"\b(?:since|once)\b", re.I)
_UNIT = r"(?:ms|s|sec|seconds?|milliseconds?|minutes?|min)"
_DURATION = rf"\d+(?:\.\d+)?[ -]?{_UNIT}(?![\w-])"
_BUDGET = re.compile(rf"(?<![\w.])(?P<n>{_DURATION})[ -](?:time[ -]?)?(?:budget|timeout|deadline|limit)\b", re.I)
_GIVES_UP = re.compile(
    rf"\b(?:gives?\s+up\s+after|times?\s+out\s+after|may\s+(?:work|run|take)\s+(?:for\s+)?(?:up\s+to\s+)?"
    rf"|waits?\s+(?:for\s+)?(?:up\s+to|at\s+most))\s*(?P<n>{_DURATION})", re.I)
_BRACKET = re.compile(r"\s*\(\s*(?P<v>[^()]{1,24}?)\s*\)")
_NOT_A_LIMIT = re.compile(
    r"\b(?:p\d\d|latency|response\s+time|observed|average|mean|median|actual|typical|retention|interval|delay"
    r"|back-?off|ttl|window|lag|age|uptime|sla|slo|since|took|duration|period|every|frequency|schedule|expiry"
    r"|cache|refresh|poll\w*|ack\w*|grace|warm-?up|start-?up|cold)\b", re.I)
_CALL_HEAD = re.compile(
    r"\b(?:page[ds]?|paging|contact|on[- ]?call|whom?\s+to\s+(?:call|page|ask)|call|escalat\w*|ask|wake)\b", re.I)
_RELATION_HEAD = re.compile(r"\b(?:calls?|called|uses?|used|depends|consum\w*|clients?|callers?|review\w*"
                            r"|notif\w*|backup|previous\w*|former\w*|upstreams?|downstream)\b", re.I)
_SHEET_HEAD = re.compile(r"\b(?:error|code|alert|symptom|alarm|incident)\b", re.I)


# --------------------------------------------------------------------------- the reader

class Extra:
    """The further statements of one passage."""

    def __init__(self, reader) -> None:
        self.reader = reader
        self.known = reader.known
        self.plain = reader.plain
        self.place = reader.place
        self.roster: Roster = reader.known.roster

    def read(self, own: list) -> list:
        """``own`` are the statements of ``conformance``; what they already say is not said twice."""
        found: list = []
        if self.place.kind == "table":
            found += self._table(own)
        elif self.place.kind in ("para", "list"):
            found += self._team_section()
            for start, end in self.reader._sentences():
                found += self._sentence(start, end)
        elif self.place.kind == "heading":
            found += self._sentence(0, len(self.plain))
        seen = [(s.check, s.service, s.kind, s.start, s.end) for s in own]
        kept = []
        for one in found:
            if any(check == one.check and service == one.service and start < one.end and one.start < end
                   for check, service, _, start, end in seen):
                continue
            seen.append((one.check, one.service, one.kind, one.start, one.end))
            kept.append(one)
        return kept

    def _make(self, check: str, service: int, how: str, label: str, start: int, end: int, **extra):
        environments = extra.pop("environments", ())
        return self.reader._statement(check, service, how, label, start, end, environments, **extra)

    def _owner(self, service: int, how: str, mention: re.Match[str], to_check: str = ""):
        return self._make("owner", service, how, "owner", *mention.span(), to_check=to_check)

    def _names(self, start: int, end: int) -> list:
        return self.known.names.find(self.plain, start, end)

    def _only_services(self, start: int, end: int) -> list:
        """The names of a cell or item that says nothing but names of services."""
        names = self._names(start, end)
        return names if names and not c._leftover(self.plain[start:end], start, names) else []

    def _line(self, position: int) -> str:
        begin = self.plain.rfind("\n", 0, position) + 1
        return self.plain[begin:].partition("\n")[0]

    # ---- prose

    def _team_section(self) -> Iterator:
        """"## South" above a list of services."""
        heading = c._plain(self.place.heading_path.rsplit(" > ", 1)[-1])
        heading = re.sub(r"^\s*(?:services\s+(?:owned\s+by|of)\s+)|\([^)]*\)|(?:'s)?\s+services\s*$|[:\s]+$", " ",
                         heading, flags=re.I).strip()
        team = self.roster.one(heading, 0, len(heading))
        if team is None or heading[:team.start()].strip() or heading[team.end():].strip() \
                or self.place.title_service is not None:
            return
        offset = 0
        for line in self.plain.split("\n"):
            begin = offset + _LIST_MARK.match(line).end()
            offset += len(line) + 1
            names = self._names(begin, offset - 1)
            if names and names[0].start - begin <= 1:
                run = self.reader._run_of_names(begin, offset - 1) or names[:1]
                if re.match(r"\s*(?:$|[:(\u2013\u2014.,]|- )", self.plain[run[-1].end:offset - 1]):
                    for name in run:
                        yield replace(self.reader._statement("owner", name.service, "heading", "owner",
                                                             name.start, name.end), raw=team.group())

    def _sentence(self, start: int, end: int) -> list:
        sentence = self.plain[start:end]
        found = list(self._unclear(start, end))
        if _PAST.search(re.sub(r"\S*@\S+|https?://\S+", " ", sentence)):
            if _NEVER_RETRIES.search(sentence) or _RETRIED.search(sentence) or _GIVES_UP.search(sentence):
                at = start
                self.reader._skip("not about the present state", "value", at)
            return found
        return found + [*self._owners(start, end), *self._retries(start, end),
                        *self._durations(start, end), *self._brackets(start, end),
                        *self._implied(start, end)]

    def _unclear(self, start: int, end: int) -> Iterator:
        """A fixed wording in a sentence that ``conformance`` drops for a word that may not mean the past."""
        sentence = self.plain[start:end]
        words = c._NOT_PRESENT.findall(sentence)
        if not words or not all(_MAYBE_PRESENT.fullmatch(word) for word in words):
            return
        service = self.reader._subject(start, end)[0]
        if service is None:
            return
        for check, kind, at, stop in self.reader._wordings(start, end):
            yield self._make(check, service, "sentence", kind or check, at, stop, to_check=UNSURE_TIME,
                             kind="rate" if kind.startswith("requests_per_") else kind)

    def _owners(self, start: int, end: int) -> Iterator:
        sentence = self.plain[start:end]
        title = self.place.title_service
        for team in self.roster.find(self.plain, start, end):
            before, after = self.plain[start:team.start()], team.end()
            verb = _OWNS.match(self.plain, after, end)
            listed = self.reader._run_of_names(verb.end(), end) if verb else []
            for name in listed:                             # "South looks after quillfin and osmund"
                yield self._owner(name.service, "sentence", team)
            names = self._names(start, team.start())
            cut = next((m for m in [_BELONGS.search(self.plain, names[-1].end, team.start())] if m), None) if names else None
            if cut and cut.end() == team.start() and not self.plain[names[-1].end:cut.start()].strip():
                run = [names[-1]]                           # "quillfin and osmund belong to South"
                for name in reversed(names[:-1]):
                    if re.fullmatch(r"[\s,]*(?:and\s+)?", self.plain[name.end:run[0].start]):
                        run.insert(0, name)
                for name in run:
                    yield self._owner(name.service, "sentence", team)
            if self.plain[after:after + 2] in ("'s", "\u2019s"):    # "South's quillfin"
                for name in self.reader._run_of_names(after + 2, end):
                    yield self._owner(name.service, "sentence", team)
            marked = _SERVICES_OF.match(self.plain, after, end)
            if marked and re.search(r"\bthe\s+$", before, re.I):    # "the South services (quillfin, osmund)"
                for name in self.reader._run_of_names(marked.end(), end):
                    yield self._owner(name.service, "sentence", team)
            item = _LIST_MARK.match(self.plain, start, end).end()
            rest = self.plain[after:end]
            if item == team.start() and re.match(r"\s*(?::|\u2013|\u2014| - )", rest):   # "- South: quillfin, osmund"
                begin = after + re.match(r"\s*(?::|\u2013|\u2014|-)\s*", rest).end()
                for name in self._only_services(begin, start + len(sentence.rstrip(" .\n"))):
                    yield self._owner(name.service, "list item", team)
            if _BELONGS_TO.search(before) and _BELONGS_TO.search(before).end() == len(before):
                named = {name.service for name in self._names(start, end)}
                service = next(iter(named)) if len(named) == 1 else title if not named else None
                if service is not None:
                    yield self._owner(service, "sentence", team)
                elif not named:
                    self.reader._skip("no single service", "owner", team.start())
            wake = list(_TO_WAKE.finditer(before))
            if wake and wake[-1].end() == len(before) and not c._NEGATED_VERB.search(before[:wake[-1].start()]):
                named = {name.service for name in self._names(start, end)}
                service = next(iter(named)) if len(named) == 1 else title
                if service is not None:
                    yield self._owner(service, "sentence", team, CALL)
                else:
                    self.reader._skip("no single service", "owner", team.start())

    def _subjects(self, start: int, at: int, end: int) -> list[tuple[int, str]]:
        """The services of which a clause speaks: those named before it, the page's, or one behind it."""
        clause = max((m.end() for m in re.finditer(r"[,;]\s*(?:while|but|whereas|and)\b|;", self.plain[start:at])), default=0)
        names = self._names(start + clause, at) or self._names(start, at)
        if names:
            run = [names[-1]]
            for name in reversed(names[:-1]):
                if re.fullmatch(r"[\s,]*(?:and\s+)?", self.plain[name.end:run[0].start]):
                    run.insert(0, name)
            return [(name.service, "sentence") for name in run]
        if self.place.title_service is not None:
            return [(self.place.title_service, "title")]
        named = {name.service for name in self._names(at, end)}
        return [(next(iter(named)), "sentence")] if len(named) == 1 else []

    def _retries(self, start: int, end: int) -> Iterator:
        sentence = self.plain[start:end]
        why = _WHY_NOT.search(self.plain, start, end)
        if why:
            named = {name.service for name in self._names(start, end)}
            service = next(iter(named)) if len(named) == 1 else self.place.title_service
            if service is None:
                self.reader._skip("no single service", "value", why.start())
                return
            yield self._make("value", service, "sentence", "retries", *why.span(), kind="retries",
                             to_check="" if named else "a question on the page presupposes it")
            return
        for match in _NEVER_RETRIES.finditer(self.plain, start, end):
            before = self.plain[start:match.start()]
            if c._OTHER_RETRIER.search(before.rstrip()) or self.reader._is_advice(start, match):
                continue
            listed = re.match(r"\s*:\s*", self.plain[match.end():end])
            subjects = [(name.service, "sentence") for name in
                        self.reader._run_of_names(match.end() + listed.end(), end)] if listed else []
            for service, how in subjects or self._subjects(start, match.start(), end):
                yield self._make("value", service, how, "retries", *match.span(), kind="retries")
        for match in _RETRIED.finditer(self.plain, start, end):
            if re.search(r"\b(?:callers?|clients?|consumers?|you|users?)\b[^,;]{0,30}$", self.plain[start:match.start()], re.I):
                continue
            subjects = self._subjects(start, match.start(), end)
            if not subjects:
                self.reader._skip("no single service", "value", match.start())
            for service, how in subjects:
                yield self._make("value", service, how, "retries", *match.span("n"), kind="retries")

    def _durations(self, start: int, end: int) -> Iterator:
        for pattern in (_BUDGET, _GIVES_UP):
            for match in pattern.finditer(self.plain, start, end):
                subjects = self._subjects(start, match.start(), end)
                if not subjects:
                    self.reader._skip("no single service", "value", match.start())
                for service, how in subjects[-1:]:
                    a, b = match.span("n")
                    yield self._make("value", service, how, "timeout", a, b, kind="timeout")

    def _brackets(self, start: int, end: int) -> Iterator:
        """"quillfin (24 s) calls osmund (4 s)", "quillfin (8124) and osmund (8255) listen on a port"."""
        sentence = self.plain[start:end]
        if _NOT_A_LIMIT.search(sentence):
            return
        for name in self._names(start, end):
            match = _BRACKET.match(self.plain, name.end, end)
            if not match:
                continue
            value, (a, b) = match["v"], match.span("v")
            if re.fullmatch(_DURATION, value):
                sure = re.search(r"\b(?:calls?|waits?|timeout|limit|budget|deadline|gives up)\b", sentence, re.I)
                yield self._make("value", name.service, "sentence", "timeout", a, b, kind="timeout",
                                 to_check="" if sure else "the text does not say what the time in brackets is")
            elif re.fullmatch(r"\d{4,5}", value) and re.search(r"\b(?:ports?|listens?)\b", sentence, re.I):
                yield self._make("port", name.service, "sentence", "port", a, b)
            elif re.fullmatch(r"\d+(?:\.\d+)?\s*[KMG]i?B?", value) and re.search(r"\bmemory\b", sentence, re.I):
                yield self._make("value", name.service, "sentence", "memory limit", a, b, kind="memory_limit")
            elif re.fullmatch(r"\d+\s+replicas?", value):
                yield self._make("value", name.service, "sentence", "replicas", a, b, kind="replicas")

    # ---- endpoints that a page implies

    def _implied(self, start: int, end: int) -> Iterator:
        sentence = self.plain[start:end]
        service = self.place.title_service
        named = {name.service for name in self._names(start, end)}
        if len(named) == 1:
            service = next(iter(named))
        nouns: list[re.Match[str]] = []
        only = re.search(r"\bonly\s+(?P<list>[\w\s,-]{3,80}?)\s+(?:can|may)\s+be\s+(?P<how>deleted|removed)\b", sentence, re.I)
        listed = re.match(r"\s*(?:[-*+]\s+)?(?P<how>DELETE|PUT|PATCH)\s*:\s*(?P<list>[\w\s,-]{3,80}?)[\s.]*$", sentence)
        match = only or listed
        if match:
            method = "DELETE" if only else listed["how"]
            for noun in re.finditer(r"[A-Za-z][\w-]*", match["list"]):
                if noun.group().lower() in ("and", "or", "the"):
                    continue
                at = start + match.start("list") + noun.start()
                word = noun.group().lower()
                for owner, facts in self.known.endpoints.items():
                    if service is not None and owner != service:
                        continue
                    base = next((f.norm.split(" ", 1)[1] for f in sorted(facts, key=lambda f: len(f.norm))
                                 if c._static_prefix(f.norm)[-1:] in ([word], [word + "s"])), None)
                    if base is None:
                        continue
                    base = base.split("/{}")[0]
                    if any(f.norm.startswith(f"{method} {base}") for f in facts):
                        continue
                    yield c._Statement("endpoint", owner, "sentence", "endpoint", f"{method} {base}/{{id}}",
                                       at, at + len(word), is_complete=True,
                                       to_check=f"the page implies a {method} call that no source has")
                    break
        sub = re.search(r"\b(?P<m>POST|PUT|PATCH)\s+(?:to|on)\s+an?\s+sub-?(?:path|resource)\b", sentence)
        if sub and service is not None and self.known.endpoints[service]:
            if not any(f.norm.startswith(sub["m"] + " ") and "/{}/" in f.norm for f in self.known.endpoints[service]):
                base = min((f.norm.split(" ", 1)[1].split("/{}")[0] for f in self.known.endpoints[service]), key=len)
                yield c._Statement("endpoint", service, "sentence", "endpoint", f"{sub['m']} {base}/{{id}}/action",
                                   start + sub.start(), start + sub.end(), is_complete=True,
                                   to_check="the page implies an endpoint below one item that no source has")

    # ---- tables

    def _table(self, own: list) -> list:
        lines, offset = [], 0
        for line in self.plain.split("\n"):
            lines.append((offset, line))
            offset += len(line) + 1
        heads = c._cells(*lines[0])
        written = [" ".join(self.plain[a:b].split()) for a, b in heads]
        header = [c._words(one) for one in written]
        rows = [cells for cells in (c._cells(*line) for line in lines[2:]) if len(cells) > 1]
        width = max([len(heads), *map(len, rows)])
        header += [""] * (width - len(header))
        written += [""] * (width - len(written))
        columns = [[row[i] if i < len(row) else (0, 0) for row in rows] for i in range(width)]
        services = [[self._one(cell) for cell in column] for column in columns]
        service_columns = [i for i, found in enumerate(services) if found and sum(s is not None for s in found) * 2 > len(found)]
        found: list = []
        found += self._team_lists(header, [heads, *rows], service_columns)     # the head may be a row, too
        if not service_columns:
            found += self._called_by_label(rows)
        if service_columns:
            found += self._call_columns(header, rows, columns, services, service_columns)
            found += self._value_columns(header, written, columns, services, service_columns, own)
        found += self._cells_in_words(header, rows, services, service_columns)
        return found

    def _one(self, cell: tuple[int, int]) -> int | None:
        names = self._only_services(*cell) if cell[1] > cell[0] else []
        return names[0].service if names and len({n.service for n in names}) == 1 else None

    def _called_by_label(self, rows) -> Iterator:
        """"| Call | South |" on the page of a service."""
        service = self.place.title_service
        for row in rows:
            if service is None or not _CALL_HEAD.fullmatch(c._words(self.plain[slice(*row[0])])):
                continue
            for cell in row[1:]:
                team = self.roster.one(self.plain, *cell)
                if team:
                    yield self._owner(service, "title", team, CALL)

    def _team_lists(self, header, rows, service_columns) -> Iterator:
        """"| Team | Services |": one team in a row, and a cell that names nothing but services."""
        for row in rows:
            teams = [(i, m) for i, cell in enumerate(row) if not self._names(*cell)
                     and (m := self.roster.one(self.plain, *cell, bare_in_any_case=True))]
            if not teams:
                continue
            i, team = teams[0]
            if i >= len(header) or _RELATION_HEAD.search(header[i]) and not _CALL_HEAD.search(header[i]):
                continue
            if len({c_ for c_ in (core(m.group()) for _, m in teams)}) > 1:
                continue
            about = next((k for k in service_columns if k < len(row) and self._one(row[k]) is not None), None)
            for j, cell in enumerate(row):
                if about is not None and i != 0 and j != about:
                    continue            # the row is about one service; "look first at" names others, not the team's own
                if j == i or j >= len(header) or _RELATION_HEAD.search(header[j]) or _CALL_HEAD.search(header[j]):
                    continue
                names = self._only_services(*cell)
                if not names or j in service_columns and len({n.service for n in names}) == 1 \
                        and i != 0 and not self.known.teams.is_owner_label(header[i]):
                    continue            # a service beside a team: its own column says what the team is
                for name in names:
                    yield self._owner(name.service, "table row", team, CALL if _CALL_HEAD.search(header[i]) else "")

    def _call_columns(self, header, rows, columns, services, service_columns) -> Iterator:
        """"Page", "Contact", "On call" beside the service."""
        if self.place.kind != "table":
            return
        first = service_columns[0]
        for i, head in enumerate(header):
            if i in service_columns or not _CALL_HEAD.search(head) or self.known.teams.is_owner_label(head) and head != "contact":
                continue
            for k, cell in enumerate(columns[i]):
                if services[first][k] is None or cell[1] <= cell[0]:
                    continue
                team = self.roster.one(self.plain, *cell)
                if team:
                    yield self._owner(services[first][k], "table row", team, CALL)

    def _value_columns(self, header, written, columns, services, service_columns, own) -> Iterator:
        """Columns whose head does not say what they hold, judged by what stands in them."""
        if any(re.fullmatch(r"(?:configuration |config )?(?:setting|key|variable)s?(?: name)?", head) for head in header):
            return                      # the row names the setting that its value belongs to
        sheet = any(_SHEET_HEAD.search(head) for head in header)
        title = self.place.title_service
        taken = [(s.start, s.end) for s in own if s.check in ("value", "port")]
        for i, head in enumerate(header):
            if i in service_columns or _NOT_A_LIMIT.search(head) or _CALL_HEAD.search(head) \
                    or c._check_of(c._split_label(head)[0]) in ("owner", "dependencies"):
                continue
            cells = [(k, cell) for k, cell in enumerate(columns[i]) if self.plain[slice(*cell)].strip(" -\u2013\u2014")]
            if not cells or any(a < cell[1] and cell[0] < b for _, cell in cells for a, b in taken):
                continue
            unit = (m["unit"] if (m := c._HEAD_UNIT.search(written[i])) else
                    head if head in ("s", "ms", "seconds", "minutes") else "")
            types = {self._type(self.plain[slice(*cell)], unit) for _, cell in cells} - {""}
            if len(types) != 1:
                continue
            kind_type = types.pop()
            environments = self._head_environments(written[i])
            sides = self._sides(head, i, service_columns)
            best = None                 # (agreeing, compared, kind, service column)
            for column in sides:
                for kind in _KINDS_OF[kind_type]:
                    agreeing = compared = 0
                    for k, cell in cells:
                        service = services[column][k]
                        known = self._known_values(service, kind, environments) if service is not None else set()
                        if not known:
                            continue
                        compared += 1
                        agreeing += bool(known & self._cell_values(self.plain[slice(*cell)], kind, unit))
                    if compared and (best is None or (agreeing, compared) > best[:2]):
                        best = (agreeing, compared, kind, column)
            if best is None:
                continue
            agreeing, compared, kind, column = best
            hinted = _HINTS[kind].search(head) is not None
            sure = agreeing and agreeing * 2 >= compared and (not sheet or agreeing * 2 > compared and agreeing >= 2)
            if not sure:
                if sheet or kind_type == "count" and not hinted:
                    continue
                column = sides[-1] if len(sides) > 1 and re.search(r"their|callee|called", head) else sides[0]
            doubt = "" if sure else TYPE_ONLY
            for k, cell in cells:
                service = services[column][k]
                if service is None:
                    self.reader._skip("the row does not name exactly one service", "value", cell[0])
                    continue
                own_doubt = doubt
                if not own_doubt and title is not None and service != title and len(service_columns) == 1:
                    own_doubt = "the row is about another service than the title"
                for a, b, stated in self._parts(cell, environments, written[i]):
                    if kind == "port":
                        yield self._make("port", service, "table row", head or "port", a, b,
                                         environments=stated, to_check=own_doubt)
                    else:
                        yield self._make("value", service, "table row", head or kind, a, b, kind=kind,
                                         unit=unit, environments=stated, to_check=own_doubt)

    def _sides(self, head: str, column: int, service_columns: list[int]) -> list[int]:
        """Which service column a value column belongs to, the likeliest first."""
        if len(service_columns) == 1:
            return service_columns
        caller, callee = service_columns[0], service_columns[1]
        if re.search(r"\b(?:callee|their|theirs|called|downstream|target|upstream)\b", head):
            return [callee]
        if re.search(r"\b(?:caller|its|calling|client)\b", head):
            return [caller]
        return [callee, caller] if column > callee else [caller, callee]

    def _type(self, text: str, unit: str) -> str:
        text = re.sub(r"\([^)]*\)", " ", text).strip(" .*~")
        if re.search(r"(?<![\w.])" + _DURATION, text):
            return "duration"
        if re.search(rf"(?<![\w.]){c._SIZE}(?![A-Za-z])", text):
            return "size"
        if re.fullmatch(r"\d+(?:\.\d+)?(?:\s*/\s*\d+(?:\.\d+)?)?", text):
            return "duration" if unit.lower() in c._DURATION_UNITS else "count"
        if re.fullmatch(r"v?\d+\.\d+\.\d+[\w.+-]*", text):
            return "version"
        if c._RATE_NUMBER.fullmatch(text) and re.search(r"[a-z]", text):
            return "rate"
        return ""

    def _cell_values(self, text: str, kind: str, unit: str) -> set[str]:
        if kind in ("port", "retries", "replicas"):
            return set(re.findall(r"(?<![\w.])\d+(?![\w.])", text))
        if kind == "version":
            return set(c._VERSION_NUMBER.findall(text))
        if unit:
            text = re.sub(r"(?<![\w.])(\d+(?:\.\d+)?)(?![\w.]|\s*[A-Za-z])", rf"\1 {unit}", text)
        if kind == "rate":
            return {a.norm for a in c._rate_atoms(text, c._period(unit))}
        return {a.norm for a in c.atoms.extract(text) if a.type == ("duration" if kind == "timeout" else "size")}

    def _known_values(self, service: int, kind: str, environments: set[str]) -> set[str]:
        if kind == "port":
            return {fact.text for fact in self.known.ports[service]}
        facts = c._Judge(self.known)._value_facts(
            c._Statement("value", service, "", kind, "", 0, 0, kind=kind))
        if isinstance(facts, str):
            facts = [f for f in self.known.values[service]
                     if (p := c._VALUE_KEYS.get(kind)) and p.search(sysmap.key_words(f.key))]
        if environments:
            facts = c._in_environment(facts, environments)
        return {atom.norm for fact in facts if (atom := c._fact_atom(kind, fact))}

    def _head_environments(self, head: str) -> set[str]:
        return set(compare.environments(head))

    def _parts(self, cell, environments: set[str], head: str) -> Iterator[tuple[int, int, set[str]]]:
        """"10 s / 25 s" under "Prod / Staging" and "10 s (staging 25 s)"."""
        a, b = cell
        halves = split_by_head(self.plain, a, b, head)
        if halves:
            yield from halves
        elif compare.environments(self.plain[a:b]):
            yield from self.reader._by_environment(a, b, environments)
        else:
            yield a, b, environments

    def _cells_in_words(self, header, rows, services, service_columns) -> Iterator:
        """Values inside a remedy or a symptom, and retries in words."""
        for k, row in enumerate(rows):
            row_service = services[service_columns[0]][k] if service_columns else None
            for i, (a, b) in enumerate(row):
                if i in service_columns:
                    continue
                text = self.plain[a:b]
                service = row_service
                if service is None:
                    named = {n.service for n in self._names(a, b)} \
                        or {n.service for other in row for n in self._names(*other)}
                    service = next(iter(named)) if len(named) == 1 else self.place.title_service
                head = header[i]
                if c._value_kind(c._split_label(head)[0]) == "retries" \
                        and re.fullmatch(r"\s*makes?\s+no\s+(?:outgoing\s+)?calls\s*\.?\s*", text):
                    if service is not None:
                        yield self._make("value", service, "table row", head, a, b, kind="retries")
                    continue
                if not re.search(r"[A-Za-z]{3,}\s+\S+\s+[A-Za-z]{2,}", text) or _PAST.search(text):
                    continue
                matches = [(m, "retries", "n" if "n" in m.groupdict() else 0)
                           for p in (_NEVER_RETRIES, _RETRIED) for m in p.finditer(self.plain, a, b)]
                matches += [(m, "timeout", "n") for p in (_BUDGET, _GIVES_UP) for m in p.finditer(self.plain, a, b)]
                matches += [(m, "memory_limit", "n" if m["n"] else "m") for m in c._MEMORY_VALUE.finditer(self.plain, a, b)]
                for match, kind, group in matches:
                    inner = [n for n in self._names(a, match.start())]
                    subject = inner[-1].service if inner else service
                    if subject is None:
                        self.reader._skip("no single service", "value", match.start())
                        continue
                    yield self._make("value", subject, "table row", kind.replace("_", " "),
                                     *match.span(group), kind=kind)


#: Kinds of fact that a column of one type of value can hold.
_KINDS_OF = {"duration": ("timeout",), "size": ("memory_limit", "max_body"), "rate": ("rate",),
             "version": ("version",), "count": ("port", "replicas", "retries")}
_HINTS = {
    "timeout": re.compile(r"time|wait|budget|limit|deadline|gives|^s$|^ms$|prod|stag", re.I),
    "memory_limit": re.compile(r"mem", re.I), "max_body": re.compile(r"body|payload|size", re.I),
    "rate": re.compile(r"rate|request", re.I), "version": re.compile(r"ver|release", re.I),
    "port": re.compile(r"port", re.I), "replicas": re.compile(r"replica|cop|instance|pod", re.I),
    "retries": re.compile(r"retr", re.I),
}


# --------------------------------------------------------------------------- settings

def renamed_setting(known, statement) -> tuple:
    """(the one key of the service that holds the same kind of value as a key that no source holds,
    whether a word of the name or the value shows that it is the same setting)."""
    words = sysmap.key_words(statement.raw.strip("`"))
    for kind, pattern in c._VALUE_KEYS.items():
        if not pattern.search(words) or c._OTHER_SUBJECT.search(words):
            continue
        held = {fact.key: fact for fact in reversed(known.values[statement.service])
                if not fact.origin and pattern.search(sysmap.key_words(fact.key))
                and not c._OTHER_SUBJECT.search(sysmap.key_words(fact.key))}
        if len(held) == 1:
            fact = next(iter(held.values()))
            idle = re.compile(r"TIMEOUT|DEADLINE|TIME|LIMIT|MAX|RETRY|RETRIES|COUNT|IN|MS|S|SECONDS|BYTES|MB")
            shared = {w for w in set(words.split("_")) & set(sysmap.key_words(fact.key).split("_"))
                      if not idle.fullmatch(w)}
            return fact, bool(shared) or c._Judge._states_value(statement.key, fact)
    return None, False
