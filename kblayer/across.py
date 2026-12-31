"""One kind of fact across all services, as a compact table.

Read from the same map and by the same rules as ``facts``. The layer compares a value with a
number only where a question states a plain comparison; everything else is left to the reader.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Callable
from fractions import Fraction

from kblayer import conformance, sysmap, verdicts
from kblayer import facts as sheets

#: The kinds that can be given for all services at once.
KINDS = ("owner", "version", "port", "timeout", "retries", "rate", "body", "memory", "replicas", "calls", "callers")
#: Subjects of ``kb_facts`` that mean every service.
EVERY = ("*", "all services", "all")
ABOUT_ROWS = ("Each row: service | value | environment (- : none named) | file:line | marks. In a file given as a "
              "letter, look the letter up under 'files'; * there stands for the row's service.")
MEANING = "What the files say, not what is true. A service that is not in a row is not thereby without a value."

_MANY = re.compile(
    r"\s*(?:in [\w-]+,? )?(?:which|what|how many|list|name|show|tell)(?: (?:of|the|our|all|these|me|are))*"
    r" (?:services?|programs?|apps?|applications?|components?)(?![\w-])", re.I)
_SUPERLATIVE = re.compile(r"(?<![\w-])(longest|highest|largest|biggest|most|shortest|lowest|smallest|fewest|least)(?![\w-])", re.I)
_ASCENDING = ("shortest", "lowest", "smallest", "fewest", "least")
_WHICH = re.compile(r"(?<![\w-])(?:which|what)(?![\w-])", re.I)
_UNSTATED = re.compile(r"(?<![\w-])(?:no|without(?: an?)?|missing|lacks?) (?:stated |known )?owner|owner(?:less| is missing)", re.I)
_OWNED = re.compile(r"(?<![\w-])(?:own|owns|owned|maintains?|maintained|responsible)(?![\w-])", re.I)
#: Most roots named with a table; they only help to narrow the next question.
MAX_ROOTS = 12
#: A team or a service that a question names, to say that it is not known.
_ASKED_NAME = re.compile(
    r"(?:(?:does|do) (?:the )?(?P<team>[\w-]{1,60}(?: [\w-]{1,40}){0,2}?)(?: team| squad| crew)? own"
    r"|owned by (?:the )?(?:team |squad )?(?P<by>[\w-]{1,60})(?: team| squad)?\s*\??$"
    r"|(?:services?|programs?|apps?) calls? (?:the )?(?P<callee>[\w-]{1,60})\s*\??$)", re.I)

_NUMBER = r"(?P<n>\d{1,9}(?:\.\d{1,3})?) ?(?P<unit>ms|msec|milliseconds?|s|secs?|seconds?|minutes?|mins?|m|hours?|h" \
          r"|bytes|[kmg]i?b|[mg]i)?(?![\w.])"
_BEFORE = re.compile(rf"(?<![\w-])(?P<op>at least|at most|no more than|more than|fewer than|less than|above|over|below|under"
                     rf"|exactly) {_NUMBER}", re.I)
_AFTER = re.compile(rf"(?<![\w.]){_NUMBER}(?: [a-z]+)? (?P<op>or more|or longer|or higher|or above|or fewer|or less|or lower)", re.I)
_PORT = re.compile(r"(?<![\w-])port (?P<n>\d{1,5})(?![\w.])", re.I)
_OPERATORS: dict[str, Callable[[Fraction, Fraction], bool]] = {
    **dict.fromkeys(("at least", "or more", "or longer", "or higher", "or above"), lambda a, b: a >= b),
    **dict.fromkeys(("at most", "no more than", "or fewer", "or less", "or lower"), lambda a, b: a <= b),
    **dict.fromkeys(("more than", "above", "over"), lambda a, b: a > b),
    **dict.fromkeys(("fewer than", "less than", "below", "under"), lambda a, b: a < b),
    "exactly": lambda a, b: a == b,
}


class Condition:
    """A plain comparison with a number, as a question states it."""

    def __init__(self, kind: str, operator: str, shown: str, value: Fraction, types: str) -> None:
        self.kind, self.operator, self.shown, self.value, self.type = kind, operator, shown, value, types

    def holds(self, atom) -> bool:
        return atom is not None and atom.type == self.type and _OPERATORS[self.operator](Fraction(atom.norm), self.value)


def condition_of(query: str, kind: str) -> Condition | None:
    """The comparison of a question, or None when it states none that can be evaluated."""
    text = " ".join(query.split())
    match = _BEFORE.search(text) or _AFTER.search(text)
    if match is None and kind == "port" and (port := _PORT.search(text)):
        return Condition(kind, "exactly", f"port {port['n']}", Fraction(port["n"]), "number")
    if match is None:
        return None
    operator, number, unit = match["op"].lower(), match["n"], match["unit"] or ""
    shown = " ".join(match.group().split())
    if kind in ("retries", "replicas", "port") and not unit:
        return Condition(kind, operator, shown, Fraction(number), "number")
    if kind in ("timeout", "body", "memory") and unit:
        atom = conformance._single_atom(f"{number} {unit}", ("duration", "size"))
        wanted = "duration" if kind == "timeout" else "size"
        return Condition(kind, operator, shown, Fraction(atom.norm), wanted) if atom and atom.type == wanted else None
    if kind == "rate" and (period := re.search(r"(?:per|a|an|each) (second|minute|hour)", text, re.I)):
        [atom] = conformance._rate_atoms(f"{number} requests per {period[1].lower()}", "")
        return Condition(kind, operator, f"{shown} per {period[1].lower()}", Fraction(atom.norm), "number")
    return None


class _Row:
    """One value of one service."""

    def __init__(self, sheet: sheets.Sheet, service: int, kind: str, group) -> None:
        entry = sheet.entry(kind, group, service)
        self.service = sheet.name(service)
        self.value = entry["value"]
        self.environment = entry.get("environment", "")
        self.at = entry["at"]
        self.path = sheet._paths.get(self.at, "")
        self.unsure = bool(group.unsure)
        self.environments = group.environments
        self.marks = ["unsure"] if group.unsure else []
        if all(sheet.files.get((f.root_id, f.path), {"kind": ""})["kind"] == "doc" for f in group.facts):
            self.marks.append("only a page says so")
        self.atom = None
        if kind == "port" and group.norm.isdigit():
            self.atom = conformance._number_atom(group.norm, group.norm)
        elif kind in sheets._VALUES:
            fact = sheet._best[id(entry)]
            try:
                self.atom = conformance._fact_atom(sheets._VALUES[kind], fact)
            except ValueError:
                self.atom = None


def _scope(sheet: sheets.Sheet) -> tuple[list[int], list[str]]:
    """The services that have a file or a fact in the scope, and the roots that hold them."""
    tables = (sheet.known.owners, sheet.known.ports, sheet.known.dependencies, sheet.known.values,
              sheet.known.settings, sheet.known.endpoints)
    services, roots = [], set()
    for service in sorted(set(sheet.known.group.values()), key=sheet.name):
        places = {fact.root_id for table in tables for fact in table.get(service, ())}
        if sheet.allows:
            places |= {root for root, _ in sheet.own_files(service) | sheet.own_pages(service)}
            if not places:
                continue
        services.append(service)
        roots |= places
    return services, sorted(verdicts.one_line(sheet.labels[root], 100) for root in roots)


def _rows(sheet: sheets.Sheet, kind: str, environment: str, services: list[int]) -> tuple[list[_Row], list[str]]:
    rows, silent = [], []
    for service in services:
        groups, _ = sheet.groups(service, kind, environment)
        if kind == "version":
            groups = [group for group in groups if group.label != "version in the API description"] or groups
        own = [_Row(sheet, service, kind, group) for group in groups]
        if not own:
            for claim in [] if kind == "callers" else sheet.only_on_pages(service, kind, environment):
                row = _Claim(sheet, service, claim)
                own.append(row)
        if not own:
            silent.append(sheet.name(service))
        certain = [row for row in own if not row.unsure]
        if kind not in ("calls", "callers") and any(
                sum(environment_ in row.environments for row in certain) > 1
                for environment_ in {e for row in certain for e in row.environments}):
            for row in own:
                row.marks.append("sources differ")
        rows += own
    return rows, silent


class _Claim(_Row):
    """A value that only pages state, found by a reader."""

    def __init__(self, sheet: sheets.Sheet, service: int, claim: dict) -> None:
        self.service, self.value, self.at = sheet.name(service), claim["value"], claim["at"]
        self.environment = claim.get("environment", "")
        self.path = sheet._paths.get(self.at, "")
        self.unsure, self.environments, self.atom = True, set(), None
        self.marks = ["only a page says so"]


def _shown(rows: list[_Row]) -> tuple[list[str], dict[str, str]]:
    """The rows as strings, with the files that recur given once."""
    patterns = []
    for row in rows:
        file, _, line = row.at.rpartition(":")
        if not line.isdigit():
            file, line = row.at, ""
        patterns.append((re.sub(rf"(?<![\w]){re.escape(row.service)}(?![\w])", "*", file), line))
    counts: dict[str, int] = defaultdict(int)
    for pattern, _ in patterns:
        counts[pattern] += 1
    letters: dict[str, str] = {}
    made = []
    for row, (pattern, line) in zip(rows, patterns):
        if counts[pattern] > 1:
            if pattern not in letters:
                number = len(letters)
                letters[pattern] = chr(65 + number % 26) + (str(number // 26) if number > 25 else "")
            at = letters[pattern] + (f":{line}" if line else "")
        else:
            at = row.at
        parts = [row.service, row.value, row.environment.replace("production", "prod") or "-", at, ", ".join(row.marks)]
        made.append(" | ".join(parts).rstrip(" |"))
    return made, {letter: pattern for pattern, letter in letters.items()}


def _next(kind: str, environment: str, skip: int) -> str:
    """How to ask for more. A table that was ordered by a condition is asked for from its start."""
    name = sheets._ENVIRONMENT_NAMES.get(environment, environment)
    spoken = f", environment {name}" if name else ""
    typed = f" --environment {name}" if name else ""
    if skip:
        return (f'kb_facts with subject "*", kind "{kind}"{spoken} and skip {skip} '
                f'(or kblayer facts "*" --kind {kind}{typed} --skip {skip})')
    return f'The whole table, by service: kb_facts with subject "*" and kind "{kind}"{spoken} (or kblayer facts "*" --kind {kind}{typed})'


def table(sheet: sheets.Sheet, kind: str, environment: str, cap: int, size: Callable[[dict], int], head: dict,
          *, skip: int = 0, condition: Condition | None = None, order: str = "", unstated: bool = False) -> dict:
    """The table of one kind, at most ``cap`` characters by ``size``; ``skip`` rows were given before.

    ``condition`` puts the services that meet it under ``matching``. ``order`` is a superlative
    of the question: then the rows go by value. ``unstated``: the question asks who states nothing.
    """
    title = sheets._TITLES[kind]
    services, roots = _scope(sheet)
    rows, silent = _rows(sheet, kind, environment, services)
    result = {**head, "kind": title, "across": f"{len(services)} services", "meaning": MEANING}
    if environment:
        result["environment"] = sheets._ENVIRONMENT_NAMES.get(environment, environment)
    if len(roots) > 1:
        result["roots"] = roots[:MAX_ROOTS]
        if len(roots) > MAX_ROOTS:
            result["more_roots"] = len(roots) - MAX_ROOTS
    matching: list[_Row] = []
    if condition:
        matching = [row for row in rows if not row.unsure and condition.holds(row.atom)]
        where = f"in {result['environment']}" if environment else "in any environment"
        unclear = sum(row.unsure or row.atom is None for row in rows)
        result["rule"] = f"{title} {condition.shown} {where}, by the normalised value, unsure values not counted"
        result["number_matching"] = len({row.service for row in matching})
        if unclear:
            result["not_evaluated"] = f"{unclear} rows are unsure or give no comparable value; read them."
        rows = [row for row in rows if row not in matching]
    else:
        result["compare"] = "The layer did not evaluate a condition: compare the values of the rows yourself."
    if order:
        ascending = order in _ASCENDING
        rows.sort(key=lambda row: (row.atom is None or row.unsure,
                                   (1 if ascending else -1) * Fraction(row.atom.norm) if row.atom else 0))
        result["ordered"] = f"by value, {'smallest' if ascending else 'largest'} first; unsure and unreadable ones last"
    if unstated:
        rows = []
        result["matching_rule"] = f"no {title} stated in a file that was read"
    ordered = [*matching, *rows]
    if silent:
        line = ", ".join(silent)
        room = max(300, cap // (2 if unstated else 4))
        if len(line) > room:
            kept = line[:room].rsplit(", ", 1)[0]
            line = f"{kept}, and {len(silent) - len(kept.split(', '))} more"
        result["not_stated_or_not_read_for"] = line if skip == 0 or unstated else f"{len(silent)} services; see the first part"
    result["about_rows"] = ABOUT_ROWS
    total, taken = len(ordered), len(ordered[skip:])
    while True:
        part = ordered[skip:skip + taken]
        strings, files = _shown(part)
        made = {**result, "files": files}
        if condition:
            count = sum(row in matching for row in part)
            made |= {"matching": strings[:count], "other_rows": strings[count:]}
        else:
            made["rows"] = strings
        left = total - skip - len(part)
        if left:
            made["rows_left"] = left
            made["next"] = _next(kind, environment, 0 if condition or order else skip + len(part))
        made["truncated"] = bool(left)
        over = size(made) - cap
        if over <= 0 or taken <= 1:
            break
        taken -= max(1, min(taken - 1, over // 60))
    sheet.row_paths = [row.path for row in part if row.path]
    return made


def _is_known(sheet: sheets.Sheet, name: str) -> bool:
    """Whether a name is that of a service or of an owner."""
    key = sheet.known.teams.key(name)
    return sheet.known.names.exactly(name) is not None or any(
        fact.norm == key for facts in sheet.known.owners.values() for fact in facts)


def lead(sheet: sheets.Sheet, query: str, question: sheets.Question, cap: int, size: Callable[[dict], int]) -> dict | None:
    """The table or list for a question about many services, or None."""
    text = " ".join(verdicts.strip_controls(query).split())
    asked = _ASKED_NAME.search(text)
    team = asked and (asked["team"] or asked["by"])
    if team and sheet.known.teams.key(team) in sheet.known.teams.keys:
        # "the team kilo": in a sentence a name of one word is only found by its place.
        made = sheets._other_subject(sheet, team, question, cap, size, {})
        if made.get("services"):
            return made
    superlative = _SUPERLATIVE.search(text)
    if not (_MANY.match(text) or superlative and _WHICH.search(text) and sheets.asks(text)):
        return None
    if _OWNED.search(text) and sheet.known.teams.find(text):
        made = sheets._other_subject(sheet, text, question, cap, size, {})
        if made.get("services"):
            return made
    name = asked and (asked["team"] or asked["by"] or asked["callee"])
    if name and name.lower() not in ("a", "any", "each", "no", "which", "one", "it") and not _is_known(sheet, name):
        return {"message": f"No known service or owner is called {verdicts.show_name(name)}. Nothing was guessed.",
                "known_owners": sorted({sheet.name_of_owner(service) for service in sheet.known.owners} - {""})[:20]}
    if len(question.kinds) != 1 or question.kinds[0] not in KINDS:
        return None
    kind = question.kinds[0]
    condition = condition_of(text, kind)
    order = superlative[1].lower() if superlative and not condition and kind in sheets._VALUES else ""
    return table(sheet, kind, question.environment, cap, size, {}, condition=condition, order=order,
                 unstated=kind == "owner" and _UNSTATED.search(text) is not None)
