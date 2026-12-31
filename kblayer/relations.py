"""Relations between services: what pages say about who calls whom, in shapes beside "Calls: a, b".

A part of ``conformance``: it recognises statements and judges them with the same map, writer and
tally. ``conformance`` calls in at four places: once per document (``Page``), once per passage
(``passage``), per table (``table``) and per sentence (``sentence``). ``judge`` compares.

Statements (``_Statement.check`` is "dependencies"; ``kind`` says which shape)
    callers     ``service`` is called; ``services`` are the callers the page lists
    callees     ``service`` calls ``services``
    diagram     the same, drawn
    neighbours  a list of services to check, which implies calls
    config      a list of configuration keys that hold addresses

A difference is certain, or "to check" (``to_check`` says why), never dropped: what cannot be
decided is returned as a text and counted as skipped, with its line.
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import replace
from typing import Iterable, Iterator

from kblayer import compare, conformance as cf

KINDS = frozenset(("callers", "callees", "diagram", "neighbours", "config"))

UPSTREAM = "\u201cupstream\u201d may mean who calls the service or whom it calls"
SEVERAL = "the row names several services at once"
MORE = "the list says more than the names of services"
DASH = "a dash may mean that the cell was not filled in"
BY_CONTENT = "most services of this column {} the service of their row; its head does not say so"
PROSE_CALLERS = "a sentence in running text need not name every caller"
PROSE_CALLS = "a sentence in running text need not name every call"
#: Doubts about whether a list is complete. They say nothing about the names that it does hold.
_ONLY_WHAT_IS_MISSING = frozenset((MORE, DASH, PROSE_CALLERS, PROSE_CALLS))

# --------------------------------------------------------------------------- wording

#: Heads and labels of a list of callers.
_CALLER_LABEL = re.compile(
    r"(?:is )?(?:called|used|consumed|required) by|(?:upstream |inbound |known )?callers?|consumers?|clients?"
    r"|dependents|dependants|who (?:calls|uses)(?: it| us| this(?: service)?)?|inbound(?: calls)?|upstream")
#: Such lists may name programs or people, or services that do not call.
_LOOSE_CALLER = re.compile(r"consumers?|clients?|required by|dependents|dependants")
_NEIGHBOUR_LABEL = re.compile(
    r"(?:(?:then|first|also)[ ,]+)?check(?: (?:first|next|also|then|too))?|look at(?: first| next)?|neighbou?rs|waits? (?:for|on)")
_CALLEE_LABEL = re.compile(r"calls|calls to|depends on|dependencies|upstream services|services called|downstream(?: services)?")
#: The list says itself that it need not name everything.
_OPEN = re.compile(
    r"\b(?:for (?:example|instance)|e\.g|among (?:others|them|other)|such as|mainly|mostly|primarily|including|includes?"
    r"|notably|in particular|especially|some of|a few of|partial(?:ly)?|not (?:exhaustive|complete)|at least|amongst"
    r"|and (?:others|more|so on)|main|key (?:calls|callers|dependencies|services)|important|typical(?:ly)?|usual(?:ly)?|sometimes|selected|simplified|excerpt|etc)\b"
    r"|\.\.\.|\u2026", re.I)
_NEGATION = re.compile(r"\b(?:not|never|cannot|no longer|forbidden|prohibited|disallowed|without|except)\b|n't\b", re.I)
_OTHER_STATE = re.compile(
    r"\b(?:before|old|previous(?:ly)?|former(?:ly)?|target|future|proposed|planned|to[- ]be|as[- ]was|legacy|next)\b", re.I)
_MAP_HEADING = re.compile(
    r"\b(?:calls?|call (?:graph|map|diagram)|dependenc(?:y|ies)|architecture|topology|overview|service map|neighbou?rs"
    r"|who calls|diagram|map)\b", re.I)
#: A drawing of something else than calls.
_NOT_CALLS = re.compile(r"\b(?:data ?flow|flow of data|events?|deploy\w*|start-?up|order of|rollout|state|sequence)\b", re.I)
_CALLS_SECTION = re.compile(
    r"(?:(?:outbound|outgoing|runtime|service|direct) )?(?:dependencies|calls|calls to|depends on|downstream(?: services| dependencies)?"
    r"|what (?:it|this(?: service)?) calls|what calls|services (?:it|this service) calls|neighbou?rs)", re.I)
_CALLER_SECTION = re.compile(
    r"(?:(?:known|inbound|upstream) )?(?:called by|callers|consumers|clients|used by|dependents|dependants|inbound calls"
    r"|who calls(?: it| us| this(?: service)?)?)", re.I)
_ADDRESS_KEY = re.compile(r"(?<![\w.-])[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*_(?:ADDR|ADDRESS|URL|URI|HOST|ENDPOINT)(?![\w])")
_KEY_TAIL = re.compile(r"(?:_(?:SERVICE|SVC|API|BASE|GRPC|HTTP|SERVER|INTERNAL))*_(?:ADDR|ADDRESS|URL|URI|HOST|ENDPOINT)$")
_NUMBERS = {word: number for number, word in enumerate(
    "no one two three four five six seven eight nine ten eleven twelve".split())}
_COUNT = rf"(?:\d+|{'|'.join(list(_NUMBERS)[1:])})"


# --------------------------------------------------------------------------- what the sources say

def _facts(known, service: int, environments: Iterable[str]) -> list:
    facts = known.dependencies.get(service, [])
    facts = [fact for fact in facts if fact.origin == "declared"] or facts
    return cf._in_environment(facts, environments)


def _own_sure(known, service: int, facts: list) -> set[int]:
    own = {fact.node_id for fact in facts if fact.witness in ("", "address") and not fact.doubt
           and known.is_own_file(service, fact.path)}
    return cf._Judge._agreed_calls(facts, own) - {service}


def _unknown_because(known, service: int, facts: list) -> str:
    """Why the sources may not show all calls of a service, or '' when they do."""
    if not facts:
        return "the sources show no call of the service at all, though they show those of others"
    if any(fact.origin == "declared" for fact in facts):
        return ""
    if not any(not fact.doubt and fact.witness in ("", "address") and fact.origin != "proposed" for fact in facts):
        return "the calls of the service are known only from files of unknown form"
    return ""


def _calls_are_written(known, service: int) -> bool:
    """Whether a call of the service would be known: it has files of its own, and a third of such services show calls.

    Where that is not so, a service without a call is no news: its calls stand in code that no rule reads.
    """
    if service not in known.in_estate or not known.deployments.get(service):
        return False
    cached = known.__dict__.get("_calls_written")
    if cached is None:
        deployed = {service for service in known.in_estate if known.deployments.get(service)}
        calling = {service for service in deployed if known.dependencies.get(service)}
        cached = known.__dict__["_calls_written"] = bool(deployed) and len(calling) * 3 >= len(deployed)
    return cached


def _callers(known, callee: int, environments: Iterable[str]) -> tuple[dict, dict]:
    """(caller -> fact that shows the call, caller -> fact that only suggests it)."""
    sure, weak = {}, {}
    for service in sorted(known.dependencies):
        if service == callee:
            continue
        facts = _facts(known, service, environments)
        mine = [fact for fact in facts if fact.node_id == callee]
        if not mine:
            continue
        if callee in _own_sure(known, service, facts):
            sure[service] = next((fact for fact in mine if not fact.doubt), mine[0])
        elif any(fact.witness != "shared" for fact in mine):
            weak[service] = mine[0]
    return sure, weak


def _place_of(known, service: int, other: int):
    """A file to cite for what is not there: one that says something about the service."""
    for table in (known.dependencies, known.values, known.ports, known.settings, known.endpoints, known.owners):
        for one in (service, other):
            if table.get(one):
                return replace(table[one][0], text="", norm="", line=0, key="", node_id=0, written="")
    return None


def _name(known, service: int) -> str:
    return known.nodes[service]["name"]


# --------------------------------------------------------------------------- judging

def judge(known, statement) -> list | str | None:
    if statement.kind == "callers":
        return _judge_callers(known, statement)
    return _judge_callees(known, statement)


class _Differences:
    """Collects differences and makes one finding of those that have the same standing."""

    def __init__(self, known, statement) -> None:
        self.known, self.statement = known, statement
        self.found: dict[tuple[str, str], list] = defaultdict(list)

    def add(self, side: str, service: int, fact, why: str = "") -> None:
        doubt = self.statement.to_check
        if side == "extra" and doubt in _ONLY_WHAT_IS_MISSING:
            doubt = ""                  # a name that the list does hold is stated all the same
        self.found[side, why or doubt].append((service, fact))

    def result(self) -> list | None:
        differences = []
        for (side, why), entries in self.found.items():
            names = ", ".join(sorted(_name(self.known, service) for service, _ in entries))
            if self.statement.kind == "callers":
                names = f"caller {names}"
            elif self.statement.kind == "config":
                names = f"a key for {names}"
            fact = entries[0][1]
            if side == "missing":
                differences.append(cf._Difference(f"no {names}", fact, names, "dependency", "", names, to_check=why))
            else:
                differences.append(cf._Difference(names, fact, f"no {names}", "dependency", names, "", to_check=why))
        return differences or None


def _judge_callers(known, statement) -> list | str | None:
    callee = statement.service
    sure, weak = _callers(known, callee, statement.environments)
    listed = [service for service in statement.services if service != callee]
    found = _Differences(known, statement)
    drawn = set(statement.named)                # of a diagram: who is in it
    if statement.is_complete:
        for service, fact in sure.items():
            if service in listed:
                continue
            why = ""
            if drawn and service not in drawn:
                why = "the diagram does not draw the caller at all"
            elif fact.environments and not statement.environments:
                why = "the call is shown for one environment only, and the page names none"
            found.add("missing", service, fact, why)
        for service, fact in weak.items():
            if service not in listed:
                found.add("missing", service, fact, "the sources suggest the call but do not show it plainly")
    undecided = ""
    if statement.label != "diagram":
        for service in listed:
            if service in sure or service in weak:
                continue
            facts = _facts(known, service, statement.environments)
            if not facts and not _calls_are_written(known, service):
                undecided = "the map knows no calls of a listed caller"
                continue
            why = _unknown_because(known, service, facts)
            if not why and known.own_files_name(service, callee, facts):
                why = "a file of the caller names the service in another way"
            source = _place_of(known, service, callee)
            if source is None:
                undecided = "no file says anything about the listed caller"
                continue
            found.add("extra", service, source, why)
    if statement.raw_count is not None and not listed:
        undecided = _count(known, statement, sure, weak, found) or undecided
    return found.result() or (undecided or None)


def _count(known, statement, sure: dict, weak: dict, found: _Differences) -> str:
    """"Four services call it", without their names."""
    stated = statement.raw_count
    if stated < len(sure):
        for service, fact in sure.items():
            found.add("missing", service, fact, "the page gives a number of callers without names, and the sources show more")
    elif stated > len(sure) + len(weak):
        return "the page gives a number of callers without names, and the sources show fewer"
    return ""


def _judge_callees(known, statement) -> list | str | None:
    service = statement.service
    facts = _facts(known, service, statement.environments)
    listed = [one for one in statement.services if one != service]
    if not facts and not (listed and _calls_are_written(known, service)):
        return "the map knows no calls of the service" if listed else None
    unknown = _unknown_because(known, service, facts)
    called = {fact.node_id: fact for fact in reversed(facts) if fact.node_id}
    sure = _own_sure(known, service, facts)
    found = _Differences(known, statement)
    drawn = set(statement.named)
    if statement.is_complete:
        for one, fact in called.items():
            if one in listed or one == service or one not in known.in_estate or fact.witness == "shared":
                continue
            why = "" if one in sure else "the files do not agree on whom the service calls"
            if not why and statement.kind == "diagram" and one not in drawn:
                why = "the diagram does not draw the called service at all"
            elif not why and statement.kind == "config" and not _key_of(known, service, one):
                why = "the sources give the address under no key that names the service"
            elif not why and fact.environments and not statement.environments:
                why = "the call is shown for one environment only, and the page names none"
            found.add("missing", one, fact, why)
    for one in listed:
        if one in called:
            continue
        why = unknown
        if not why and known.own_files_name(service, one, facts):
            why = "a file of the service names the other one in another way"
        elif not why and statement.kind == "diagram" and service in _own_sure(
                known, one, _facts(known, one, statement.environments)):
            why = "the sources show the call the other way round, and the arrow may show the flow of data"
        elif not why and statement.kind == "config" and one not in _keys(known).values():
            why = "no source writes a key that names this service"
        source = _place_of(known, service, one)
        if source is None:
            return "the map knows no calls of the service"
        found.add("extra", one, source, why)
    return found.result()


def _keys(known) -> dict[str, int]:
    """Configuration key -> the service whose address it holds, by the values of the sources."""
    cached = known.__dict__.get("_address_keys")
    if cached is None:
        cached = {}
        names = {node["norm"]: known.group[node_id] for node_id, node in known.nodes.items()
                 if node["type"] == "service"}
        for facts in known.values.values():
            for fact in facts:
                match = re.match(r"(?:[a-z0-9+]+://)?(?:[^@/]*@)?([A-Za-z][\w-]*)(?=[.:/]|$)", fact.text)
                if match and _ADDRESS_KEY.fullmatch(fact.key) and match[1].lower() in names:
                    cached[fact.key] = names[match[1].lower()]
        known.__dict__["_address_keys"] = cached
    return cached


def _service_of_key(known, key: str) -> int | None:
    held = _keys(known).get(key)
    if held is not None:
        return held
    words = _KEY_TAIL.sub("", key).split("_")
    for name in ("-".join(words), "".join(words), "-".join(words) + "-service", "".join(words) + "service"):
        found = known.names.exactly(name.lower())
        if found is not None:
            return found
    return None


def _key_of(known, service: int, other: int) -> str:
    """The key under which the sources give one service the address of another, if it names it."""
    for fact in known.values.get(service, []):
        if _keys(known).get(fact.key) == other:
            return fact.key
    return next((key for key, one in _keys(known).items() if one == other), "")


# --------------------------------------------------------------------------- statements

def _make(reader, kind: str, service: int, how: str, label: str, start: int, end: int,
          services: Iterable[int], *, complete: bool = True, to_check: str = "",
          environments: Iterable[str] = (), named: Iterable[int] = (), count: int | None = None):
    return cf._Statement(
        "dependencies", service, how, label, reader.plain[start:end].strip(), start, end,
        frozenset(environments) or reader.heading_environments, kind=kind, is_complete=complete,
        services=tuple(dict.fromkeys(services)), to_check=to_check, named=tuple(named), raw_count=count)


def is_relation_label(name: str) -> bool:
    return bool(_CALLER_LABEL.fullmatch(name) or _NEIGHBOUR_LABEL.fullmatch(name))


def _names_in(reader, start: int, end: int) -> tuple[list[int], str]:
    """The services that a cell or the rest of a line names, and what else it says."""
    names = reader.known.names.find(reader.plain, start, end)
    text = reader.plain[start:end]
    return list(dict.fromkeys(name.service for name in names)), cf._leftover(text, start, names)


_SAYS_NONE = re.compile(r"none|nothing|nobody|no one|no other services?|no services?|no callers?|none known", re.I)


def cell(reader, label: str, start: int, end: int, service: int | None, how: str,
         environments: Iterable[str] = ()) -> Iterator:
    """A value under a label that names callers or neighbours."""
    if _NEIGHBOUR_LABEL.fullmatch(label):
        yield from _neighbour(reader, label, start, end, service, how, environments)
        return
    listed, rest = _names_in(reader, start, end)
    none = bool(_SAYS_NONE.fullmatch(rest.strip(" .")) or (not listed and rest.strip() in ("-", "\u2013", "\u2014")))
    if not listed and not none:
        reader._skip("the list of callers names no known service", "dependencies", start)
        return
    if service is None:
        reader._skip("no single service", "dependencies", start)
        return
    if listed and re.search(r"\b(?:not|never)\b|n't\b", reader.plain[start:end], re.I):
        reader._skip("the list of callers holds a denial", "dependencies", start)
        return
    to_check = ""
    if _LOOSE_CALLER.fullmatch(label):
        to_check = f"\u201c{label}\u201d may mean more or less than who calls the service"
    elif label == "upstream":
        to_check = UPSTREAM
        if _upstream_is_callee(reader, service, listed, environments):
            yield _make(reader, "callees", service, how, label, start, end, listed, to_check=to_check,
                        environments=environments)
            return
    if rest.strip(" .") in ("-", "\u2013", "\u2014"):
        to_check = DASH
    is_open = bool(_OPEN.search(reader.plain[start:end]) or _OPEN.search(_section(reader)))
    if rest and not none and not is_open and not to_check:
        to_check = MORE
    yield _make(reader, "callers", service, how, label, start, end, listed, complete=not is_open,
                to_check=to_check, environments=environments)


def _upstream_is_callee(reader, service: int, listed: list, environments: Iterable[str]) -> bool:
    """Whether the sources fit the names under "Upstream" better as called services than as callers."""
    callers = set(_callers(reader.known, service, environments)[0])
    called = {fact.node_id for fact in _facts(reader.known, service, environments)}
    return len(called & set(listed)) > len(callers & set(listed))


def _section(reader) -> str:
    return reader.place.heading_path.rsplit(" > ", 1)[-1]


def _neighbour(reader, label: str, start: int, end: int, service: int | None, how: str,
               environments: Iterable[str] = (), need: int = 1) -> Iterator:
    """Names of services to check: a list of callees, when all of them are ones."""
    listed, rest = _names_in(reader, start, end)
    if not listed:
        return
    if service is None:
        reader._skip("no single service", "dependencies", start)
        return
    listed = [one for one in listed if one != service]
    page = getattr(reader.known, "page", None)
    if page is None or not listed:
        return
    called = {fact.node_id for fact in _facts(reader.known, service, environments)}
    claimed = page.claims.get(service, set())
    if any(one not in called and one not in claimed for one in listed):
        reader._skip("it names a service to check that neither the sources nor the page give as called",
                     "dependencies", start)
        return
    complete = len(listed) >= need and not _OPEN.search(reader.plain[start:end]) and not _OPEN.search(_section(reader))
    yield _make(reader, "neighbours", service, how, label, start, end, listed, complete=complete,
                to_check="a list of services to check only implies whom the service calls",
                environments=environments)


# --------------------------------------------------------------------------- tables

def table(reader, header: list[str], rows: list) -> Iterator:
    """Relation columns of a table. Cells that are read here are added to ``reader.taken``."""
    plain = reader.plain
    service_column = next((i for i, name in enumerate(header) if cf._SERVICE_HEADER.fullmatch(name)), 0)
    if len(header) == 2 and (pair := _pair(header)):
        yield from _pairs(reader, rows, *pair)
        return
    sides = [name for name in header if cf._SIDE_LABEL.fullmatch(name)]
    if sides:
        return
    relations = {}
    for index, name in enumerate(header):
        label = cf._split_label(name)[0]
        if index == service_column:
            continue
        if _CALLER_LABEL.fullmatch(label):
            relations[index] = "callers"
        elif _NEIGHBOUR_LABEL.fullmatch(label) and label != "depends on":
            relations[index] = "neighbours"
        elif _CALLEE_LABEL.fullmatch(label):
            relations[index] = "callees"
    env_column = next((i for i, name in enumerate(header) if name in ("environment", "env")), None)
    groups = _groups(reader, rows, service_column, env_column)
    yield from _config(reader, header, groups, service_column)
    by_content = {index: kind for index in range(len(header)) if index != service_column and index not in relations
                  and (kind := _by_content(reader, header, groups, index))}
    relations |= by_content
    for index, kind in relations.items():
        label = cf._split_label(header[index])[0]
        for services, environments, members in groups:
            cells = [row[index] for row in members if index < len(row) and plain[slice(*row[index])].strip()]
            if not cells:
                continue
            several = len(services) > 1
            if kind == "callees" and not several and len(members) == 1 and cf._CALLS_LABEL.fullmatch(label):
                continue                    # the rules of conformance read it
            reader.taken.update(a for a, _ in cells)
            how = "table row"
            if kind == "neighbours":
                if several:
                    reader._skip("the row names several services", "dependencies", cells[0][0])
                    continue
                for a, b in cells:
                    yield from _neighbour(reader, label, a, b, services[0], how, environments)
                continue
            listed, rests = [], []
            for a, b in cells:
                names, rest = _names_in(reader, a, b)
                listed += names
                rests.append(rest)
            rest = " ".join(rests).strip(" .")
            none = bool(_SAYS_NONE.fullmatch(rest))
            if not listed and not none:
                reader._skip("the list names no known service", "dependencies", cells[0][0])
                continue
            if re.search(r"\b(?:not|never)\b|n't\b", rest):
                reader._skip("the list holds a denial", "dependencies", cells[0][0])
                continue
            is_open = bool(_OPEN.search(rest) or _OPEN.search(_section(reader)))
            to_check = SEVERAL if several else ""
            turned = False
            if label == "upstream" and "downstream" not in header:
                to_check = UPSTREAM
                turned = not several and _upstream_is_callee(reader, services[0], listed, environments)
            elif kind == "callers" and _LOOSE_CALLER.fullmatch(label):
                to_check = f"\u201c{label}\u201d may mean more or less than who calls the service"
            elif not to_check and rest and not none and not is_open:
                to_check = MORE
            if index in by_content:
                to_check = BY_CONTENT.format("call")
            for service in services:
                yield _make(reader, "callees" if turned else kind, service, how, label, *cells[0], listed, complete=not is_open,
                            to_check=to_check, environments=environments)


def _by_content(reader, header: list[str], groups: list, index: int) -> str:
    """What a column of services is by what it holds: 'neighbours' (callees), 'callers', or ''.

    A sheet may call it "Then check", "Directly affected" or anything else. At least two rows and three names must
    speak for it, and six in ten of the names.
    """
    label = cf._split_label(header[index])[0]
    if _NEGATION.search(label) or _OTHER_STATE.search(label) or cf._FORBIDDEN_HEADING.search(f"{label} {_section(reader)}") \
            or cf._CALLS_LABEL.fullmatch(label):
        return ""
    names = callees = callers = 0
    rows_for = {"neighbours": 0, "callers": 0}
    for services, environments, members in groups:
        if len(services) != 1:
            continue
        for row in members:
            if index >= len(row):
                continue
            listed, rest = _names_in(reader, *row[index])
            listed = [one for one in listed if one != services[0]]
            if not listed or rest.strip(" .") and not _SAYS_NONE.fullmatch(rest.strip(" .")):
                continue
            called = {fact.node_id for fact in _facts(reader.known, services[0], environments)}
            sure, weak = _callers(reader.known, services[0], environments)
            ours, theirs = sum(one in called for one in listed), sum(one in sure or one in weak for one in listed)
            names, callees, callers = names + len(listed), callees + ours, callers + theirs
            rows_for["neighbours"] += bool(ours)
            rows_for["callers"] += bool(theirs)
    if names < 3 or callees == callers:
        return ""
    kind, count = ("neighbours", callees) if callees > callers else ("callers", callers)
    return kind if count * 10 >= names * 6 and rows_for[kind] >= 2 else ""


def lacks(known, statement) -> str:
    """The services that the sources show and a list does not name, although nothing is said against the list."""
    if statement.kind in ("callers",):
        sure, _ = _callers(known, statement.service, statement.environments)
        shown = set(sure)
    else:
        facts = _facts(known, statement.service, statement.environments)
        shown = {one for one in _own_sure(known, statement.service, facts) if one in known.in_estate}
    rest = shown - set(statement.services) - set(statement.named) - {statement.service}
    return ", ".join(sorted(_name(known, one) for one in rest))


def _groups(reader, rows: list, service_column: int, env_column: int | None) -> list[tuple]:
    """(services, environments, rows): rows of one service, those that continue it included."""
    groups: dict[tuple, list] = {}
    above: tuple = ()
    for row in rows:
        column = service_column if service_column < len(row) else 0
        text = reader.plain[slice(*row[column])]
        if text.strip():
            names = reader.known.names.find(reader.plain, *row[column])
            clear = names and not cf._leftover(text, row[column][0], names)
            above = tuple(dict.fromkeys(name.service for name in names)) if clear else ()
        if not above:
            continue
        env = reader.plain[slice(*row[env_column])] if env_column is not None and env_column < len(row) else ""
        groups.setdefault((above, frozenset(compare.environments(env))), []).append(row)
    return [(services, environments, members) for (services, environments), members in groups.items()]


def _pair(header: list[str]) -> tuple[int, int] | None:
    """The columns of caller and callee of a table that holds one call per row."""
    callers = ("caller", "from", "source", "calling service")
    callees = ("callee", "to", "target", "called service", "calls", "downstream")
    if header[0] in callers and header[1] in callees:
        return 0, 1
    if header[1] in callers and header[0] in callees:
        return 1, 0
    return None


def _pairs(reader, rows: list, caller: int, callee: int) -> Iterator:
    edges, above = [], {}
    for row in rows:
        if len(row) <= max(caller, callee):
            continue
        ends = {}
        for column in (caller, callee):
            text = reader.plain[slice(*row[column])].strip()
            if text:
                above[column] = _names_in(reader, *row[column])[0]
            ends[column] = above.get(column, [])
        for a in ends[caller]:
            for b in ends[callee]:
                edges.append((a, b, row[caller][0], row[callee][1], ""))
    reader.taken.update(a for row in rows for a, _ in row)
    yield from _draw(reader, edges, {one for edge in edges for one in edge[:2]}, {}, table=True)


def _config(reader, header: list[str], groups: list, service_column: int) -> Iterator:
    """Columns that hold only keys of addresses: ``| quillfin | OSMUND_ADDR, PENNANT_URL |``."""
    for index in range(len(header)):
        if index == service_column:
            continue
        for services, environments, members in groups:
            keys, cells = [], []
            for row in members:
                if index >= len(row) or not reader.plain[slice(*row[index])].strip():
                    continue
                text = reader.plain[slice(*row[index])]
                found = _ADDRESS_KEY.findall(text)
                if not found or re.sub(r"<br\s*/?>|\band\b|[,;/&.+]|\([^)]*\)", " ", _ADDRESS_KEY.sub(" ", text)).strip():
                    keys, cells = [], []
                    break
                keys += found
                cells.append(row[index])
            if not keys:
                continue
            listed = [_service_of_key(reader.known, key) for key in keys]
            listed = [one for one in listed if one is not None]
            if not listed:
                continue
            complete = not _OPEN.search(_section(reader)) and not _OPEN.search(header[index])
            reader.taken.update(a for a, _ in cells)
            for service in services:
                # A table with one key per row may list only the keys worth a word.
                to_check = "" if len(members) == 1 or len(header) == 2 else \
                    "a table of settings need not list every address"
                yield _make(reader, "config", service, "table row", header[index] or "settings", *cells[0], listed,
                            complete=complete, to_check=to_check, environments=environments)


# --------------------------------------------------------------------------- sentences

def _name_run(reader, start: int, end: int) -> tuple[list, int]:
    """Names that follow each other from ``start``, and where the run ends."""
    run, position = [], start
    for name in reader.known.names.find(reader.plain, start, end):
        between = reader.plain[position:name.start]
        joint = r"(?:\s*[,&]\s*(?:and\s+)?|\s+(?:and|plus|as well as)\s+)(?:the\s+)?" if run else r"\s*(?:the\s+)?"
        if not re.fullmatch(joint, between):
            break
        run.append(name)
        position = name.end
        if match := re.compile(r"\s+service\b").match(reader.plain, position, end):
            position = match.end()
    return run, position


def _ends(reader, position: int, end: int) -> bool:
    """Whether a list is the last thing that a sentence says."""
    rest = reader.plain[position:end]
    return re.fullmatch(r"\s*(?:\([^)]*\)\s*)?(?:(?:directly|synchronously|too)\s*)?(?:\([^)]*\)\s*)?[.!:]?[\s|]*", rest) is not None


def _runs_before(reader, start: int, verb_start: int) -> list:
    """The names that stand directly before a verb, as one run: "a, b and c all call"."""
    names = reader.known.names.find(reader.plain, start, verb_start)
    run = []
    position = verb_start
    for name in reversed(names):
        between = reader.plain[name.end:position]
        joint = r"(?:\s+service)?\s*(?:,\s*(?:and\s+)?|\s+and\s+|\s*&\s*)" if run \
            else r"(?:\s+service)?\s+(?:all |both |each |also |directly |currently )*"
        if not re.fullmatch(joint, between, re.I):
            break
        run.insert(0, name)
        position = name.start
    return run


def _first_in_section(reader, start: int, section: re.Pattern) -> bool:
    page = getattr(reader.known, "page", None)
    return page is not None and section.fullmatch(cf._words(cf._plain(_section(reader)))) is not None \
        and reader.place.start_line in page.first and not reader.plain[:start].strip()


def _object(reader, position: int, end: int) -> tuple[int | None, int]:
    """"it", "this service" or a name after a verb: (service, end)."""
    match = re.compile(r"\s*(?:it|us|this service|this one)\b").match(reader.plain, position, end)
    if match:
        return reader.place.title_service, match.end()
    run, stop = _name_run(reader, position, end)
    return (run[0].service, stop) if len(run) == 1 else (None, position)


def sentence(reader, start: int, end: int) -> Iterator:
    """Statements of one sentence about callers, or about all the calls of a service."""
    text = reader.plain[start:end]
    if not re.search(r"\b(?:call\w*|depend\w*|used by|talks?|connects?|relies|rely)\b", text, re.I):
        return
    if cf._NOT_PRESENT.search(text):
        if re.search(r"\b(?:callers?|called by|calls? (?:it|us)|no (?:longer )?calls?)\b", text, re.I):
            reader._skip("not about the present state", "dependencies", start)
        return
    if cf._FORBIDDEN_HEADING.search(reader.place.heading_path):
        if re.search(r"\b(?:callers?|called by|calls? (?:it|us))\b", text, re.I):
            reader._skip("under a heading about what is not allowed", "dependencies", start)
        return
    page = reader.place.title_service
    own = page is not None
    is_open = bool(_OPEN.search(text) or _OPEN.search(_section(reader)))
    found = list(_caller_sentences(reader, start, end, page, is_open))
    yield from found
    if found:
        return
    yield from _callee_sentences(reader, start, end, page, own, is_open)


def _caller_sentences(reader, start: int, end: int, page: int | None, is_open: bool) -> Iterator:
    plain = reader.plain

    def emit(service, how, a, b, listed, *, complete=True, to_check="", count=None):
        if service is None:
            reader._skip("no single service", "dependencies", a)
            return
        yield _make(reader, "callers", service, how, "callers", a, b, listed, complete=complete and not is_open,
                    to_check=to_check, count=count)

    def subject(a: int, b: int) -> tuple[int | None, str]:
        names = reader.known.names.find(plain, a, b)
        services = {name.service for name in names}
        if not services:
            return page, "title"
        return (names[0].service, "sentence") if len(services) == 1 else (None, "sentence")

    # "No service calls it", "It has no callers", "is not called by any service".
    none = re.compile(
        r"\b(?:(?:no(?: other)? (?:service|one)|nothing|nobody) (?:else )?(?:calls|depends on|uses)(?P<obj>\s)"
        r"|(?:has|have) no (?:known |other )?callers\b|(?:is|are) not (?:called|used) by any(?: other)? service"
        r"|(?:is|are) called by (?:no(?: other)? service|nothing|nobody|no one))", re.I).search(plain, start, end)
    if none:
        if none["obj"] is not None:
            service, stop = _object(reader, none.start("obj"), end)
            how = "sentence"
        else:
            (service, how), stop = subject(start, none.start()), none.end()
        if stop > none.start() and _ends(reader, stop, end):
            yield from emit(service, how, none.start(), stop, ())
        return
    # "Called by a and b.", "quillfin is used by a and b.", "Its callers are a, b."
    head = re.compile(
        r"\b(?P<head>(?:(?:is|are|gets) )?(?:only )?(?:called|used|consumed) by"
        r"|(?:callers(?: of [\w-]+)?(?:\s*:| are| include)|(?:its|the|our) callers(?: are)?\s*:|(?:^|(?<=\W))callers\s*(?::|are)))"
        rf"(?P<count> (?:(?:{_COUNT}) )?(?:other )?services?\s*:)?", re.I).search(plain, start, end)
    if head:
        words = head["head"].lower()
        of = re.search(r"of ([\w-]+)", words)
        if of:
            service, how = reader.known.names.exactly(of[1]), "sentence"
        else:
            service, how = subject(start, head.start())
        run, stop = _name_run(reader, head.end(), end)
        if run:
            listed = [name.service for name in run]
            if _NEGATION.search(plain[start:head.start()]):
                reader._skip("another relation (not allowed, or called by)", "dependencies", head.start())
                return
            whole = _ends(reader, stop, end)
            before = plain[start:head.start()].strip(" -*\t\n")
            lead = not before or re.fullmatch(r"(?:(?:it|this service|the service) ?)?", before, re.I) is not None \
                or bool(reader.known.names.find(plain, start, head.start())) and len(before.split()) <= 3
            if "include" in words:
                yield from emit(service, how, head.start(), stop, listed, complete=False)
            elif whole and (lead or "callers" in words):
                to_check = "" if "used" not in words and "consumed" not in words or page is not None else \
                    "what uses a service need not call it"
                yield from emit(service, how, head.start(), stop, listed, to_check=to_check)
            else:
                yield from emit(service, how, head.start(), stop, listed, complete=False)
        elif "callers" in words or not plain[start:head.start()].strip(" -*\t\n"):
            reader._skip("the list of callers names no known service", "dependencies", head.start())
        return
    # "a, b and c all call it.", "Only a calls quillfin."
    for verb in re.compile(r"\b(?:calls?|depends? on)\b(?!\s*:)", re.I).finditer(plain, start, end):
        run = _runs_before(reader, start, verb.start())
        if not run:
            continue
        service, stop = _object(reader, verb.end(), end)
        if service is None:
            continue
        listed = [name.service for name in run]
        lead = plain[start:run[0].start]
        if cf._NEGATED_VERB.search(plain[start:verb.start()]) and not re.search(r"\bonly\s*$", lead, re.I) \
                or _NEGATION.search(lead):
            reader._skip("another relation (not allowed, or called by)", "dependencies", verb.start())
            return
        if not _ends(reader, stop, end):
            continue
        between = plain[run[-1].end:verb.start()]
        claims_all = bool(re.search(r"\ball\b|\bboth\b", between, re.I) and len(run) > 2
                          or re.search(r"\bonly\s*$", lead, re.I)
                          or re.fullmatch(r"\s*[-*]?\s*only\s*", lead, re.I))
        is_it = re.match(r"\s*(?:it|us|this)", plain[verb.end():stop]) is not None
        section = _first_in_section(reader, start, _CALLER_SECTION)
        if len(run) == 1 and not is_it and not claims_all and not section and verb.group().lower() == "calls":
            continue                    # "a calls b": conformance reads the calls of a
        if claims_all or section:
            yield from emit(service, "sentence", run[0].start, stop, listed)
        elif len(run) > 1 and is_it and not lead.strip(" -*\t\n"):
            yield from emit(service, "sentence", run[0].start, stop, listed,
                            to_check=PROSE_CALLERS)
        else:
            # Only that these call it: nothing is said about others.
            yield from emit(service, "sentence", run[0].start, stop, listed, complete=False)
        return
    # "Four services call quillfin: a, b, c and d.", "It has two callers: a and b."
    counted = re.compile(
        rf"\b(?P<n>{_COUNT}) (?:other |different )?(?:services? calls?\b|callers?\b|services? depends? on\b)"
        rf"|\bcalled by (?P<m>{_COUNT}) (?:other )?services\b", re.I).search(plain, start, end)
    if counted:
        raw = (counted["n"] or counted["m"]).lower()
        number = int(raw) if raw.isdigit() else _NUMBERS[raw]
        position = counted.end()
        if counted["n"] and counted.group().lower().endswith(("call", "calls", "on")):
            service, position = _object(reader, position, end)
            how = "sentence"
        else:
            service, how = subject(start, counted.start())
        if _NEGATION.search(plain[start:counted.start()]) or re.search(
                r"\b(?:at least|over|more than|some|only|the other)\s*$", plain[start:counted.start()], re.I):
            reader._skip("the sentence does not give the number of all callers", "dependencies", counted.start())
            return
        tail = re.compile(r"\s*[:\u2014\u2013-]\s*").match(plain, position, end)
        if tail:
            run, stop = _name_run(reader, tail.end(), end)
            if run and _ends(reader, stop, end):
                yield from emit(service, how, counted.start(), stop, [name.service for name in run])
            else:
                reader._skip("the list of callers cannot be read", "dependencies", counted.start())
        elif _ends(reader, position, end):
            yield from emit(service, how, counted.start(), position, (), complete=False, count=number)


def _callee_sentences(reader, start: int, end: int, page: int | None, own: bool, is_open: bool) -> Iterator:
    plain = reader.plain
    empty = re.compile(
        r"\b(?:makes? no(?: outbound| outgoing| downstream| service)? calls\b"
        r"|calls? (?:nobody|nothing|no one|no other services?|no services?|none of (?:the |our )?(?:other )?services)\b"
        r"|(?:does not|doesn't) (?:call|depend on) (?:any (?:other )?services?|any other|anything(?: else)?)\b"
        r"|(?:has|have) no(?: runtime| outbound| downstream| service)? (?:dependencies|downstreams?)\b"
        r"|depends on (?:nothing|no(?: other)? services?)\b)"
        r"(?:\s+(?:to|on) (?:any )?(?:other )?services?\b|\s+at all\b|\s+of its own\b)?", re.I).search(plain, start, end)
    if empty and _ends(reader, empty.end(), end):
        names = reader.known.names.find(plain, start, empty.start())
        service, how = (page, "title") if not names else (names[0].service, "sentence")
        if len({name.service for name in names}) > 1 or service is None:
            reader._skip("no single service", "dependencies", empty.start())
        else:
            yield _make(reader, "callees", service, how, "calls", empty.start(), empty.end(), ())
        return
    for verb in re.compile(r"\b(?P<v>calls|depends on|talks to|connects to|relies on)\b(?!\s*:)", re.I).finditer(plain, start, end):
        run, stop = _name_run(reader, verb.end(), end)
        if not run or not _ends(reader, stop, end):
            continue
        before = reader.known.names.find(plain, start, verb.start())
        lead = plain[start:verb.start()].strip(" -*\t\n")
        if before:
            subject = before[0].service if len({n.service for n in before}) == 1 \
                and not plain[before[-1].end:verb.start()].strip() else None
            how = "sentence"
            if len(lead.split()) > 3:
                continue
        elif re.fullmatch(r"(?:(?:it|this service|the service)(?: also| only| itself)?)?", lead, re.I):
            subject, how = page, "title"
        else:
            continue
        if subject is None or _NEGATION.search(lead):
            continue                    # conformance records it
        listed = [name.service for name in run]
        loose = verb["v"].lower() not in ("calls", "depends on")
        section = subject == page and _first_in_section(reader, start, _CALLS_SECTION)
        complete = not is_open and not re.search(r"\b(?:also|first|then|additionally)\b", reader.plain[start:end], re.I)
        to_check = ""
        if loose:
            to_check = f"\u201c{verb['v'].lower()}\u201d need not mean a call"
        elif not section:
            to_check = PROSE_CALLS
        services = list(listed)
        page_of = getattr(reader.known, "page", None)
        if to_check and page_of is not None:
            # Calls that the page gives elsewhere are not missing from it.
            elsewhere = page_of.claims.get(subject, set()) - set(listed)
            services += sorted(elsewhere & {fact.node_id for fact in _facts(reader.known, subject, ())})
        reader.taken.add(verb.start())
        yield _make(reader, "callees", subject, how, "calls", run[0].start, stop, services,
                    complete=complete, to_check=to_check)


def checks(reader, start: int, end: int) -> Iterator:
    """"Check osmund and pennant", "check that osmund and pennant are healthy"."""
    plain = reader.plain
    for verb in re.compile(r"\b(?:check|look at|verify)(?: first| next| also| then)?(?: that| whether| if)?\b(?!\s*:)",
                           re.I).finditer(plain, start, end):
        if re.search(r"\b(?:not|never)\b|n't\b", plain[start:verb.start()], re.I):
            continue
        run, stop = _name_run(reader, verb.end(), end)
        if not run:
            continue
        rest = plain[stop:end]
        if not re.match(r"\s*(?:$|[.;|]|(?:are|is) (?:healthy|up|running|reachable|ok|green|responding)\b|first\b|next\b)",
                        rest, re.I):
            continue
        service, how = reader.place.title_service, "title"
        if service is None:
            earlier = reader.known.names.find(plain, start, verb.start())
            services = {name.service for name in earlier}
            if len(services) != 1:
                reader._skip("no single service", "dependencies", verb.start())
                continue
            service, how = services.pop(), "sentence"
        yield from _neighbour(reader, "check", run[0].start, stop, service, how, need=2)


# --------------------------------------------------------------------------- lists and tables under a heading

#: "Two calls are forbidden:" before a list.
_FORBIDS = re.compile(r"\b(?:forbidden|banned|prohibited|(?:not|never)(?: be)? (?:allowed|permitted|call(?:ed)?|used?)|(?:must|may|do|does|should) (?:not|never))\b", re.I)


def heading_list(reader) -> Iterator:
    """A list or table of services under "Calls", "Dependencies", "Called by", ..."""
    if reader.place.kind not in ("list", "table"):
        return
    words = cf._plain(_section(reader))
    names = reader.known.names.find(words)
    if names:
        words = words[:names[0].start] + " it " + words[names[0].end:]
    heading = cf._words(words)
    page = getattr(reader.known, "page", None)
    intro = page.intro.get(reader.place.start_line, "") if page is not None else ""
    lead = cf._words(cf._plain(intro)).rstrip(":").strip() if intro.rstrip().endswith(":") else ""
    service = names[0].service if len({n.service for n in names}) == 1 else reader.place.title_service
    if _CALLER_SECTION.fullmatch(heading):
        kind = "callers"
    elif _CALLS_SECTION.fullmatch(heading):
        kind = "callees"
    elif re.search(r"\b(?:is called by|called by|callers(?: are)?)$", lead):
        kind = "callers"
    elif re.search(r"(?:^|\b(?:it|service) )(?:calls|depends on)$", lead):
        kind = "callees"
    else:
        return
    if service is None or cf._FORBIDDEN_HEADING.search(reader.place.heading_path) or _FORBIDS.search(lead):
        return
    neighbours = heading in ("neighbours", "neighbors")
    spans = _items(reader)
    if not spans:
        return
    listed, none, unclear, rows = [], False, False, []
    for a, b in spans:
        part = reader.plain[a:b]
        if reader.place.kind == "list" and (cf._NOT_PRESENT.search(part) or _NEGATION.search(part)):
            unclear = True
            continue
        run, _ = _name_run(reader, a, b)
        if run:
            listed += [name.service for name in run]
            rows.append((run[0].start, run[-1].end))
        elif _SAYS_NONE.fullmatch(part.strip(" .\n")):
            none = True
            rows.append((a, b))
        elif reader.known.names.find(reader.plain, a, b):
            unclear = True
    if not listed and not none:
        if unclear:
            reader._skip("the list cannot be read", "dependencies", spans[0][0])
        return
    is_open = bool(unclear or _OPEN.search(_section(reader)) or _OPEN.search(intro)
                   or any(_OPEN.search(reader.plain[a:b]) for a, b in spans))
    to_check = ""
    if neighbours:
        to_check = "neighbours may be callers as well as called services"
        if not all(one in {f.node_id for f in _facts(reader.known, service, ())} for one in listed):
            return
    elif heading in ("consumers", "clients", "dependents", "dependants"):
        to_check = f"\u201c{heading}\u201d may mean more or less than who calls the service"
    label = "callers" if kind == "callers" else "calls"
    yield _make(reader, kind, service, "list item" if reader.place.kind == "list" else "table row", label,
                rows[0][0], rows[0][1], listed, complete=not is_open, to_check=to_check)


def _items(reader) -> list[tuple[int, int]]:
    """The names of a list's items or of a table's service column, as spans."""
    plain = reader.plain
    if reader.place.kind == "list":
        spans = []
        for match in re.finditer(r"(?m)^([ \t]*)(?:[-+]|\d+[.)]|  ?(?=\S))?[ \t]*", plain):
            line = reader.text[match.start():].partition("\n")[0]
            marker = re.match(r"([ \t]*)(?:[-*+]|\d+[.)])[ \t]+", line)
            if marker and len(marker[1]) < 2:
                a = match.start() + marker.end()
                stop = plain.find("\n", a)
                b = len(plain.rstrip()) if stop < 0 else stop
                a += len(plain[a:b]) - len(plain[a:b].lstrip())
                if a < b:
                    spans.append((a, b))
        return spans
    lines, offset = [], 0
    for line in plain.split("\n"):
        lines.append((offset, line))
        offset += len(line) + 1
    header = [cf._words(plain[a:b]) for a, b in cf._cells(*lines[0])]
    if not header or not re.fullmatch(r"services?|neighbou?rs?|dependency|dependencies|callers?|name|component", header[0]):
        return []
    if any(_CALLER_LABEL.fullmatch(name) or _CALLEE_LABEL.fullmatch(name) for name in header[1:]):
        return []
    return [cells[0] for line in lines[2:] if len(cells := cf._cells(*line)) > 0]


# --------------------------------------------------------------------------- diagrams

_FENCE = re.compile(r"\s*(?:```|~~~)\s*(\{?\.?[\w-]*)")
_TEXT_ARROW = re.compile(r"\s*(?:\u2192|\u27f6|\u21d2|(?<![-<=])--?>(?!>))\s*")


def diagram(reader) -> Iterator:
    """Arrows of a fenced drawing, or arrows written in running text."""
    if reader.place.kind == "code":
        first, _, body = reader.text.partition("\n")
        match = _FENCE.match(first)
        language = match[1].strip("{.").lower() if match else ""
        offset = len(first) + 1
        if language == "mermaid" or not language and re.match(r"\s*(?:graph|flowchart)\s+(?:TD|TB|LR|RL|BT)\b", body):
            if re.match(r"\s*(?:%%[^\n]*\n\s*)*sequenceDiagram", body):
                yield from _sequence(reader, body, offset)
            elif re.match(r"\s*(?:%%[^\n]*\n\s*|---\n[\s\S]*?\n---\n\s*)*(?:graph|flowchart)\b", body):
                yield from _draw(reader, *_mermaid(reader, body, offset))
        elif language in ("dot", "graphviz") or not language and re.match(r"\s*(?:strict\s+)?digraph\b", body):
            yield from _draw(reader, *_dot(reader, body, offset))
        elif language in ("plantuml", "puml", "uml") or body.lstrip().startswith("@startuml"):
            if re.search(r"(?m)^\s*(?:participant|actor)\b", body):
                yield from _sequence(reader, body, offset)
            else:
                yield from _draw(reader, *_plantuml(reader, body, offset))
        elif language in ("", "text", "txt", "ascii", "plaintext"):
            yield from _draw(reader, *_arrows(reader, offset, len(reader.text)))
    elif reader.place.kind in ("para", "list"):
        yield from _draw(reader, *_arrows(reader, 0, len(reader.plain)), prose=True)


def _lines(body: str, offset: int) -> Iterator[tuple[int, str]]:
    for line in body.split("\n"):
        if not line.strip().startswith(("```", "~~~")):
            yield offset, line
        offset += len(line) + 1


def _resolve(reader, label: str) -> int | None:
    """The service that a node of a drawing stands for."""
    label = re.sub(r"<[^>]*>|\\n", " ", label).strip().strip("\"'` []()")
    found = reader.known.names.exactly(label)
    if found is not None:
        return found
    services = {name.service for name in reader.known.names.find(label)}
    return services.pop() if len(services) == 1 else None


class _Drawing:
    def __init__(self, reader) -> None:
        self.reader = reader
        self.alias: dict[str, str] = {}
        self.edges: list[tuple] = []        # (caller, callee, start, end, why it is not certain)
        self.drawn: dict[int, int] = {}     # service -> where it stands

    def node(self, token: str, at: int) -> int | None:
        token = token.strip()
        service = _resolve(self.reader, self.alias.get(token, token))
        if service is not None:
            self.drawn.setdefault(service, at)
        return service

    def edge(self, a: str, b: str, start: int, end: int, doubt: str = "") -> None:
        caller, callee = self.node(a, start), self.node(b, start)
        if caller is not None and callee is not None and caller != callee:
            self.edges.append((caller, callee, start, end, doubt))

    def result(self) -> tuple:
        return self.edges, set(self.drawn), self.drawn


def _label_doubt(label: str) -> str | None:
    """What the words on an arrow do to it: None when it is no call."""
    if re.search(r"\b(?:not|never|forbidden|blocked|denied|no longer)\b|^\s*x\s*$", label, re.I):
        return None
    if re.search(r"\b(?:publish\w*|event\w*|consum\w*|subscri\w*|replicat\w*|stream\w*|respon\w*|reply|deploy\w*|then|next"
                 r"|data|notif\w*)\b", label, re.I):
        return "the label of the arrow speaks of data or order rather than a call"
    return ""


def _mermaid(reader, body: str, offset: int) -> tuple:
    drawing = _Drawing(reader)
    lines = [(at, line) for at, line in _lines(body, offset)
             if not re.match(r"\s*(?:%%|graph\b|flowchart\b|subgraph\b|end\s*$|classDef\b|class\b|style\b|linkStyle\b|click\b|direction\b)", line)]
    shape = re.compile(r"(?<![\w-])([A-Za-z0-9_][\w-]*?)\s*(\[\[|\[\(|\(\[|\(\(|\{\{|\[|\(|\{|>(?=\"))\s*(\"[^\"]*\"|[^\]\)\}|]*?)\s*(\]\]|\)\]|\]\)|\)\)|\}\}|\]|\)|\})")
    for _, line in lines:
        for match in shape.finditer(line):
            drawing.alias[match[1]] = match[3].strip("\"")
    link = re.compile(r"\s*(<?(?:-{2,}|={2,}|-\.+-)(?:>|x(?![\w-])|o(?![\w-]))?)(?:\s*\|([^|]*)\|)?\s*")
    for at, line in lines:
        clean = shape.sub(lambda m: m[1] + " " * (len(m.group()) - len(m[1])), line)
        clean = re.sub(r"(?<![-=.])(--|==|-\.)\s+(?![->.|])([^|>]*?)\s+(\.?-->|==>|\.->|---)",
                       lambda m: f"{'-.->' if m[1] == '-.' else '-->'}|{m[2]}|", clean)
        pieces = link.split(clean.rstrip(" ;"))
        for i in range(0, len(pieces) - 1, 3):
            arrow, label = pieces[i + 1], pieces[i + 2] or ""
            left = [part for part in re.sub(r":::\w+", "", pieces[i]).split("&") if part.strip()]
            right = [part for part in re.sub(r":::\w+", "", pieces[i + 3]).split("&") if part.strip()]
            if arrow.endswith("x") or not arrow.endswith((">", "o")) and not arrow.startswith("<"):
                continue                # a blocked call, or a line without direction
            doubt = _label_doubt(label)
            if doubt is None:
                continue
            if "." in arrow:
                doubt = doubt or "a dashed arrow may mean something else than a call"
            for a in left:
                for b in right:
                    drawing.edge(a, b, at, at + len(line.rstrip()), doubt)
                    if arrow.startswith("<"):
                        drawing.edge(b, a, at, at + len(line.rstrip()), doubt)
        for token in re.split(r"[&;]", pieces[0]) if len(pieces) == 1 else []:
            drawing.node(token, at)
    return drawing.result()


def _dot(reader, body: str, offset: int) -> tuple:
    drawing = _Drawing(reader)
    if not re.match(r"\s*(?:strict\s+)?digraph\b", body):
        return drawing.result()
    lines = list(_lines(body, offset))
    for _, line in lines:
        for match in re.finditer(r"(\"[^\"]+\"|\w+)\s*\[([^\]]*)\]", line):
            label = re.search(r"\blabel\s*=\s*\"([^\"]*)\"", match[2])
            if label and "->" not in line:
                drawing.alias[match[1].strip("\"")] = label[1]
    for at, line in lines:
        for statement in line.split(";"):
            if re.match(r"\s*(?://|#|(?:di|sub)?graph\b|node\s*\[|edge\s*\[)", statement):
                continue
            attrs = " ".join(re.findall(r"\[([^\]]*)\]", statement))
            label = re.search(r"\blabel\s*=\s*\"([^\"]*)\"", attrs)
            doubt = _label_doubt(label[1]) if label else ""
            if doubt is None or re.search(r"color\s*=\s*\"?red|arrowhead\s*=\s*\"?(?:tee|none|cross)", attrs):
                continue
            if re.search(r"style\s*=\s*\"?(?:dashed|dotted)", attrs):
                doubt = doubt or "a dashed arrow may mean something else than a call"
            parts = [part.strip(" {}\t\"") if "{" not in part else part for part in re.sub(r"\[[^\]]*\]", "", statement).split("->")]
            groups = [[one.strip(" \t\"{}") for one in re.split(r"[,\s]+(?=(?:[^\"]*\"[^\"]*\")*[^\"]*$)", part.strip(" {}"))
                       if one.strip()] if "{" in part else [part.strip(" \t\"{}")] for part in parts]
            for left, right in zip(groups, groups[1:]):
                for a in left:
                    for b in right:
                        drawing.edge(a, b, at, at + len(line.rstrip()), doubt)
            if len(groups) == 1:
                drawing.node(groups[0][0] if groups[0] else "", at)
    return drawing.result()


def _plantuml_aliases(drawing: _Drawing, body: str) -> None:
    kinds = r"(?:component|node|rectangle|service|participant|actor|interface|database|queue|cloud|boundary|control|entity)"
    for match in re.finditer(rf"(?m)^\s*{kinds}\s+\"([^\"]+)\"\s+as\s+(\w+)", body):
        drawing.alias[match[2]] = match[1]
    for match in re.finditer(r"\[([^\]\n]+)\]\s+as\s+(\w+)", body):
        drawing.alias[match[2]] = match[1]
    for match in re.finditer(rf"(?m)^\s*{kinds}\s+([\w-]+)\s+as\s+\"([^\"]+)\"", body):
        drawing.alias[match[1]] = match[2]


_UML_NODE = r"(\[[^\]]+\]|\"[^\"]+\"|[\w-]+(?<!-))"


def _plantuml(reader, body: str, offset: int) -> tuple:
    drawing = _Drawing(reader)
    _plantuml_aliases(drawing, body)
    edge = re.compile(rf"^\s*{_UML_NODE}\s*(<\|?[-.]+(?:\w+[-.]+)?|[-.]+(?:\w+[-.]+)?\|?>)\s*{_UML_NODE}\s*(?::\s*(.*?))?\s*$")
    for at, line in _lines(body, offset):
        match = edge.match(line)
        if not match:
            continue
        a, arrow, b = match[1], match[2], match[3]
        doubt = _label_doubt(match[4] or "")
        if doubt is None:
            continue
        if "." in arrow:
            doubt = doubt or "a dashed arrow may mean something else than a call"
        if arrow.startswith("<"):
            a, b = b, a
        drawing.edge(a.strip("[]\""), b.strip("[]\""), at, at + len(line.rstrip()), doubt)
    return drawing.result()


def _sequence(reader, body: str, offset: int) -> Iterator:
    """Messages of a sequence diagram: requests only, and never a whole list."""
    drawing = _Drawing(reader)
    _plantuml_aliases(drawing, body)
    for match in re.finditer(r"(?m)^\s*(?:participant|actor)\s+([\w-]+)\s+as\s+([^\n\"]+?)\s*$", body):
        drawing.alias[match[1]] = match[2]
    message = re.compile(rf"^\s*{_UML_NODE}\s*(->>|->)\s*[+-]?\s*{_UML_NODE}\s*(?::\s*(.*))?$")
    for at, line in _lines(body, offset):
        if match := message.match(line):
            if _label_doubt(match[4] or "") == "":
                drawing.edge(match[1].strip("\""), match[3].strip("\""), at, at + len(line.rstrip()))
    calls: dict[int, list] = defaultdict(list)
    for edge in drawing.edges:
        calls[edge[0]].append(edge)
    for caller, edges in calls.items():
        yield _make(reader, "diagram", caller, "diagram", "diagram", edges[0][2], edges[0][3],
                    [edge[1] for edge in edges], complete=False,
                    to_check="a sequence diagram shows one run, and an arrow may be a message")


def _arrows(reader, start: int, end: int) -> tuple:
    """"quillfin \u2192 osmund", "a -> b -> c", "a \u2192 b, c" between names of services."""
    drawing = _Drawing(reader)
    plain = reader.plain
    for at, line in _lines(plain[start:end], start):
        if not _TEXT_ARROW.search(line):
            continue
        if re.search(r"\b(?:renamed?|moved?|replac\w*|migrat\w*|formerly|was|were|not|never|instead)\b", line, re.I):
            if len(reader.known.names.find(line)) >= 2:
                reader._skip("an arrow in a line about a change or a denial", "dependencies", at)
            continue
        for arrow in _TEXT_ARROW.finditer(line):
            position = at + arrow.start()
            before = [n for n in reader.known.names.find(plain, at, position) if not plain[n.end:position].strip()]
            run, _ = _name_run(reader, at + arrow.end(), at + len(line))
            for a in before:
                for b in run:
                    if a.service != b.service:
                        drawing.drawn.setdefault(a.service, a.start)
                        drawing.drawn.setdefault(b.service, b.start)
                        drawing.edges.append((a.service, b.service, a.start, b.end, ""))
    return drawing.result()


def _draw(reader, edges: list, drawn: set, at: dict, prose: bool = False, table: bool = False) -> Iterator:
    """What a drawing claims: for whom it is a list of calls, and for whom only the arrows count."""
    if not edges and not drawn:
        return
    heading = reader.place.heading_path
    title = _section(reader)
    if cf._FORBIDDEN_HEADING.search(heading):
        reader._skip("under a heading about what is not allowed", "dependencies", 0)
        return
    if _OTHER_STATE.search(title):
        reader._skip("a drawing of another state than the present one", "dependencies", 0)
        return
    page = reader.place.title_service
    doubt = "the heading says that the drawing shows something else than calls" if _NOT_CALLS.search(title) else ""
    is_open = bool(_OPEN.search(title))
    calls: dict[int, list] = defaultdict(list)
    for edge in edges:
        calls[edge[0]].append(edge)
    words = cf._plain(title)
    names = reader.known.names.find(words)
    is_map = not prose and bool(_MAP_HEADING.search(words if not names else words[:names[0].start] + words[names[0].end:]))
    full = {caller for caller, out in calls.items() if len({e[1] for e in out}) >= 2}
    if is_map and page is not None and page in calls:
        full.add(page)
    elif is_map and page is None and len(calls) >= 2:
        full |= drawn
    for caller in sorted(full | set(calls)):
        out = calls.get(caller, [])
        sure = [e for e in out if not e[4]]
        unsure = [e for e in out if e[4]]
        start, end = (out[0][2], out[0][3]) if out else (at.get(caller, 0), at.get(caller, 0) + 1)
        if not out and caller not in at:
            continue
        targets = [e[1] for e in sure]
        dashed = [e[1] for e in unsure]
        yield _make(reader, "diagram", caller, "diagram", "diagram", start, end,
                    targets + [one for one in dashed if one in {f.node_id for f in _facts(reader.known, caller, ())}],
                    complete=caller in full and not is_open, to_check=doubt, named=drawn)
        extra = [e for e in unsure if e[1] not in {f.node_id for f in _facts(reader.known, caller, ())}]
        if extra:
            yield _make(reader, "diagram", caller, "diagram", "diagram", extra[0][2], extra[0][3],
                        [e[1] for e in extra], complete=False, to_check=extra[0][4])
    # A page's drawing of who calls its service.
    into = [e for e in edges if page is not None and e[1] == page]
    if into and not is_open and (len({e[0] for e in into}) >= 2 or is_map):
        yield _make(reader, "callers", page, "diagram", "diagram", into[0][2], into[0][3], [e[0] for e in into],
                    to_check=doubt or (PROSE_CALLERS if prose else ""),
                    named=drawn - full)


# --------------------------------------------------------------------------- passages and pages

def passage(reader) -> Iterator:
    """Statements that a passage makes as a whole."""
    yield from diagram(reader)
    yield from heading_list(reader)


class Page:
    """What a document says as a whole: which passage opens a section, and whom it gives as called."""

    def __init__(self, known, passages: list) -> None:
        self.first: set[int] = set()
        self.intro: dict[int, str] = {}
        seen, before = set(), ""
        for place, text in passages:
            if place.kind != "heading":
                if place.heading_path not in seen:
                    seen.add(place.heading_path)
                    self.first.add(place.start_line)
                self.intro[place.start_line] = before
                before = text if place.kind == "para" else ""
            else:
                before = ""
        self.claims: dict[int, set[int]] = defaultdict(set)

    def read_claims(self, known, passages: list) -> None:
        tally = cf._Tally()
        for place, text in passages:
            for statement in cf._PassageReader(known, place, text, tally).read():
                if statement.check != "dependencies" or statement.kind == "neighbours":
                    continue
                if statement.kind == "callers":
                    for caller in statement.services:
                        self.claims[caller].add(statement.service)
                else:
                    self.claims[statement.service].update(statement.services)
