"""Readers of public infrastructure formats: facts about services without a model.

Quadlet ``.container`` units and their drop-ins, HAProxy, Kong, KrakenD, Azure API Management
policies, CloudFormation ECS resources, maps of owners in Terraform, and the layouts
``cmd/<name>/`` and ``<name>/Dockerfile``. ``service_names`` says which services only these
name; ``read`` records what the files say. Where the service, the unit or the meaning is not
clear, nothing is recorded, or a fact with a doubt.

Plain facts go where the readers of ``sysmap.py`` put theirs, so that the generic reader does
not repeat them; facts with a doubt go to ``facts.infra_found``. Files of which this module
reads everything are put in ``facts.claimed``, and the generic reader leaves them out; the others that
are read here are put in ``facts.seen``.
"""

from __future__ import annotations

import re
from collections import defaultdict
from fractions import Fraction
from xml.parsers import expat

from kblayer import generic, records, redact, sysmap, yamlite
from kblayer.yamlite import Node

DETECTOR = "infra"

#: Programs that are run or proxied as they come: no service of the estate by their name alone.
_PRODUCTS = frozenset(
    "nginx haproxy envoy traefik kong krakend apache httpd caddy postgres postgresql mysql mariadb mongo mongodb "
    "redis valkey memcached kafka zookeeper rabbitmq nats elasticsearch opensearch prometheus grafana loki jaeger "
    "vault consul minio node nodejs python java golang go ruby php dotnet alpine ubuntu debian spring django "
    "flask fastapi express rails react angular vue".split())
#: Folder names, backend names and program names that say what something is for.
_NOT_A_SERVICE = frozenset(
    "docker dockerfiles build builder builds ci cd devcontainer .devcontainer infra infrastructure ops tool tools "
    "script scripts bin dist release local dev devel debug demo sample samples example examples e2e mock mocks "
    "stub stubs fixture fixtures runtime static default defaults stats errors error sorry maintenance fallback "
    "letsencrypt acme deny blackhole health healthcheck cli ctl admin gen generate generator codegen migrate "
    "migrator migration migrations seed seeder lint linter client".split())


def _clean(name: str, affixes: tuple[str, ...] = ()) -> str:
    """A service name without environment words and the given words at either end, or ''."""
    if not name or len(name) > 60 or records.is_filled_in(name) or "%" in name:
        return ""
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]*", name):
        return ""
    words = [word for word in re.split(r"[-_]", name) if word]
    for end in (-1, 0):
        while len(words) > 1 and (words[end].lower() in affixes or sysmap.environment_word(words[end])):
            words.pop(end)
    found = "-".join(words)
    norm = sysmap.canonical(found)
    if not found or norm in sysmap.GENERIC_NAMES or norm in _PRODUCTS or norm in _NOT_A_SERVICE:
        return ""
    return "" if sysmap.environment_word(found) else found


# --------------------------------------------------------------------------- which file is what

_DROP_IN = re.compile(r"(?:^|/)([^/]+)\.container\.d/[^/]+\.conf$")
_HAPROXY_SECTION = re.compile(r"(global|defaults|frontend|backend|listen|peers|resolvers|userlist|cache|program)\b")


def _quadlet_unit(path: str) -> str:
    """The unit that a file is, or is a drop-in of, or ''."""
    name = path.rsplit("/", 1)[-1]
    if name.endswith(".container"):
        unit = name.removesuffix(".container")
    else:
        match = _DROP_IN.search(path)
        unit = match[1] if match else ""
    return "" if "@" in unit or unit.endswith("-") else unit


def _is_haproxy(file) -> bool:
    name = records.TEMPLATE_SUFFIX.sub("", file.name.lower())
    if not name.endswith((".cfg", ".conf")):
        return False
    text = file.text
    if not re.search(r"^(?:backend|listen)[ \t]+\S", text, re.MULTILINE):
        return False
    return bool(re.search(r"^[ \t]+server[ \t]+\S+[ \t]+\S", text, re.MULTILINE)) and (
        "haproxy" in file.path.lower() or bool(re.search(r"^(?:frontend|defaults)\b", text, re.MULTILINE)))


def _is_apim(file) -> bool:
    return file.name.lower().endswith(".xml") and "<policies" in file.text[:4000]


def is_other_read(path: str, text: str) -> bool:
    """Whether a captured file of unknown type is read here: a policy file of API Management."""
    return path.lower().endswith(".xml") and "<policies" in text[:4000]


def _is_cloudformation(file) -> bool:
    return (file.name.lower().endswith((".yaml", ".yml", ".json", ".template"))
            and "AWS::ECS::" in file.text)


def _gateway_documents(file) -> list[tuple[str, Node]]:
    """("kong" or "krakend", document) of a declarative gateway configuration."""
    low = file.name.lower()
    if not low.endswith((".yaml", ".yml", ".json")):
        return []
    if "_format_version" not in file.text and not ('"backend"' in file.text or "backend:" in file.text):
        return []
    try:
        documents = records.read(file.path, file.text)
    except (ValueError, RecursionError):
        return []
    found = []
    for document in documents:
        if document.kind != "map":
            continue
        if document.get("_format_version") is not None:
            found.append(("kong", document))
        elif any(item.get("backend") is not None for item in _items(document.get("endpoints"))):
            found.append(("krakend", document))
    return found


def _items(node: Node | None) -> list[Node]:
    return [item for item in node.items if item.kind == "map"] if node is not None and node.kind == "seq" else []


def _text(node: Node | None, key: str) -> str:
    """The literal value of a key, or ''."""
    value = node.get(key) if node is not None and node.kind == "map" else None
    if value is None or value.kind != "scalar" or value.is_null:
        return ""
    return "" if records.is_filled_in(value.text) or redact.MARKER in value.text else value.text.strip()


# --------------------------------------------------------------------------- unit files

def _unit_lines(text: str) -> list[tuple[str, str, str, int]]:
    """(section, key, value, line) of a systemd unit; continued lines are joined."""
    found, section = [], ""
    pending, first = "", 0
    for number, raw in enumerate(text.replace("\r\n", "\n").split("\n"), start=1):
        line = raw.strip()
        if line.startswith(("#", ";")):
            continue
        if not pending:
            first = number
        if line.endswith("\\"):
            pending += line[:-1] + " "
            continue
        line, pending = pending + line, ""
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
        elif "=" in line:
            key, _, value = line.partition("=")
            found.append((section, key.strip(), value.strip(), first))
    return found


def _container_name(lines: list[tuple[str, str, str, int]], unit: str) -> str:
    names = [value for section, key, value, _ in lines if section == "Container" and key == "ContainerName"]
    if not names or names[-1] in ("%N", "systemd-%N", ""):
        return unit
    return "" if "%" in names[-1] or records.is_filled_in(names[-1]) else names[-1]


# --------------------------------------------------------------------------- HAProxy

def _haproxy_sections(text: str) -> list[tuple[str, str, int, list[tuple[list[str], int]]]]:
    """(kind, name, line, statements as words with their line)."""
    sections: list = []
    for number, raw in enumerate(text.replace("\r\n", "\n").split("\n"), start=1):
        words = raw.split("#", 1)[0].split() if "\\#" not in raw else raw.split()
        if not words:
            continue
        if raw[:1] not in " \t" and _HAPROXY_SECTION.fullmatch(words[0]):
            sections.append((words[0], words[1] if len(words) > 1 else "", number, []))
        elif sections:
            sections[-1][3].append((words, number))
    return sections


_BACKEND_AFFIXES = ("be", "bk", "backend", "backends", "back", "srv", "server", "servers", "pool", "cluster",
                    "upstream", "http", "https", "blue", "green", "canary")


def _server_hosts(statements: list) -> tuple[set[str], set[str], int]:
    """(host names, ports, line of the first server). An absent or unclear port is ''."""
    hosts, ports, line = set(), set(), 0
    for words, number in statements:
        if words[0] != "server" or len(words) < 3:
            continue
        line = line or number
        host, colon, port = words[2].rpartition(":")
        if not colon:
            host, port = words[2], ""
        ports.add(port if re.fullmatch(r"\d{2,5}", port) else "")
        hosts.add(host)
    return hosts, ports, line


def _backend_name(name: str, statements: list) -> str:
    """The service of a backend: its own name, or the one host name of all its servers."""
    hosts, _, line = _server_hosts(statements)
    if not line:
        return ""
    found = _clean(name, _BACKEND_AFFIXES)
    if found:
        return found
    if sysmap.canonical(name) in _NOT_A_SERVICE:
        return ""
    plain = set()
    for host in hosts:
        label, _, domain = host.partition(".")
        plain.add(_clean(label) if not domain or sysmap.is_private_domain("." + domain) else "")
    return plain.pop() if len(plain) == 1 else ""


def _condition(words: list[str], named: dict[str, str]) -> list[list[tuple[str, bool]]]:
    """The branches of ``if a { x } or !b``: each a list of (expression, negated)."""
    branches: list[list[tuple[str, bool]]] = [[]]
    negated = False
    inside: list[str] | None = None
    for word in words:
        if inside is not None:
            if word == "}":
                branches[-1].append((" ".join(inside), negated))
                inside, negated = None, False
            else:
                inside.append(word)
        elif word in ("or", "||"):
            branches.append([])
        elif word == "{":
            inside = []
        elif word == "!{":
            inside, negated = [], True
        elif word == "!":
            negated = True
        else:
            bare = word.lstrip("!")
            branches[-1].append((named.get(bare, "?" + bare), negated or bare != word))
            negated = False
    return branches


_RATE_TEST = re.compile(
    r"(?:sc\d?|src)_http_req_rate(?:\(([^()\s]*)\))?\s+(?:-m\s+int\s+)?gt\s+(\d{1,9})")
_BODY_TEST = re.compile(
    r"(?:req\.body_size|(?:req\.)?hdr_val\(content-length\))\s+(?:-m\s+int\s+)?gt\s+(\d{1,12})", re.IGNORECASE)


def _haproxy_limits(statements: list, tables: dict[str, Fraction], own: str):
    """(kind, amount text, norm, key, line, doubt) of the rules that refuse requests."""
    acls: dict[str, list[str]] = defaultdict(list)
    tracked: dict[str, str] = {}
    for words, _ in statements:
        if words[0] == "acl" and len(words) > 2:
            acls[words[1]].append(" ".join(words[2:]))
        for at, word in enumerate(words[:-1]):
            if re.fullmatch(r"track-sc\d", word):
                rest = words[at + 2:at + 4]
                tracked[word[-1]] = rest[1] if len(rest) == 2 and rest[0] == "table" else own
    named = {name: found[0] for name, found in acls.items() if len(found) == 1}
    for words, line in statements:
        if words[0] != "http-request" or "if" not in words:
            continue
        action, at = words[1], words.index("if")
        refuses = action in ("deny", "tarpit") or action == "return" and any(
            a == "status" and b in ("413", "429") for a, b in zip(words[2:at], words[3:at]))
        if not refuses:
            continue
        for branch in _condition(words[at + 1:], named):
            for expression, negated in branch:
                if negated:
                    continue
                doubt = "the rule applies only under a further condition" if len(branch) > 1 else ""
                if match := _BODY_TEST.fullmatch(expression):
                    size = match[1]
                    yield "max_body", size, int(size), "content-length", line, doubt
                elif match := _RATE_TEST.fullmatch(expression):
                    arguments = [part for part in (match[1] or "").split(",") if part]
                    named_tables = [part for part in arguments if not part.isdigit()]
                    counter = re.match(r"sc(\d)?", expression)
                    if named_tables:
                        table = named_tables[0]
                    elif counter:
                        number = counter[1] or (arguments[0] if arguments else "")
                        table = tracked.get(number, own)
                    else:
                        table = own
                    period = tables.get(table)
                    rate = generic._rate(match[2], "", period) if period else None
                    if rate:
                        yield rate[1], rate[0], int(rate[0]), "http_req_rate", line, doubt


def _haproxy_tables(sections: list) -> dict[str, Fraction]:
    """Stick table (named after its section) -> the seconds over which requests are counted."""
    tables: dict[str, Fraction] = {}
    for _, name, _, statements in sections:
        for words, _ in statements:
            if words[0] == "stick-table":
                match = re.search(r"http_req_rate\((\d+(?:ms|s|m|h|d)?)\)", " ".join(words))
                length = generic._milliseconds(match[1], "ms") if match else None
                if length:
                    tables[name] = length / 1000
    return tables


# --------------------------------------------------------------------------- CloudFormation

_REF = re.compile(r"!Ref[ \t]+([A-Za-z0-9:]+)")
_ECS_AFFIXES = ("service", "svc", "task", "taskdef", "taskdefinition", "td")


def _resources(file) -> list[tuple[str, str, Node]]:
    """(logical id, type, properties) of a template."""
    text = file.text.replace("\r\n", "\n")
    low = file.name.lower()
    try:
        if low.endswith(".json") or text.lstrip().startswith("{"):
            documents = [yamlite.load_json(text)]
        else:
            documents = records.read("template.yaml", _REF.sub(r"{Ref: \1}", text))
    except (ValueError, RecursionError):
        return []
    found = []
    for document in documents:
        resources = document.get("Resources") if document.kind == "map" else None
        for key, body in resources.entries if resources is not None else ():
            if body.kind == "map" and body.get("Properties") is not None:
                found.append((key.text, _text(body, "Type"), body.get("Properties")))
    return found


def _ecs_tasks(resources: list) -> list[tuple[Node, list[Node], list[tuple[str, Node]]]]:
    """(task definition, its containers, ECS services that run it with their logical ids)."""
    tasks = [(name, body) for name, kind, body in resources if kind == "AWS::ECS::TaskDefinition"]
    services = [(name, body) for name, kind, body in resources if kind == "AWS::ECS::Service"]
    found = []
    for name, body in tasks:
        runs = []
        for service in services:
            link = service[1].get("TaskDefinition")
            ref = link.scalar("Ref") if link is not None and link.kind == "map" else None
            if ref is not None and ref.text == name or len(tasks) == 1 and len(services) == 1:
                runs.append(service)
        found.append((body, _items(body.get("ContainerDefinitions")), runs))
    return found


def _ecs_names(body: Node, containers: list[Node], runs: list) -> list[str]:
    names = [_text(service, "ServiceName") for _, service in runs] + [_text(body, "Family")]
    if len(containers) == 1:
        names.append(_text(containers[0], "Name"))
    return [name for name in names if name]


# --------------------------------------------------------------------------- services by their names

def service_names(files: list, known: set[str]) -> set[str]:
    """Services that only infrastructure files or the layout name, as written."""
    names = generic.Names(known)
    found: set[str] = set()

    def add(name: str) -> None:
        if name and not names.resolve(name):
            found.add(name)

    commands: dict[tuple[int, str], set[str]] = defaultdict(set)
    for file in files:
        if generic._is_tooling(file.path):
            continue
        low = file.name.lower()
        if file.name.endswith(".container"):
            unit = _quadlet_unit(file.path)
            if unit:
                add(_clean(_container_name(_unit_lines(file.text), unit)))
        elif low == "dockerfile":
            add(_dockerfile_name(file))
        elif low.endswith(".go"):
            match = re.search(r"(?:^|/)cmd/([^/]+)/[^/]+$", file.path)
            if match and not low.endswith("_test.go") and re.search(r"^package main\b", file.text, re.MULTILINE) \
                    and re.search(r"^func main\(", file.text, re.MULTILINE):
                name = _clean(match[1])
                if name and not sysmap.canonical(name).endswith(("ctl", "-cli", "-tool", "-gen", "-migrate")):
                    commands[file.root_id, file.path[:match.start(1)]].add(name)
        elif _is_haproxy(file):
            for kind, name, _, statements in _haproxy_sections(file.text):
                if kind in ("backend", "listen"):
                    add(_backend_name(name, statements))
        elif _is_cloudformation(file):
            for body, containers, runs in _ecs_tasks(_resources(file)):
                given = _ecs_names(body, containers, runs)
                if given and not any(names.resolve(name) for name in given):
                    add(_clean(given[0], _ECS_AFFIXES))
    for programs in commands.values():
        if len(programs) > 1:
            for name in programs:
                add(name)
    return found


def _dockerfile_name(file) -> str:
    """The service of ``<folder>/Dockerfile`` that starts a program, or ''."""
    folders = file.path.split("/")[:-1]
    if not folders or any(part.lower() in _NOT_A_SERVICE for part in folders):
        return ""
    if not re.search(r"^[ \t]*(?:ENTRYPOINT|CMD)[ \t]", file.text, re.MULTILINE | re.IGNORECASE):
        return ""
    title = re.search(r"org\.opencontainers\.image\.title=[\"']?([A-Za-z][\w.-]*)", file.text)
    return _clean(title[1] if title else folders[-1])


# --------------------------------------------------------------------------- recording

class _Reader:
    def __init__(self, files: list, facts) -> None:
        self.files = files
        self.facts = facts
        self.names = generic.Names(key[1] for key in facts.names if key[0] == "service")

    def resolve(self, file, *texts: str) -> str:
        """The one known service that the names mean; '' for none and for several."""
        found = set()
        for text in texts:
            if not text:
                continue
            alias = self.facts.aliases.get((file.root_id, sysmap.canonical(text)))
            name = alias[1] if alias else self.names.resolve(text)
            if name:
                found.add(name)
        return found.pop() if len(found) == 1 else ""

    def first(self, file, texts: list[str], affixes: tuple[str, ...] = ()) -> str:
        for text in texts:
            found = self.resolve(file, text) or self.resolve(file, _clean(text, affixes))
            if found:
                return found
        return ""

    def plain(self, service: str, name: str, text: str, norm: int, line: int, file, doubt: str = "",
              key: str = "") -> None:
        """A quantity of one of ``sysmap.SETTINGS``."""
        if not service or ("service", service) not in self.facts.names:
            return
        if not doubt:
            self.facts.setting(("service", service), name, records.scalar(text, line), norm, file)
            return
        shown = str(norm) if name == "max_body" else text
        self.facts.infra_found.append(generic.Fact(
            ("service", service), name, f"{norm} bytes" if name == "max_body" else text, shown, file.root_id,
            file.path, line, key or name, sysmap.path_environments(file.path), doubt))

    def port(self, service: str, value: str, line: int, file, relation: str = "listens_on") -> None:
        if service and re.fullmatch(r"\d{2,5}", value) and int(value) < 65536:
            self.facts.edge(("service", service), relation, self.facts.node("port", value), file, line, DETECTOR)

    def variable(self, service: str, name: str, value: str, line: int, file) -> None:
        if service and name and value and redact.MARKER not in value and not records.is_filled_in(value):
            self.facts.config(("service", service), name, value, file, line, DETECTOR)

    def image(self, service: str, name: str, image: str, line: int, file) -> None:
        if not service or records.is_filled_in(image):
            return
        node = records.scalar(image, line)
        if sysmap._is_own_image(("service", service), name, node):
            self.facts.version(("service", service), sysmap._image_version(node), line, file)

    # ---- Quadlet

    def quadlet(self, file) -> None:
        unit = _quadlet_unit(file.path)
        lines = _unit_lines(file.text)
        name = _container_name(lines, unit)
        if not file.name.endswith(".container"):
            bases = [other for other in self.files
                     if other.root_id == file.root_id and other.name == f"{unit}.container"]
            beside = [other for other in bases if file.folder == f"{other.path}.d"]
            bases = beside or bases
            given = {_container_name(_unit_lines(other.text), unit) for other in bases}
            if not any(key == "ContainerName" for _, key, _, _ in lines):
                name = given.pop() if len(given) == 1 else "" if given else unit
        service = self.first(file, [name])
        if not service:
            return
        for section, key, value, line in lines:
            if not value or "%" in value and key != "Environment":
                continue
            if section == "Container" and key == "PublishPort" and "$" not in value:
                parts = value.split("/")[0].rsplit(":", 2)
                self.port(service, parts[-1], line, file)
                if len(parts) > 1:
                    self.port(service, parts[-2], line, file, "publishes_port")
            elif section == "Container" and key == "Environment":
                for variable, given in records.assignments(value):
                    self.variable(service, variable, given, line, file)
            elif section == "Container" and key == "Image":
                self.image(service, unit, value, line, file)
            elif (section, key) in (("Container", "Memory"), ("Service", "MemoryMax")):
                match = re.fullmatch(r"(\d{1,15})([bkmgt]?)" if key == "Memory" else r"(\d{1,15})([KMGT]?)",
                                     value, re.IGNORECASE if key == "Memory" else 0)
                if match:
                    size = int(match[1]) * 1024 ** " kmgt".index(match[2].lower().replace("b", "") or " ")
                    self.plain(service, "memory_limit", value, size, line, file)

    # ---- HAProxy

    def haproxy(self, file) -> None:
        sections = _haproxy_sections(file.text)
        tables = _haproxy_tables(sections)
        backends: dict[str, str] = {}
        for kind, name, _, statements in sections:
            if kind not in ("backend", "listen"):
                continue
            own = _backend_name(name, statements)
            service = self.first(file, [name, own]) if own else ""
            if not service:
                continue
            backends[name] = service
            _, ports, line = _server_hosts(statements)
            if len(ports) == 1:
                self.port(service, next(iter(ports)), line, file)
        for kind, name, _, statements in sections:
            service = backends.get(name, "") if kind in ("backend", "listen") else ""
            if kind == "frontend":
                targets = {words[1] for words, _ in statements
                           if words[0] in ("default_backend", "use_backend") and len(words) > 1}
                only_default = len(targets) == 1 and not any(w[0] == "use_backend" for w, _ in statements)
                service = backends.get(next(iter(targets)), "") if only_default else ""
            if not service:
                continue
            for setting, text, norm, key, line, doubt in _haproxy_limits(statements, tables, name):
                self.plain(service, setting, text, norm, line, file, doubt, key)

    # ---- Kong

    def kong(self, file, document: Node) -> None:
        entries: dict[str, str] = {}
        plugins = []
        for entry in _items(document.get("services")):
            url = re.fullmatch(r"(?:https?|grpcs?)://([A-Za-z0-9_.-]+)(?::(\d{2,5}))?(?:/\S*)?", _text(entry, "url"))
            host = url[1] if url else _text(entry, "host")
            label, _, domain = host.partition(".")
            if domain and not sysmap.is_private_domain("." + domain):
                label = ""
            by_name = self.first(file, [_text(entry, "name")])
            by_host = self.first(file, [label])
            if by_name and by_host and by_name != by_host:
                continue
            service = by_host or by_name
            if not service:
                continue
            entries[_text(entry, "name")] = service
            if url and url[2]:
                self.port(service, url[2], entry.get("url").line, file)
            elif not url and _text(entry, "port"):
                self.port(service, _text(entry, "port"), entry.get("port").line, file)
            plugins += [(service, plugin, "") for plugin in _items(entry.get("plugins"))]
            for route in _items(entry.get("routes")):
                plugins += [(service, plugin, "the limit is for one route")
                            for plugin in _items(route.get("plugins"))]
        for plugin in _items(document.get("plugins")):
            service = entries.get(_text(plugin, "service"), "")
            if service and plugin.get("route") is None:
                plugins.append((service, plugin, ""))
        for service, plugin, doubt in plugins:
            config = plugin.get("config")
            if _text(plugin, "enabled").lower() == "false" or config is None or config.kind != "map":
                continue
            if plugin.get("consumer") is not None:
                doubt = "the limit is for one consumer"
            name = _text(plugin, "name")
            if name == "rate-limiting":
                for unit in ("second", "minute", "hour"):
                    amount = _text(config, unit)
                    if re.fullmatch(r"[1-9]\d{0,11}", amount):
                        self.plain(service, f"requests_per_{unit}", amount, int(amount), config.get(unit).line,
                                   file, doubt, unit)
            elif name == "request-size-limiting":
                amount = _text(config, "allowed_payload_size")
                unit = _text(config, "size_unit") or "megabytes"
                factor = {"megabytes": 1024**2, "kilobytes": 1024, "bytes": 1}.get(unit)
                if factor and re.fullmatch(r"[1-9]\d{0,11}", amount):
                    shown = f"{amount} {({'megabytes': 'MB', 'kilobytes': 'KB'}.get(unit, 'bytes'))}"
                    self.plain(service, "max_body", shown, int(amount) * factor,
                               config.get("allowed_payload_size").line, file, doubt, "allowed_payload_size")

    # ---- KrakenD

    def krakend(self, file, document: Node) -> None:
        endpoints: dict[str, list[tuple[str, Node | None]]] = defaultdict(list)
        for endpoint in _items(document.get("endpoints")):
            targets = set()
            for backend in _items(endpoint.get("backend")):
                hosts = backend.get("host") or document.get("host")
                for host in hosts.items if hosts is not None and hosts.kind == "seq" else ():
                    match = re.fullmatch(r"(?:https?://)?([A-Za-z][A-Za-z0-9_-]*)((?:\.[A-Za-z0-9_-]+)*)(?::\d+)?/?",
                                         host.text)
                    known = match and (not match[2] or sysmap.is_private_domain(match[2]))
                    targets.add(self.first(file, [match[1]]) if known else "")
                if hosts is None:
                    targets.add("")
            if len(targets) != 1 or "" in targets:
                continue
            extra = endpoint.get("extra_config")
            limit = extra.get("qos/ratelimit/router") if extra is not None and extra.kind == "map" else None
            endpoints[targets.pop()].append((_text(endpoint, "endpoint"), limit))
        for service, found in endpoints.items():
            limits = [(path, limit) for path, limit in found if limit is not None and limit.kind == "map"]
            values = {(_text(limit, "max_rate"), _text(limit, "client_max_rate"), _text(limit, "every"))
                      for _, limit in limits}
            whole = len(limits) == len(found) and len(values) == 1
            for path, limit in limits:
                length = generic._milliseconds(_text(limit, "every") or "1s")
                for key in ("max_rate", "client_max_rate"):
                    amount = _text(limit, key)
                    rate = generic._rate(amount, "", length / 1000) if length and amount.isdigit() \
                        and int(amount) else None
                    if not rate:
                        continue
                    doubt = "" if whole else f'the limit is for the endpoint "{path}"'
                    if key == "client_max_rate" and _text(limit, "max_rate"):
                        doubt = "it is the limit for each client, not for the service"
                    self.plain(service, rate[1], rate[0], int(rate[0]), limit.get(key).line, file, doubt, key)

    # ---- Azure API Management

    def apim(self, file) -> None:
        elements: list[tuple[str, dict[str, str], tuple[str, ...], int]] = []
        stack: list[str] = []
        parser = expat.ParserCreate()

        def refuse(*_args) -> None:
            raise ValueError("a document type or entity is not read")

        def start(name: str, attributes: dict) -> None:
            elements.append((name, attributes, tuple(stack), parser.CurrentLineNumber))
            stack.append(name)

        parser.StartDoctypeDeclHandler = refuse
        parser.EntityDeclHandler = refuse
        parser.StartElementHandler = start
        parser.EndElementHandler = lambda _name: stack.pop()
        try:
            parser.Parse(file.text.removeprefix("\ufeff"), True)
        except (ValueError, expat.ExpatError) as error:
            self.facts.refuse(file, str(error))
            return

        def literal(value: str) -> str:
            return "" if value.startswith("@") or records.is_filled_in(value) else value.strip()

        inbound = [e for e in elements if e[2][:2] == ("policies", "inbound")]
        targets, ports = set(), []
        for name, attributes, _, line in inbound:
            if name != "set-backend-service":
                continue
            match = re.fullmatch(r"https?://([A-Za-z][A-Za-z0-9_-]*)((?:\.[A-Za-z0-9_-]+)*)(?::(\d{2,5}))?(?:/\S*)?",
                                 literal(attributes.get("base-url", "")))
            targets.add(self.first(file, [match[1]]) if match else "")
            if match and match[3] and match[3] not in ("80", "443"):
                ports.append((match[3], line))
        stem = file.name[:-4]
        by_file = self.first(file, [stem, *reversed(file.folder.split("/"))])
        if targets:
            service = targets.pop() if len(targets) == 1 else ""
        else:
            service = by_file
        if not service:
            return
        for port, line in ports:
            self.port(service, port, line, file)
        for name, attributes, above, line in inbound:
            if name not in ("rate-limit", "rate-limit-by-key"):
                continue
            calls = literal(attributes.get("calls", ""))
            seconds = literal(attributes.get("renewal-period", ""))
            if not calls.isdigit() or not seconds.isdigit() or not int(calls) or not int(seconds):
                continue
            rate = generic._rate(calls, "", Fraction(int(seconds)))
            if not rate:
                continue
            doubt = ""
            if "choose" in above:
                doubt = "the rule applies only under a condition"
            elif "increment-condition" in attributes or "increment-count" in attributes:
                doubt = "not every request is counted"
            self.plain(service, rate[1], rate[0], int(rate[0]), line, file, doubt, "calls")

    # ---- CloudFormation

    def cloudformation(self, file) -> None:
        resources = _resources(file)
        scaled = any(kind == "AWS::ApplicationAutoScaling::ScalableTarget" for _, kind, _ in resources)
        for body, containers, runs in _ecs_tasks(resources):
            family = self.first(file, _ecs_names(body, containers, runs), _ECS_AFFIXES)
            own = [c for c in containers if self.first(file, [_text(c, "Name")], _ECS_AFFIXES) == family]
            container = own[0] if family and len(own) == 1 else containers[0] if len(containers) == 1 else None
            if not family:
                continue
            for resource in (body, *(service for _, service in runs)):
                self.tags(family, resource, file)
            for _, service in runs:
                count = _text(service, "DesiredCount")
                if not scaled and re.fullmatch(r"[1-9]\d{0,3}", count):
                    self.plain(family, "replicas", count, int(count), service.get("DesiredCount").line, file)
            if container is None:
                continue
            holder = container if container.get("Memory") is not None else body
            memory = _text(holder, "Memory")
            match = re.fullmatch(r"(\d{1,7})(\s?GB)?", memory, re.IGNORECASE)
            if match:
                size = int(match[1]) * (1024**3 if match[2] else 1024**2)
                doubt = "the limit is for the whole task, which runs several containers" \
                    if holder is body and len(containers) > 1 else ""
                self.plain(family, "memory_limit", memory, size, holder.get("Memory").line, file, doubt, "Memory")
            mappings = _items(container.get("PortMappings"))
            if len(mappings) == 1 and _text(mappings[0], "ContainerPort"):
                self.port(family, _text(mappings[0], "ContainerPort"), mappings[0].get("ContainerPort").line, file)
            for pair in _items(container.get("Environment")):
                if _text(pair, "Name") and _text(pair, "Value"):
                    self.variable(family, _text(pair, "Name"), _text(pair, "Value"), pair.get("Value").line, file)
            if container.get("Image") is not None:
                self.image(family, _text(container, "Name"), _text(container, "Image"),
                           container.get("Image").line, file)

    def tags(self, service: str, resource: Node, file) -> None:
        for tag in _items(resource.get("Tags")):
            key = generic.words_of(_text(tag, "Key").replace(":", "_"))
            if generic._OWNER_KEY.fullmatch(key):
                self.owner(service, _text(tag, "Value"), tag.get("Value") and tag.get("Value").line, file)

    def owner(self, service: str, name: str, line: int, file) -> None:
        if not name or not generic._OWNER_NAME.fullmatch(name) or name.lower() in generic._NO_OWNER \
                or self.names.exact(name) or len(name.split()) > 4 or re.search(r"\.\w+$", name):
            return
        self.facts.stated_owners.append((("service", service), name, file, line))

    # ---- Terraform maps

    _OWNER_MAP = re.compile(
        r"(?:(?:SERVICE|APP|APPLICATION|COMPONENT)S?_)?(?:OWNERS?|OWNERSHIP|OWNED_BY|TEAMS?|SQUADS?|CREWS?|ON_?CALL"
        r"|RUN_BY|OPERATED_BY|OPERATORS?|RESPONSIBLE)(?:_(?:BY|TEAMS?|MAP|BY_SERVICE|SERVICE))?")

    def terraform(self, file) -> None:
        if not re.search(r"(?i)own|team|squad|crew|on_?call|run_by|operat|responsible", file.text):
            return
        try:
            documents = records.read(file.path, file.text)
        except (ValueError, RecursionError):
            return

        def visit(node: Node, above: str) -> None:
            for key, value in node.entries:
                word = generic.words_of(key.text)
                if value.kind == "map":
                    heading = above if word == "DEFAULT" else word
                    if self._OWNER_MAP.fullmatch(heading):
                        self.owner_map(value, file)
                    visit(value, heading)
                elif value.kind == "seq":
                    for item in value.items:
                        visit(item, word)

        for document in documents:
            visit(document, "")

    def owner_map(self, node: Node, file) -> None:
        """``quillfin = "ash"``: most keys must be services, and no value one."""
        found = []
        for key, value in node.entries:
            if value.kind != "scalar" or value.style != "double" or records.is_filled_in(value.text):
                return
            found.append((self.names.exact(key.text), value.text, value.line))
        if sum(bool(service) for service, _, _ in found) * 2 <= len(found):
            return
        for service, name, line in found:
            if service:
                self.owner(service, name, line, file)


def read(files: list, facts) -> None:
    """Record what infrastructure files say."""
    reader = _Reader(files, facts)
    for file in files:
        if generic._is_tooling(file.path):
            continue
        place = file.root_id, file.path
        if _quadlet_unit(file.path):
            facts.claimed.add(place)
            reader.quadlet(file)
        elif _is_apim(file):
            facts.claimed.add(place)
            reader.apim(file)
        elif _is_haproxy(file):
            facts.seen.add(place)           # the generic reader reads its time limits too
            reader.haproxy(file)
        elif _is_cloudformation(file) and any(k.startswith("AWS::ECS::") for _, k, _ in _resources(file)):
            facts.claimed.add(place)
            reader.cloudformation(file)
        elif file.name.lower().endswith((".tf", ".tfvars")):
            reader.terraform(file)
        else:
            for kind, document in _gateway_documents(file):
                facts.seen.add(place)
                (reader.kong if kind == "kong" else reader.krakend)(file, document)
