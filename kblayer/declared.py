"""Places where an organisation says that a kind of fact lives.

A file named ``kblayer-sources.toml``, anywhere in a scanned root, holds entries such as ::

    [[fact]]
    kind = "owner"                          # one of KINDS
    files = "registry/services.toml"        # or a pattern; "other-root:path" for another root
    service = "name"                        # the key that names the service in each record
    value = "squad"                         # the key that holds the fact

Instead of a key, ``service`` may be "@key" (records are kept under the name of the service),
"@file" (the file is named after it) or "@folder". ``value`` may be a dotted path. Optional are
``records`` (dotted path of the collection), ``unit`` and ``environment``.

Facts found this way have the origin "declared": they outrank whatever the readers find, and a
finding against them cites a declared source. An entry that cannot be used is reported among the
files that could not be read; it is never replaced by a guess. The guide for people is
``docs/guides/declaring-sources.md``.
"""

from __future__ import annotations

import re
import tomllib
from collections.abc import Iterator
from fnmatch import fnmatchcase

from kblayer import generic, records, redact, sysmap
from kblayer.yamlite import Node

FILE_NAME = "kblayer-sources.toml"
#: Kind as declared -> kind of the generic reader.
KINDS = {kind: kind for kind in ("timeout", "retries", "replicas", "memory_limit", "rate", "max_body", "version", "port")}
KINDS |= {"owner": "owner", "dependencies": "dependency"}
_REQUIRED = ("kind", "files", "service", "value")
_OPTIONAL = ("records", "unit", "environment")
_UNITS = {"ms": "MS", "s": "SECONDS", "minutes": "MINUTES", "bytes": "BYTES", "KB": "KB", "MB": "MB", "GB": "GB",
          "per second": "PER_SECOND", "per minute": "PER_MINUTE", "per hour": "PER_HOUR"}


def _entries(file) -> list:
    entries = tomllib.loads(file.text).get("fact", [])
    return entries if isinstance(entries, list) else [entries]


def service_names(files: list) -> set[str]:
    """Names of services in declared places, as written; a register may be the only list of them."""
    found: set[str] = set()

    def visit(key: str, node: Node) -> None:
        named = _at(node, key)
        if named is not None and named.kind == "scalar" and re.fullmatch(r"[A-Za-z][\w-]*(?:[ .][\w-]+)*", named.text):
            found.add(named.text)
        for child in [*node.items, *(value for _, value in node.entries)]:
            visit(key, child)

    for file in files:
        try:
            entries = _entries(file) if file.name == FILE_NAME else []
        except tomllib.TOMLDecodeError:
            continue                            # reported by ``read``
        for entry in entries:
            if _problem(entry) or entry["service"].startswith("@"):
                continue
            for source in _matching(entry["files"], file, files):
                try:
                    for document in records.read(source.path, source.text):
                        top = _at(document, entry["records"]) if entry.get("records") else document
                        visit(entry["service"], top or Node("map", 0))
                except (ValueError, RecursionError):
                    continue                    # reported by ``read``
    return found


def read(files: list, facts, names: generic.Names) -> list[generic.Fact]:
    """The facts of every declaration in the scan."""
    found: list[generic.Fact] = []
    for file in files:
        if file.name != FILE_NAME:
            continue
        try:
            entries = _entries(file)
        except tomllib.TOMLDecodeError as error:
            facts.refuse(file, str(error))
            continue
        for number, entry in enumerate(entries, start=1):
            problem = _problem(entry)
            own = [] if problem else list(_facts_of(entry, file, files, facts, names))
            if problem or not own:
                facts.refuse(file, f"fact {number}: {problem or 'no value of a known service was found there'}")
            found += own
    return list(dict.fromkeys(found))


def _problem(entry) -> str:
    if not isinstance(entry, dict) or any(not isinstance(value, str) for value in entry.values()):
        return "every key needs a text as its value"
    missing = [key for key in _REQUIRED if not entry.get(key)]
    unknown = sorted(set(entry) - {*_REQUIRED, *_OPTIONAL})
    if missing or unknown:
        return f"missing: {', '.join(missing) or 'nothing'}; unknown: {', '.join(unknown) or 'nothing'}"
    if entry["kind"] not in KINDS:
        return f"unknown kind; use one of {', '.join(sorted(KINDS))}"
    if entry.get("unit") and entry["unit"] not in _UNITS:
        return f"unknown unit; use one of {', '.join(_UNITS)}"
    return ""


def _facts_of(entry: dict, declaration, files: list, facts, names: generic.Names) -> Iterator[generic.Fact]:
    for file in _matching(entry["files"], declaration, files):
        try:
            documents = records.read(file.path, file.text)
        except (ValueError, RecursionError) as error:
            facts.refuse(file, str(error))
            continue
        stated = entry.get("environment", "")
        path_environment = frozenset({sysmap.environment_word(stated) or stated.lower()}) if stated \
            else sysmap.path_environments(file.path)
        for document in documents:
            for service, record in _records(entry, file, document, names):
                node = _at(record, entry["value"])
                if ("service", service) not in facts.names or node is None:
                    continue
                for text, norm, kind, line in _values(entry, node, names):
                    yield generic.Fact(("service", service), kind, text, norm, file.root_id, file.path, line,
                                       entry["value"], path_environment,
                                       witness="list" if kind == "dependency" else "", origin=generic.DECLARED)


def _matching(pattern: str, declaration, files: list) -> list:
    """Files by a path or pattern, relative to the declaration's root or to a named root."""
    label, _, path = pattern.rpartition(":")
    return [file for file in files if file.name != FILE_NAME and fnmatchcase(file.path, path)
            and (file.label == label if label else file.root_id == declaration.root_id)]


def _at(node: Node, path: str) -> Node | None:
    """The value under a dotted path. A key that holds dots itself is found as well."""
    if node.kind != "map":
        return None
    for key, value in node.entries:
        if key.text == path:
            return value
        if path.startswith(key.text + "."):
            found = _at(value, path[len(key.text) + 1:])
            if found is not None:
                return found
    return None


def _records(entry: dict, file, document: Node, names: generic.Names) -> Iterator[tuple[str, Node]]:
    """(service, record) for each record that the declaration means."""
    top = _at(document, entry["records"]) if entry.get("records") else document
    how = entry["service"]
    if top is None:
        return
    if how in ("@file", "@folder"):
        parts = file.path.split("/")
        name = re.sub(r"\..*$", "", parts[-1]) if how == "@file" else parts[-2] if len(parts) > 1 else ""
        if names.resolve(name):
            yield names.resolve(name), top
    elif how == "@key":
        for key, value in top.entries:
            if names.exact(key.text):
                yield names.exact(key.text), value if value.kind == "map" else _single(entry["value"], value)
    else:
        yield from _with_key(how, top, names)


def _single(path: str, value: Node) -> Node:
    """``payroll: north`` read as ``payroll: {<value>: north}``."""
    node = Node("map", value.line)
    records.add(node, path, value.line, value)
    return node


def _with_key(key: str, node: Node, names: generic.Names) -> Iterator[tuple[str, Node]]:
    named = _at(node, key)
    if named is not None and named.kind == "scalar" and names.resolve(named.text):
        yield names.resolve(named.text), node
        return
    for child in [*node.items, *(value for _, value in node.entries)]:
        yield from _with_key(key, child, names)


def _values(entry: dict, node: Node, names: generic.Names) -> Iterator[tuple[str, str, str, int]]:
    """(shown, norm, kind, line) of the values at the declared place."""
    kind = KINDS[entry["kind"]]
    items = node.items if node.kind == "seq" else [node]
    if kind == "dependency":
        if node.kind == "scalar":
            items = [records.scalar(part, node.line) for part in node.text.split(",")]
        targets = [(names.resolve(item.text), item.line) for item in items if item.kind == "scalar" and item.text.strip()]
        yield from ((target, target, kind, line) for target, line in targets if target)
        if not targets:
            yield "", "", kind, node.line       # the service calls nobody
        return
    for item in items:
        text = item.text.strip()
        if item.kind != "scalar" or not text or redact.MARKER in text or records.is_filled_in(text):
            continue
        if kind == "owner":
            name = re.sub(r"^(?:group|team):", "", text)
            yield name, name.lower(), kind, item.line
            continue
        leaf = f"{generic.words_of(entry['value'])}_{_UNITS.get(entry.get('unit', ''), '')}".strip("_")
        found = generic.read_value(kind, leaf, text)
        if found is not None and not found[2]:
            yield found[0], found[0] if kind == "rate" else found[1], found[1] if kind == "rate" else kind, item.line
