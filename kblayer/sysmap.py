"""The system map: typed nodes and edges read by rules from machine-readable files.

No model and no guessing. Every edge cites the root, path and line that created
it; line 0 means that the fact comes from the path itself (a folder name).

Node types
    repository, service, endpoint, config_key, port, owner, path (a CODEOWNERS
    pattern) and error_string.

Edge relations
    lives_in        service -> repository
    packaged_as     service folder -> name declared by a manifest directly in that folder
    holds_spec_of   service folder -> service named by an OpenAPI title inside that folder
    exposes         service -> endpoint
    configured_by   service (or repository) -> config_key
    listens_on      service -> port inside the container
    publishes_port  service -> port on the host
    depends_on      service -> service
    owned_by        service or path -> owner
    emits           service (or repository) -> error_string

Which service a file belongs to
    A folder below ``services/`` or ``apps/``; any other folder that carries the name of a
    workload or of the package declared in it; a file name that is a service name
    ("specs/payroll.yaml"); the nearest folder with a package manifest; a repository that is
    one service as a whole. The manifest at the top of a repository that holds several
    workloads names the repository, not one more service.
    A Compose or Kubernetes entry with a name of its own ("web") is counted for the service
    its image, its labels or its build folder name, when only one entry of the file does so.

Canonical service names
    Lower case, with ``-``, ``_`` and a space treated alike. Nothing looser: two
    names that differ in any other way stay two nodes. ``packaged_as`` and
    ``holds_spec_of`` connect a folder to a differently spelled declared name.
    A package name loses its scope or module path first (``@acme/payments`` and
    ``github.com/acme/payments/v2`` both declare ``payments``).

Files that no reader here knows
    ``generic.py`` reads every structured file by structure and vocabulary, after the readers of
    this module. Its facts are kept in ``sysmap_fact`` with their doubts; those without a doubt
    and without a rival also become edges, with the detector ``generic``.
    What an assisted reader proposed and ``readings.py`` found in the text stands beside them, with
    the origin and detector ``proposed``. A name of a service counts once a reading anchors it.

When a document mentions a node: see ``is_distinctive``.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import tomllib
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Callable, Iterable, Iterator
from xml.parsers import expat

from kblayer import redact, store, yamlite

NodeKey = tuple[str, str]       # (type, norm)

SERVICE_FOLDERS = ("services", "apps")
#: A root holding one of these at its top, and no service folders, is itself a service.
SERVICE_MARKERS = ("package.json", "pyproject.toml", "go.mod", "pom.xml", "Dockerfile")
#: Manifests that declare a package or a chart in the folder that holds them.
PACKAGE_FILES = ("package.json", "pyproject.toml", "go.mod", "pom.xml", "Chart.yaml", "Chart.yml")
HTTP_METHODS = ("get", "put", "post", "delete", "options", "head", "patch", "trace")
KUBERNETES_WORKLOADS = ("Deployment", "StatefulSet", "DaemonSet", "Rollout")
KUBERNETES_SERVICE_KINDS = KUBERNETES_WORKLOADS + ("Service",)
#: Labels that name the application an object belongs to, best first.
_APP_LABELS = ("app.kubernetes.io/name", "app", "k8s-app", "app.kubernetes.io/instance")
#: Names that say what part something is, not which service. Never read as a service name
#: from an image, a label or a file name.
GENERIC_NAMES = frozenset(
    "api app application backend base chart charts common config configuration container "
    "deploy deployment doc docs env frontend helm image images k8s kubernetes main "
    "manifest manifests openapi overlay overlays proxy server service services settings sidecar "
    "spec specs src swagger test tests ui values web worker workload".split())

_COMPOSE_FILE = re.compile(r"(docker-)?compose([.-].+)?\.ya?ml", re.IGNORECASE)
_DOCKERFILE = re.compile(r"dockerfile(\..+)?|.+\.dockerfile", re.IGNORECASE)
_REQUIREMENTS = re.compile(r"requirements([-_.].+)?\.txt", re.IGNORECASE)
_ENV_LINE = re.compile(r"\s*(?:export\s+)?([A-Z][A-Z0-9_]*)=(.*)")
_ENV_FILE = re.compile(r".+\.env", re.IGNORECASE)
_PROPERTIES_LINE = re.compile(r"\s*([A-Za-z][\w.\-\[\]]*)\s*[=:]\s*(.*?)\s*")
_VALUES_FILE = re.compile(r"(?:values([._-].+)?|.+[._-]values)\.ya?ml", re.IGNORECASE)
#: Settings files of an application: nested keys that hold plain values.
SETTINGS_FILE = re.compile(
    r"(?:application|appsettings|settings|config|defaults?)([._-].+)?\.(?:ya?ml|json|toml)", re.IGNORECASE)
#: Name endings of private networks. A public name is no evidence of a service of the estate.
_PRIVATE_DOMAIN = re.compile(
    r"\.[^.]+\.svc(\.|$)|\.(?:internal|local|localdomain|lan|intra|private|corp|consul)$")
_PORT_KEY = re.compile(r"(?:(?:SERVER|HTTP|APP|LISTEN|SERVICE|CONTAINER)_)?PORT")
_VERSION_TEXT = re.compile(r"v?(\d+(?:\.\d+)+(?:[-+][0-9A-Za-z.+-]+)?)")
_ADDRESS_KEY = re.compile(r"(^|_)(HOST|HOSTNAME|URL|URI|ADDR|ADDRESS|SERVICE|ENDPOINT)$")

SCHEMA = """
-- Literal values of configuration keys as written in manifests. Values that look like
-- secrets (see redact.py) are not copied here: value is '' and redacted is 1.
CREATE TABLE IF NOT EXISTS sysmap_value (
    node_id   INTEGER NOT NULL,     -- the config_key node
    holder_id INTEGER NOT NULL,     -- the service or repository it configures
    root_id   INTEGER NOT NULL,
    path      TEXT NOT NULL,
    line      INTEGER NOT NULL,
    value     TEXT NOT NULL,
    redacted  INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (node_id, holder_id, root_id, path, line)
);
-- Operating settings that are not environment variables. ``norm`` is a plain integer (a
-- count, or bytes), or a version without a leading "v".
CREATE TABLE IF NOT EXISTS sysmap_setting (
    service_id INTEGER NOT NULL,
    setting    TEXT NOT NULL,       -- one of SETTINGS
    value      TEXT NOT NULL,       -- as written
    norm       TEXT NOT NULL,
    root_id    INTEGER NOT NULL,
    path       TEXT NOT NULL,
    line       INTEGER NOT NULL,
    PRIMARY KEY (service_id, setting, root_id, path, line)
);
-- What the generic reader found (generic.Fact). ``doubt`` says why a fact is no ground for a
-- finding; ``origin`` is 'generic', or 'declared' when a declaration file names the place, or
-- 'proposed' for a reading of an assisted reader, which ``reading`` names.
CREATE TABLE IF NOT EXISTS sysmap_fact (
    service_id  INTEGER NOT NULL,
    kind        TEXT NOT NULL,      -- one of SETTINGS, timeout, retries, port, owner, dependency, forbidden
    value       TEXT NOT NULL,
    norm        TEXT NOT NULL,
    target_id   INTEGER NOT NULL,   -- dependency, forbidden: the other service (0: calls none); owner: its node
    root_id     INTEGER NOT NULL,
    path        TEXT NOT NULL,
    line        INTEGER NOT NULL,
    key         TEXT NOT NULL,      -- as written in the file
    environment TEXT NOT NULL,      -- names separated by a comma
    doubt       TEXT NOT NULL,
    witness     TEXT NOT NULL,      -- dependency: 'list' or 'address'
    origin      TEXT NOT NULL,
    reading     TEXT NOT NULL DEFAULT ''
);
-- Environments that the structure around a configuration key states, when its path does not.
CREATE TABLE IF NOT EXISTS sysmap_scope (
    root_id INTEGER NOT NULL, path TEXT NOT NULL, line INTEGER NOT NULL, environment TEXT NOT NULL,
    PRIMARY KEY (root_id, path, line)
);
"""

#: Detector of what a ConfigMap says that several services load.
SHARED_MAP = "k8s_shared_configmap"
SETTINGS = ("replicas", "memory_limit", "requests_per_second", "requests_per_minute",
            "requests_per_hour", "max_body",
            "version",          # of the package, chart or image
            "api_version")      # of an API description; often counted on its own
_BINARY = {"": 1, "k": 1024, "m": 1024**2, "g": 1024**3, "t": 1024**4}
_DECIMAL = {"": 1, "k": 1000, "M": 1000**2, "G": 1000**3, "T": 1000**4}


def ensure_schema(conn: sqlite3.Connection) -> None:
    """Create this module's own tables (one statement at a time, so nothing is committed)."""
    for statement in SCHEMA.split(";\n"):
        if statement.strip():
            conn.execute(statement)
    columns = {row[1] for row in conn.execute("PRAGMA table_info(sysmap_fact)")}
    if "reading" not in columns:        # a state from before assisted readings
        conn.execute("ALTER TABLE sysmap_fact ADD COLUMN reading TEXT NOT NULL DEFAULT ''")


# --------------------------------------------------------------------------- names

def canonical(name: str) -> str:
    """Canonical form of a service name (see the module text)."""
    return re.sub(r"[-_ ]", "-", name.strip().lower())


def _package_short_name(name: str) -> str:
    """Drop an npm scope or a Go module path, and a trailing Go major version."""
    parts = [part for part in name.split("/") if part]
    if len(parts) > 1 and re.fullmatch(r"v\d+", parts[-1]):
        parts.pop()
    return parts[-1] if parts else name


def key_words(key: str) -> str:
    """A configuration key in one form: ``rateLimit.per-minute`` is ``RATE_LIMIT_PER_MINUTE``."""
    return re.sub(r"[^A-Za-z0-9]+", "_", re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", key)).upper().strip("_")


def _is_part_of(name: str, longer: str) -> bool:
    """Whether the hyphenated words of one canonical name occur in another in a row."""
    return bool(name) and f"-{name}-" in f"-{longer}-"


def _segments(path: str) -> list[str]:
    return [part for part in path.split("/") if part]


def endpoint_norm(method: str, path: str) -> str:
    """Method and path with parameter names removed: ``GET /v1/payments/{}``."""
    return f"{method.upper()} {re.sub(r'{[^{}/]*}', '{}', path)}"


_ENVIRONMENTS = {
    "production": "prod", "prod": "prod", "prd": "prod", "live": "prod", "staging": "staging",
    "stage": "staging", "stg": "staging", "development": "dev", "develop": "dev", "dev": "dev", "test": "test",
    "testing": "test", "qa": "qa", "uat": "uat", "sandbox": "sandbox", "preprod": "preprod",
    "pre-prod": "preprod", "preproduction": "preprod", "acceptance": "acceptance", "acc": "acceptance",
}
#: Folders whose subfolders are one environment each, whatever they are called.
_ENVIRONMENT_FOLDERS = ("overlays", "environments", "envs", "stages")
_EVERYWHERE = ("base", "common", "default", "defaults", "all", "shared", "global")


def environment_word(text: str) -> str:
    """The environment that a word names, in the spelling of ``compare.environments``, or ''."""
    return _ENVIRONMENTS.get(text.strip().lower().replace("_", "-"), "")


def path_environments(path: str) -> frozenset[str]:
    """The environments that a file path names: "live/limits.yaml", "overlays/east/app.yaml"."""
    from kblayer import compare         # imported late: compare uses modules that use this one

    found = compare.environments(path)
    *folders, name = path.split("/")
    for part in [*folders, *re.split(r"[-_.]", name)]:
        if part.lower() in ("live", "stage", "prd", "acc", "acceptance"):
            found.add(environment_word(part))
    for holder, inner in zip(folders, folders[1:]):
        if holder.lower() in _ENVIRONMENT_FOLDERS and not found and inner.lower() not in _EVERYWHERE:
            found.add(inner.lower())
    return frozenset(found)


def is_private_domain(domain: str) -> bool:
    """Whether a domain such as ``.payments.svc`` or ``.lan`` exists only inside an estate."""
    return _PRIVATE_DOMAIN.search(domain.lower()) is not None


def _node_id(key: NodeKey) -> int:
    """A stable identifier derived from type and canonical name (52 bits)."""
    raw = "\0".join(key).encode("utf-8")
    return int(hashlib.sha256(raw).hexdigest()[:13], 16)


# --------------------------------------------------------------------------- collected facts

@dataclass(frozen=True)
class _File:
    root_id: int
    label: str      # root label
    path: str
    kind: str
    text: str

    @property
    def name(self) -> str:
        return self.path.rsplit("/", 1)[-1]

    @property
    def folder(self) -> str:
        return self.path.rsplit("/", 1)[0] if "/" in self.path else ""


@dataclass(frozen=True)
class _Edge:
    src: NodeKey
    dst: NodeKey
    relation: str
    root_id: int
    path: str
    line: int


@dataclass
class _Facts:
    """Everything the readers find, kept in memory until it is written in one go."""

    names: dict[NodeKey, str] = field(default_factory=dict)            # name at first sight
    spellings: dict[NodeKey, set[str]] = field(default_factory=lambda: defaultdict(set))
    edges: dict[_Edge, str] = field(default_factory=dict)              # edge -> detector
    values: dict[tuple, tuple[str, int]] = field(default_factory=dict)
    settings: dict[tuple, tuple[str, int | str]] = field(default_factory=dict)
    unparsed: list[dict] = field(default_factory=list)
    unrecognised: list[dict] = field(default_factory=list)
    #: (source service, address host or package name, file, line, detector), resolved at the end
    references: list[tuple[NodeKey, str, _File, int, str]] = field(default_factory=list)
    packages: dict[str, NodeKey] = field(default_factory=dict)         # full declared name
    package_folders: dict[tuple[int, str], NodeKey] = field(default_factory=dict)
    root_services: dict[int, NodeKey] = field(default_factory=dict)
    #: Repositories that hold several workloads and are none themselves, with the names of all workloads.
    shared_roots: dict[int, set[str]] = field(default_factory=dict)
    repositories: dict[int, NodeKey] = field(default_factory=dict)
    service_folders: dict[tuple[int, str], NodeKey] = field(default_factory=dict)
    #: Folders of the scan that hold program code or a package manifest.
    code_folders: set[tuple[int, str]] = field(default_factory=set)
    #: Canonical names that folders, repositories and packages give to services.
    known: set[str] = field(default_factory=set)
    #: Names that lists of services in the estate's own files add, as written there.
    listed: set[str] = field(default_factory=set)
    #: Another name an entry has in the manifests of one repository -> its service.
    aliases: dict[tuple[int, str], NodeKey] = field(default_factory=dict)
    #: Owners stated in manifests; used for services that no ownership file covers.
    stated_owners: list[tuple[NodeKey, str, _File, int]] = field(default_factory=list)
    documents: dict[tuple[int, str], list[yamlite.Node]] = field(default_factory=dict)
    #: What the generic reader found (``generic.Fact``), and environments it read around a key.
    found: list = field(default_factory=list)
    scopes: dict[tuple[int, str, int], frozenset[str]] = field(default_factory=dict)
    #: Readings of assisted readers (``readings.Reading``).
    readings: list = field(default_factory=list)
    #: Infrastructure formats (``infra.py``): facts with a doubt, files read whole, and files read in part.
    infra_found: list = field(default_factory=list)
    claimed: set[tuple[int, str]] = field(default_factory=set)
    seen: set[tuple[int, str]] = field(default_factory=set)

    def node(self, node_type: str, name: str, norm: str | None = None) -> NodeKey:
        key = (node_type, name if norm is None else norm)
        self.names.setdefault(key, name)
        self.spellings[key].add(name)
        return key

    def service(self, name: str) -> NodeKey:
        return self.node("service", name.strip(), canonical(name))

    def edge(self, src: NodeKey, relation: str, dst: NodeKey, file: _File, line: int,
             detector: str) -> None:
        if src != dst:
            edge = _Edge(src, dst, relation, file.root_id, file.path, line)
            self.edges.setdefault(edge, detector)

    def refuse(self, file: _File, reason: str) -> None:
        entry = {"root": file.label, "path": file.path, "reason": reason}
        if entry not in self.unparsed:
            self.unparsed.append(entry)

    def folder_service(self, file: _File) -> NodeKey | None:
        """The service of the nearest folder above the file that belongs to one."""
        folder = file.folder
        while folder:
            found = self.service_folders.get((file.root_id, folder))
            if found is not None:
                return found
            folder = folder.rpartition("/")[0]
        return None

    def named_by_file(self, file: _File) -> NodeKey | None:
        """The service that the file name is: ``specs/payroll.yaml``, ``payroll-production.env``."""
        if file.kind != "source" or file.name in PACKAGE_FILES:
            return None
        words = canonical(re.sub(r"\.[a-z]+$", "", file.name.lower()).replace(".", "-")).split("-")
        name = "-".join(word for word in words
                        if word not in GENERIC_NAMES and not _ENVIRONMENT_WORD.fullmatch(word))
        return ("service", name) if name in self.known and ("service", name) in self.names else None

    def owning_service(self, file: _File) -> NodeKey | None:
        """The service a file belongs to: folder, file name, nearest package, then whole root."""
        found = self.folder_service(file) or self.named_by_file(file)
        folder = file.folder
        while found is None and folder:
            found = self.package_folders.get((file.root_id, folder))
            folder = folder.rpartition("/")[0]
        return (found or self.root_services.get(file.root_id)
                or self.package_folders.get((file.root_id, "")))

    def holder(self, file: _File) -> NodeKey:
        """The owning service, or the repository when no service can be named."""
        return self.owning_service(file) or self.repositories[file.root_id]

    def config(self, holder: NodeKey, name: str, value: str | None, file: _File, line: int,
               detector: str) -> None:
        """A configuration key, its literal value, and any service address in the value."""
        key = self.node("config_key", name)
        self.edge(holder, "configured_by", key, file, line, detector)
        if value is None:
            return
        if _PORT_KEY.fullmatch(key_words(name)) and re.fullmatch(r"\d{2,5}", value):
            if holder[0] == "service":
                self.edge(holder, "listens_on", self.node("port", value), file, line, detector)
        redacted = redact.looks_secret(name, value)
        place = (key, holder, file.root_id, file.path, line)
        self.values.setdefault(place, ("", 1) if redacted else (value, 0))
        if holder[0] == "service":
            for host in _address_hosts(name, value):
                self.references.append((holder, host, file, line, detector))


    def setting(self, service: NodeKey, name: str, node: yamlite.Node | None, norm: int | None,
                file: _File) -> None:
        """An operating setting; ignored when the value is no plain quantity."""
        if node is not None and norm is not None and service[0] == "service":
            place = (service, name, file.root_id, file.path, node.line)
            self.settings.setdefault(place, (node.text, norm))

    def version(self, service: NodeKey, text: str, line: int, file: _File,
                setting: str = "version", is_package: bool = False) -> None:
        """A version such as ``2.4.1``. Words ("latest"), commits and variables are none."""
        match = _VERSION_TEXT.fullmatch(text.strip())
        # Package tools write a first version that many services never change.
        unchanged = is_package and match and match[1] in ("0.0.0", "0.0.1", "0.1.0", "1.0.0")
        if match and service[0] == "service" and not unchanged:
            place = (service, setting, file.root_id, file.path, line)
            self.settings.setdefault(place, (text.strip(), match[1]))


#: Words of a file name that say where it applies.
_ENVIRONMENT_WORD = re.compile(
    r"prod|production|staging|stage|stg|dev|development|test|testing|qa|uat|sandbox|preprod|local|live")


def _count(node: yamlite.Node | None) -> int | None:
    return int(node.text) if node is not None and re.fullmatch(r"\d+", node.text) else None


def _kubernetes_bytes(node: yamlite.Node | None) -> int | None:
    """``512Mi`` is binary and ``512M`` decimal in Kubernetes."""
    match = re.fullmatch(r"(\d+)([kKMGT]?)(i?)", node.text) if node is not None else None
    if match is None:
        return None
    if match[3]:
        return int(match[1]) * _BINARY[match[2].lower()] if match[2] else None
    return int(match[1]) * _DECIMAL[match[2]] if match[2] in _DECIMAL else None


def _compose_bytes(node: yamlite.Node | None) -> int | None:
    """``512M``, ``512m`` and ``512mb`` are all binary in Compose."""
    match = re.fullmatch(r"(\d+)([kmgt]?)b?", node.text.lower()) if node is not None else None
    return int(match[1]) * _BINARY[match[2]] if match else None


def _service_folder(path: str) -> str | None:
    """``services/payments`` for a path below that folder, else None."""
    parts = path.split("/")
    if len(parts) >= 3 and parts[0] in SERVICE_FOLDERS:
        return "/".join(parts[:2])
    return None


def _address_hosts(key: str, value: str) -> Iterator[str]:
    """Host names in a value that is clearly an address inside the estate.

    A bare word counts only with a URL scheme, a port, or a key such as
    ``LEDGER_HOST``. A dotted name counts only as a Kubernetes ``name.ns.svc`` address
    or in a private domain such as ``.internal``, because ``payments.example.com`` is
    not evidence of a service.
    """
    for part in value.split(","):
        match = re.fullmatch(
            r"\s*(?P<scheme>[A-Za-z][A-Za-z0-9+.:-]*://)?(?:[^/@\s]*@)?(?P<host>[A-Za-z0-9_-]+)"
            r"(?P<domain>(?:\.[A-Za-z0-9_-]+)*)(?P<port>:\d+)?(?:[/?]\S*)?\s*", part)
        if match is None:
            continue
        domain = match["domain"]
        if domain and not _PRIVATE_DOMAIN.search(domain.lower()):
            continue
        if domain or match["scheme"] or match["port"] or _ADDRESS_KEY.search(key.upper()):
            yield match["host"]


# --------------------------------------------------------------------------- build

def build(conn: sqlite3.Connection) -> dict:
    """Rebuild the map from the latest finished scan (clear and rebuild; caller commits).

    Node ids are derived from type and name, so they survive a rebuild. Besides the
    keys of the contract the result has ``unrecognised``: files that were read but
    that no detector covers.
    """
    ensure_schema(conn)
    facts = _Facts()
    scan_id = store.latest_scan_id(conn)
    files = [] if scan_id is None else _load_files(conn, scan_id, facts)
    if scan_id is not None:
        from kblayer import readings    # imported late: it uses this module

        facts.readings = readings.current(conn) if readings.any_imported(conn) else []
        _read_layout(conn, scan_id, files, facts)
    _read_files(files, facts)
    _resolve_references(facts)
    _read_generic(files, facts)         # after everything else, so that it repeats nothing
    _resolve_references(facts)
    _write_map(conn, facts)
    mentions, ambiguous = (0, 0) if scan_id is None else _attach_documents(conn, scan_id, facts)
    counts = Counter(node_type for node_type, _ in facts.names)

    def by_place(entry: dict) -> tuple[str, str, str]:
        return entry["root"], entry["path"], entry.get("reason", "")

    return {
        "nodes": dict(sorted(counts.items())),
        "edges": len(facts.edges),
        "mentions": mentions,
        "ambiguous": ambiguous,
        "unparsed": sorted(facts.unparsed, key=by_place),
        "unrecognised": sorted(facts.unrecognised, key=by_place),
    }


def _load_files(conn: sqlite3.Connection, scan_id: int, facts: _Facts) -> list[_File]:
    """Captured source and code items with their newest decoded text."""
    rows = conn.execute(
        "SELECT i.root_id, r.label, i.path, i.kind,"
        " (SELECT t.text FROM doc_text t WHERE t.sha256 = i.sha256"
        "  ORDER BY t.doc_text_id DESC LIMIT 1) AS text"
        " FROM item i JOIN root r ON r.root_id = i.root_id"
        " WHERE i.scan_id = ? AND i.state = 'captured'"
        " AND (i.kind IN ('source', 'code') OR i.kind = 'other' AND i.path LIKE '%.xml')"
        " ORDER BY i.root_id, i.path", (scan_id,),
    )
    files = []
    for row in rows:
        file = _File(row["root_id"], row["label"], row["path"], row["kind"], row["text"] or "")
        if row["kind"] == "other":
            from kblayer import infra       # imported late: it uses this module

            if not infra.is_other_read(row["path"], file.text):
                continue
        if row["text"] is None:
            facts.refuse(file, "captured, but no decoded text is stored")
        else:
            files.append(file)
    return files


def _read_layout(conn: sqlite3.Connection, scan_id: int, files: list[_File],
                 facts: _Facts) -> None:
    """Repositories, and services that follow from folder names."""
    candidates = _find_candidates(files, facts)
    paths: dict[int, list[str]] = defaultdict(list)
    for row in conn.execute(
        "SELECT root_id, path FROM item WHERE scan_id = ? AND state = 'captured' ORDER BY path",
        (scan_id,),
    ):
        paths[row["root_id"]].append(row["path"])
    roots = conn.execute(
        "SELECT DISTINCT r.root_id, r.label FROM root r JOIN item i ON i.root_id = r.root_id"
        " WHERE i.scan_id = ? ORDER BY r.root_id", (scan_id,),
    ).fetchall()
    label_counts = Counter(canonical(row["label"]) for row in roots)
    for row in roots:
        root_id, label = row["root_id"], row["label"]
        norm = canonical(label)
        if label_counts[norm] > 1:
            norm = f"{norm}#{root_id}"      # equal labels are still different repositories
        repository = facts.repositories[root_id] = facts.node("repository", label, norm)
        for path in paths[root_id]:
            folder = _service_folder(path)
            if folder is None or (root_id, folder) in facts.service_folders:
                continue
            service = facts.service(folder.split("/")[1])
            facts.service_folders[root_id, folder] = service
            cited = _File(root_id, label, path, "", "")
            facts.edge(service, "lives_in", repository, cited, 0, "folder_name")
        folders = {service for (owner, _), service in facts.service_folders.items() if owner == root_id}
        _name_folders(root_id, label, paths[root_id], candidates, facts)
        named = {service for (owner, _), service in facts.service_folders.items() if owner == root_id}
        has_folders = bool(folders) or len(named) > 1
        if sum(service[1] in candidates.names for service in named) > 1:
            facts.shared_roots[root_id] = candidates.names
        marker = next((name for name in SERVICE_MARKERS if name in paths[root_id]), None)
        if marker and not has_folders:
            service = facts.root_services[root_id] = facts.service(label)
            cited = _File(root_id, label, marker, "", "")
            facts.edge(service, "lives_in", repository, cited, 0, "root_name")
    facts.known |= {key[1] for key in facts.service_folders.values()}
    facts.known |= {key[1] for key in facts.root_services.values()}


def _name_folders(root_id: int, label: str, paths: list[str], candidates: "_Candidates",
                  facts: _Facts) -> None:
    """Folders outside ``services/`` that carry the name of a workload or of their own package."""
    repository = facts.repositories[root_id]
    first_file: dict[str, str] = {}
    for path in paths:
        folder = path.rpartition("/")[0]
        while folder:
            first_file.setdefault(folder, path)
            folder = folder.rpartition("/")[0]
    for folder in sorted(first_file, key=lambda f: (f.count("/"), f)):
        base = canonical(folder.rsplit("/", 1)[-1])
        inside = _File(root_id, label, folder + "/x", "", "")
        if facts.folder_service(inside) is not None or base == canonical(label):
            continue
        package = candidates.packages.get((root_id, folder), "")
        names_package = _is_part_of(base, package) and base not in GENERIC_NAMES
        if base not in candidates.names and not names_package:
            continue
        if package and not names_package and canonical(package) != base:
            continue                    # the folder declares something else
        service = facts.service_folders[root_id, folder] = facts.service(folder.rsplit("/", 1)[-1])
        if any(owner == root_id and (code == folder or code.startswith(folder + "/"))
               for owner, code in facts.code_folders):
            cited = _File(root_id, label, first_file[folder], "", "")
            facts.edge(service, "lives_in", repository, cited, 0, "named_folder")


@dataclass
class _Candidates:
    """Names found before anything is read, by which folders can be recognised."""

    names: set[str] = field(default_factory=set)                        # of workloads
    packages: dict[tuple[int, str], str] = field(default_factory=dict)  # folder -> package


def _find_candidates(files: list[_File], facts: _Facts) -> _Candidates:
    """Workload and package names. Files that cannot be read are reported later, by their reader."""
    found = _Candidates()
    trial = _Facts(repositories={file.root_id: ("repository", "") for file in files})
    for file in files:
        if file.kind == "code" or _package_reader(file):
            facts.code_folders.add((file.root_id, file.folder))
        try:
            reader = _package_reader(file)
            if reader is not None:
                reader(file, trial)
            elif file.name.lower().endswith((".yaml", ".yml", ".json")):
                for document in _documents(file, facts):
                    found.names |= _workload_names(document, file)
        except (ValueError, expat.ExpatError):
            continue
    found.packages = {place: key[1] for place, key in trial.package_folders.items()}
    facts.known |= set(found.packages.values())
    from kblayer import generic         # imported late: it uses this module

    facts.listed = generic.harvest(files, facts.known | found.names)
    if facts.readings:
        from kblayer import readings

        folders = {canonical(part) for file in files for part in (file.label, *file.path.split("/")[:-1])}
        facts.listed |= readings.new_services(
            facts.readings, facts.known | found.names | set(map(canonical, facts.listed)), folders)
    found.names |= set(map(canonical, facts.listed))
    # Services that only infrastructure files or the layout name.
    from kblayer import infra           # imported late: it uses this module

    named = infra.service_names(files, facts.known | found.names)
    facts.listed |= named
    found.names |= set(map(canonical, named))
    return found


def _workload_names(document: yamlite.Node, file: _File) -> set[str]:
    """Names under which a Kubernetes or Compose document runs something."""
    if document.scalar("apiVersion") and document.scalar("kind"):
        if document.scalar("kind").text not in KUBERNETES_WORKLOADS:
            return set()
        metadata = document.get("metadata")
        name = metadata.scalar("name") if metadata else None
        own = {canonical(name.text)} if name else set()
        return own | {canonical(n) for n in _other_names(document)}
    if _is_compose(document, file):
        names = set()
        for key, body in document.get("services").entries:
            image = _image_name(body.scalar("image"))
            names |= {canonical(name) for name in (key.text, image)
                      if name and canonical(name) not in GENERIC_NAMES}
            if body.get("build"):
                names.add(canonical(key.text))
        return names
    return set()


def _image_name(image: yamlite.Node | None) -> str:
    """``payroll`` for ``registry.example:5000/acme/payroll:2.4.1``."""
    return re.split(r"[:@]", image.text.rsplit("/", 1)[-1])[0] if image is not None else ""


def _image_version(image: yamlite.Node | None) -> str:
    match = re.fullmatch(r"[^@]*/?[^/:@]+:([^:/@]+)(?:@.*)?", image.text) if image is not None else None
    return match[1] if match else ""


def _pod(document: yamlite.Node) -> yamlite.Node | None:
    spec = document.get("spec")
    template = spec.get("template") if spec else None
    return template.get("spec") if template else None


def _other_names(document: yamlite.Node) -> list[str]:
    """Names besides its own that say which application a Kubernetes object is part of."""
    spec = document.get("spec") or yamlite.Node("map", 0)
    template = spec.get("template") or yamlite.Node("map", 0)
    groups = [spec.get("selector"), (spec.get("selector") or template).get("matchLabels")]
    groups += [(part.get("metadata") or yamlite.Node("map", 0)).get("labels")
               for part in (template, document)]
    names = [group.scalar(label).text for label in _APP_LABELS for group in groups
             if group is not None and group.scalar(label)]
    pod = _pod(document)
    containers = pod.get("containers") if pod else None
    if containers is not None and len(containers.items) == 1:
        names.append(_image_name(containers.items[0].scalar("image")))
    return [name for name in dict.fromkeys(names) if name and canonical(name) not in GENERIC_NAMES]


def _documents(file: _File, facts: _Facts) -> list[yamlite.Node]:
    """The parsed documents of a YAML or JSON file; read once."""
    place = (file.root_id, file.path)
    if place not in facts.documents:
        facts.documents[place] = ([yamlite.load_json(file.text)]
                                  if file.name.lower().endswith(".json")
                                  else yamlite.load(file.text).items)
    return facts.documents[place]


def _read_files(files: list[_File], facts: _Facts) -> None:
    """Run every reader. Package manifests come first: they name services by folder."""
    from kblayer import appformats     # imported late: it uses this module

    later = []
    config_maps = _ConfigMaps()
    for file in files:
        reader = _package_reader(file)
        if reader is None:
            later.append(file)
        else:
            _guard(reader, file, facts)
    _name_catalog_services(later, facts)
    facts.known |= {facts.service(name)[1] for name in sorted(facts.listed)}
    for file in later:
        if file.kind == "other":
            continue                    # read by ``infra``
        if file.kind == "code":
            _read_code(file, facts)
        elif file.name.upper() == "CODEOWNERS":
            _read_codeowners(file, facts)
        elif _DOCKERFILE.fullmatch(file.name):
            _read_dockerfile(file, facts)
        elif _REQUIREMENTS.fullmatch(file.name):
            _read_requirements(file, facts)
        elif _ENV_FILE.fullmatch(file.name) or file.name.lower().endswith(".properties"):
            _read_key_lines(file, facts)
        elif file.name.lower().endswith(".toml") and SETTINGS_FILE.fullmatch(file.name):
            _guard(_read_toml_settings, file, facts)
        elif file.name.lower().endswith((".yaml", ".yml", ".json")):
            _guard(lambda f, x: _read_structured(f, x, config_maps), file, facts)
        elif not appformats.is_own(file.path):
            facts.unrecognised.append({"root": file.label, "path": file.path})
    config_maps.apply(facts)
    from kblayer import infra           # imported late: it uses this module

    infra.read(files, facts)
    facts.unrecognised = [entry for entry in facts.unrecognised if (entry["root"], entry["path"]) not in {
        (file.label, file.path) for file in files if (file.root_id, file.path) in facts.claimed | facts.seen}]
    covered = {edge.src for edge in facts.edges if edge.relation == "owned_by"}
    for service, owner, file, line in facts.stated_owners:
        if service not in covered:
            facts.edge(service, "owned_by", _owner(facts, owner), file, line, "manifest_owner")


def _read_generic(files: list[_File], facts: _Facts) -> None:
    """Facts of files whose purpose no reader knows (``generic.py``)."""
    from kblayer import generic         # imported late: it uses this module

    facts.found = facts.infra_found + generic.read(files, facts)
    by_place = {(file.root_id, file.path): file for file in files}
    if facts.readings:
        from kblayer import readings

        # A reading may come from a text that no reader of this module knows, so it brings its place.
        by_place = {**{(r.root_id, r.path): _File(r.root_id, "", r.path, "", "") for r in facts.readings}, **by_place}
        facts.found += readings.as_facts(facts.readings, generic.Names(
            key[1] for key in facts.names if key[0] == "service"), {(f.root_id, f.path): f.text for f in files})
    for fact in generic.single_values(facts.found):
        file = by_place[fact.root_id, fact.path]
        if fact.kind == "owner":
            facts.edge(fact.service, "owned_by", _owner(facts, fact.text), file, fact.line, fact.origin)
        elif fact.kind == "port":
            facts.edge(fact.service, "listens_on", facts.node("port", fact.text), file, fact.line, fact.origin)
        elif fact.kind == "dependency" and fact.norm:
            facts.edge(fact.service, "depends_on", ("service", fact.norm), file, fact.line, fact.origin)
        elif fact.kind == "endpoint":
            facts.edge(fact.service, "exposes", facts.node("endpoint", fact.text, fact.norm), file, fact.line, fact.origin)
    for fact in facts.found:
        if fact.kind == "setting" and not fact.doubt:       # a key is there whatever its value is
            facts.edge(fact.service, "configured_by", facts.node("config_key", fact.key), by_place[fact.root_id, fact.path],
                       fact.line, fact.origin)


def _name_catalog_services(files: list[_File], facts: _Facts) -> None:
    """Make the services of software catalogue entries known before any other file is read.

    Whether a file belongs to a service is decided by the names known at that moment
    (``named_by_file``, ``_service_of_spec``). Without this pass a description in
    ``contracts/payroll.yaml`` was tied to its service only when the catalogue entry of
    ``payroll`` happened to come earlier in path order.
    """
    for file in files:
        if file.kind == "code" or not file.name.lower().endswith((".yaml", ".yml", ".json")):
            continue
        try:
            documents = _documents(file, facts)
        except ValueError:
            continue                    # reported when the file itself is read
        for document in documents:
            name = _catalog_name(document)
            if name is not None:
                facts.known.add(facts.service(name.text)[1])


def _catalog_name(document: yamlite.Node) -> yamlite.Node | None:
    """The name of a component in a software catalogue (Backstage), or None for anything else."""
    kind, version = document.scalar("kind"), document.scalar("apiVersion")
    if kind is None or version is None or kind.text != "Component":
        return None
    metadata = document.get("metadata")
    return metadata.scalar("name") if metadata and version.text.startswith("backstage.io/") else None


def _guard(reader: Callable[[_File, _Facts], None], file: _File, facts: _Facts) -> None:
    """Turn a parse failure into an ``unparsed`` entry."""
    try:
        reader(file, facts)
    except (ValueError, expat.ExpatError) as error:     # Unsupported and TOML errors included
        facts.refuse(file, str(error))


def _resolve_references(facts: _Facts) -> None:
    """Turn addresses and package names into ``depends_on`` where a service has that name."""
    for source, name, file, line, detector in facts.references:
        target = (facts.packages.get(name) or facts.aliases.get((file.root_id, canonical(name)))
                  or ("service", canonical(name)))
        if target in facts.names:
            facts.edge(source, "depends_on", target, file, line, detector)


def _write_map(conn: sqlite3.Connection, facts: _Facts) -> None:
    """Replace the stored map with the collected facts."""
    for table in ("map_mention", "map_ambiguous", "map_edge", "sysmap_value",
                  "sysmap_setting", "sysmap_fact", "sysmap_scope", "map_node"):
        conn.execute(f"DELETE FROM {table}")
    conn.executemany(
        "INSERT INTO map_node(node_id, type, name, norm) VALUES (?, ?, ?, ?)",
        [(_node_id(key), key[0], name, key[1]) for key, name in sorted(facts.names.items())],
    )
    edges = sorted(facts.edges.items(), key=lambda pair: (
        pair[0].root_id, pair[0].path, pair[0].line, pair[0].relation, pair[0].src, pair[0].dst))
    conn.executemany(
        "INSERT INTO map_edge(src, dst, relation, root_id, path, line, detector)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        [(_node_id(e.src), _node_id(e.dst), e.relation, e.root_id, e.path, e.line, detector)
         for e, detector in edges],
    )
    conn.executemany(
        "INSERT INTO sysmap_value(node_id, holder_id, root_id, path, line, value, redacted)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        [(_node_id(key), _node_id(holder), root_id, path, line, value, redacted)
         for (key, holder, root_id, path, line), (value, redacted) in sorted(facts.values.items())],
    )
    conn.executemany(
        "INSERT INTO sysmap_setting(service_id, setting, value, norm, root_id, path, line)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        [(_node_id(service), name, value, str(norm), root_id, path, line)
         for (service, name, root_id, path, line), (value, norm) in sorted(facts.settings.items())],
    )
    conn.executemany(
        "INSERT INTO sysmap_fact(service_id, kind, value, norm, target_id, root_id, path, line, key,"
        " environment, doubt, witness, origin, reading) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(_node_id(f.service), f.kind, f.text, f.norm, _target_id(f), f.root_id, f.path, f.line, f.key,
          ",".join(sorted(f.environment)), f.doubt, f.witness, f.origin, f.reading) for f in facts.found])
    conn.executemany(
        "INSERT INTO sysmap_scope(root_id, path, line, environment) VALUES (?, ?, ?, ?)",
        [(*place, ",".join(sorted(found))) for place, found in sorted(facts.scopes.items())])


def _target_id(fact) -> int:
    """The node on the other side of a fact of the generic reader; 0 when there is none."""
    if fact.kind in ("dependency", "forbidden") and fact.norm:
        return _node_id(("service", fact.norm))
    if fact.kind in ("owner", "endpoint"):
        return _node_id((fact.kind, fact.norm))
    return _node_id(("config_key", fact.key)) if fact.kind == "setting" else 0


# --------------------------------------------------------------------------- package manifests

def _package_reader(file: _File) -> Callable[[_File, _Facts], None] | None:
    return {
        "package.json": _read_package_json,
        "pyproject.toml": _read_pyproject,
        "go.mod": _read_go_mod,
        "pom.xml": _read_pom,
        "Chart.yaml": _read_chart,
        "Chart.yml": _read_chart,
    }.get(file.name)


def _declare_package(facts: _Facts, file: _File, full_name: str, line: int,
                     detector: str) -> NodeKey:
    """Record the service a manifest declares, linked to the folder that holds it.

    The manifest at the top of a repository of several workloads names the repository, unless a
    workload or a folder has that name too. Then the repository is returned and no service is made.
    """
    norm = canonical(_package_short_name(full_name))
    if not file.folder and file.root_id in facts.shared_roots and \
            norm not in facts.shared_roots[file.root_id] and ("service", norm) not in facts.names:
        return facts.repositories[file.root_id]
    service = facts.service(_package_short_name(full_name))
    facts.packages.setdefault(full_name, service)
    facts.package_folders[file.root_id, file.folder] = service
    facts.edge(service, "lives_in", facts.repositories[file.root_id], file, line, detector)
    in_folder = facts.service_folders.get((file.root_id, file.folder))
    if in_folder is None and not file.folder:
        in_folder = facts.root_services.get(file.root_id)
    facts.known.add(service[1])
    if in_folder is not None:
        facts.edge(in_folder, "packaged_as", service, file, line, detector)
    return service


def _read_chart(file: _File, facts: _Facts) -> None:
    """A Helm chart. Its ``appVersion`` is the service's version; ``version`` is the chart's own."""
    for document in _documents(file, facts):
        name = document.scalar("name")
        if name is None:
            continue
        service = facts.owning_service(file) or facts.service(name.text)
        facts.known.add(service[1])
        facts.package_folders.setdefault((file.root_id, file.folder), service)
        facts.edge(service, "lives_in", facts.repositories[file.root_id], file, name.line, "chart")
        version = document.scalar("appVersion")
        if version is not None:
            facts.version(service, version.text, version.line, file, is_package=True)


def _depend(facts: _Facts, file: _File, name: str, line: int, detector: str) -> None:
    owner = facts.owning_service(file)
    if owner is not None:
        facts.references.append((owner, name, file, line, detector))


def _read_package_json(file: _File, facts: _Facts) -> None:
    manifest = yamlite.load_json(file.text)
    name = manifest.scalar("name")
    if name is not None and manifest.get("workspaces") is None:   # a workspace root is no service
        service = _declare_package(facts, file, name.text, name.line, "package.json")
        version = manifest.scalar("version")
        if version is not None:
            facts.version(service, version.text, version.line, file, is_package=True)
    for section in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        for key, _ in (manifest.get(section) or yamlite.Node("map", 0)).entries:
            _depend(facts, file, key.text, key.line, "package.json")


def _toml_line(text: str, table: str, key: str) -> int | None:
    """Line of ``key = ...`` inside ``[table]``, or None when it is written another way."""
    current = ""
    for number, line in enumerate(text.split("\n"), start=1):
        header = re.match(r"\s*\[([^\[\]]+)\]\s*(#.*)?$", line)
        if header:
            current = header.group(1).strip()
        elif current == table and re.match(rf"\s*[\"']?{re.escape(key)}[\"']?\s*=", line):
            return number
    return None


def _read_pyproject(file: _File, facts: _Facts) -> None:
    data = tomllib.loads(file.text)
    project = data.get("project", {})
    poetry = data.get("tool", {}).get("poetry", {})
    for table, content in (("project", project), ("tool.poetry", poetry)):
        if not isinstance(content.get("name"), str):
            continue
        line = _toml_line(file.text, table, "name")
        if line is None:
            facts.refuse(file, f"the line of {table}.name could not be located")
            continue
        service = _declare_package(facts, file, content["name"], line, "pyproject.toml")
        version_line = _toml_line(file.text, table, "version")
        if isinstance(content.get("version"), str) and version_line is not None:
            facts.version(service, content["version"], version_line, file, is_package=True)
    _read_project_dependencies(file, facts, project.get("dependencies", []))
    for name in poetry.get("dependencies", {}):
        line = _toml_line(file.text, "tool.poetry.dependencies", name)
        if line is not None:
            _depend(facts, file, name, line, "pyproject.toml")


def _read_project_dependencies(file: _File, facts: _Facts, requirements: list) -> None:
    first = _toml_line(file.text, "project", "dependencies")
    lines = file.text.split("\n")
    for requirement in requirements:
        match = re.match(r"[A-Za-z0-9._-]+", str(requirement))
        if match is None or first is None:
            continue
        for number in range(first, len(lines) + 1):
            if str(requirement) in lines[number - 1]:
                _depend(facts, file, match.group(), number, "pyproject.toml")
                break


def _read_requirements(file: _File, facts: _Facts) -> None:
    for number, line in enumerate(file.text.split("\n"), start=1):
        match = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)", line)
        if match:
            _depend(facts, file, match.group(1), number, "requirements.txt")


def _read_go_mod(file: _File, facts: _Facts) -> None:
    in_block = False
    for number, line in enumerate(file.text.split("\n"), start=1):
        words = line.split("//")[0].split()
        if not words:
            continue
        if words[0] == "module" and len(words) == 2:
            _declare_package(facts, file, words[1].strip('"'), number, "go.mod")
        elif words[:2] == ["require", "("]:
            in_block = True
        elif words[0] == ")":
            in_block = False
        elif words[0] == "require" and len(words) >= 2:
            _depend(facts, file, words[1], number, "go.mod")
        elif in_block:
            _depend(facts, file, words[0], number, "go.mod")


def _read_pom(file: _File, facts: _Facts) -> None:
    """Project and dependency ``artifactId`` values, by element path."""
    values: list[tuple[str, str, int]] = []
    stack: list[str] = []
    buffer: list[str] = []
    parser = expat.ParserCreate()

    def refuse_doctype(*_args) -> None:
        raise ValueError(f"line {parser.CurrentLineNumber}: document type declarations are refused")

    def start(name: str, _attributes: dict) -> None:
        stack.append(name.rsplit(":", 1)[-1])
        buffer.clear()

    def end(_name: str) -> None:
        path = "/".join(stack)
        values.append((path, "".join(buffer).strip(), parser.CurrentLineNumber))
        stack.pop()
        buffer.clear()

    parser.StartDoctypeDeclHandler = refuse_doctype
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = buffer.append
    parser.Parse(file.text.encode("utf-8"), True)
    is_parent = any(path == "project/packaging" and text == "pom" for path, text, _ in values)
    for path, text, line in values:
        if path == "project/artifactId" and not is_parent:
            service = _declare_package(facts, file, text, line, "pom.xml")
            for other, version, at in values:
                if other == "project/version":
                    facts.version(service, version, at, file, is_package=True)
    for path, text, line in values:
        if path == "project/dependencies/dependency/artifactId":
            _depend(facts, file, text, line, "pom.xml")


# --------------------------------------------------------------------------- YAML and JSON files

def _read_structured(file: _File, facts: _Facts, config_maps: "_ConfigMaps") -> None:
    """Dispatch each document of a YAML or JSON file by its own content."""
    documents = _documents(file, facts)
    recognised = False
    for document in documents:
        if document.get("openapi") or document.get("swagger"):
            _read_openapi(document, file, facts)
        elif document.scalar("apiVersion") and document.scalar("kind"):
            _read_kubernetes(document, file, facts, config_maps)
        elif _is_compose(document, file):
            _read_compose(document, file, facts)
        elif _VALUES_FILE.fullmatch(file.name) or _looks_like_values(document):
            _read_values(document, file, facts)
        elif SETTINGS_FILE.fullmatch(file.name) and facts.owning_service(file):
            _read_nested_settings(facts.owning_service(file), document, file, facts, "settings_file")
        else:
            continue
        recognised = True
    if not recognised:
        facts.unrecognised.append({"root": file.label, "path": file.path})


def _read_openapi(document: yamlite.Node, file: _File, facts: _Facts) -> None:
    info = document.get("info")
    title = info.scalar("title") if info else None
    if title is not None:
        service = facts.service(title.text)
        facts.edge(service, "lives_in", facts.repositories[file.root_id], file, title.line,
                   "openapi")
        in_folder = _service_of_spec(document, file, facts)
        if in_folder is not None:
            facts.edge(in_folder, "holds_spec_of", service, file, title.line, "openapi")
    else:
        service = facts.holder(file)
        facts.refuse(file, "OpenAPI document without info.title; endpoints attached to "
                           f"{service[0]} {facts.names[service]}")
    version = info.scalar("version") if info else None
    if version is not None:
        facts.version(service, version.text, version.line, file, "api_version")
    _read_limits(service, document, file, facts)
    base = document.scalar("basePath")          # OpenAPI 2 only: always prefixed to the paths
    prefix = base.text.rstrip("/") if base and document.get("swagger") else ""
    for path_key, item in (document.get("paths") or yamlite.Node("map", 0)).entries:
        if not path_key.text.startswith("/"):
            continue                            # an x- extension
        if item.get("$ref"):
            facts.refuse(file, f"line {path_key.line}: path item uses $ref, methods not read")
        for method, _ in item.entries:
            if method.text in HTTP_METHODS:
                name = f"{method.text.upper()} {prefix}{path_key.text}"
                endpoint = facts.node("endpoint", name,
                                      endpoint_norm(method.text, prefix + path_key.text))
                facts.edge(service, "exposes", endpoint, file, method.line, "openapi")


def _service_of_spec(document: yamlite.Node, file: _File, facts: _Facts) -> NodeKey | None:
    """The service an API description belongs to: by its place, else by the one tag it uses."""
    owner = facts.owning_service(file)
    if owner is not None:
        return owner
    tags = {tag.text for _, item in (document.get("paths") or yamlite.Node("map", 0)).entries
            for _, operation in item.entries
            for tag in (operation.get("tags") or yamlite.Node("seq", 0)).items}
    name = canonical(next(iter(tags))) if len(tags) == 1 else ""
    return ("service", name) if ("service", name) in facts.names and name in facts.known else None


def _read_limits(service: NodeKey, document: yamlite.Node, file: _File, facts: _Facts) -> None:
    """Top-level extensions such as ``x-rate-limit-per-minute`` and ``x-max-request-bytes``."""
    for key, value in document.entries:
        if value.kind != "scalar":
            continue
        rate = re.fullmatch(r"x-rate-?limit-per-(second|minute|hour)", key.text.lower())
        if rate:
            facts.setting(service, f"requests_per_{rate[1]}", value, _count(value), file)
        elif re.fullmatch(r"x-max-(request|body|request-body|payload)-(bytes|size-bytes)",
                          key.text.lower()):
            facts.setting(service, "max_body", value, _count(value), file)


def _is_compose(document: yamlite.Node, file: _File) -> bool:
    services = document.get("services")
    if services is None or services.kind != "map":
        return False
    return bool(_COMPOSE_FILE.fullmatch(file.name)) or any(
        value.get("image") or value.get("build") for _, value in services.entries)


def _read_compose(document: yamlite.Node, file: _File, facts: _Facts) -> None:
    entries = document.get("services").entries
    services = _compose_services(entries, file, facts)
    for key, body in entries:
        service = services[key.text]
        image = body.scalar("image")
        if _is_own_image(service, key.text, image):
            facts.version(service, _image_version(image), image.line, file)
        facts.edge(service, "lives_in", facts.repositories[file.root_id], file, key.line, "compose")
        for name, value, line in _compose_environment(body.get("environment")):
            facts.config(service, name, value, file, line, "compose")
        for port in (body.get("ports") or yamlite.Node("seq", 0)).items:
            _read_compose_port(service, port, file, facts)
        _read_compose_resources(service, body, file, facts)
        depends_on = body.get("depends_on")
        if depends_on is not None:
            targets = depends_on.items or [name for name, _ in depends_on.entries]
            for target in targets:
                other = services.get(target.text) or facts.service(target.text)
                facts.edge(service, "depends_on", other, file, target.line, "compose")


def _compose_services(entries: list[tuple[yamlite.Node, yamlite.Node]], file: _File,
                      facts: _Facts) -> dict[str, NodeKey]:
    """The service of each Compose entry (see the module text)."""
    better: dict[str, NodeKey] = {}
    for key, body in entries:
        if canonical(key.text) in facts.known:
            continue
        names = [_image_name(body.scalar("image"))]
        if body.scalar("container_name"):
            names.append(body.scalar("container_name").text)
        found = next((canonical(name) for name in names if canonical(name) in facts.known), "")
        if found:
            better[key.text] = facts.service(found)
        elif body.get("build") and len([1 for _, other in entries if other.get("build")]) == 1:
            # The one entry built from this repository is the service the file belongs to.
            owner = facts.owning_service(file)
            if owner is not None and canonical(key.text) in GENERIC_NAMES:
                better[key.text] = owner
    services = {}
    taken = Counter(better.values())
    taken.update(("service", canonical(key.text)) for key, _ in entries if key.text not in better)
    for key, _ in entries:
        service = better.get(key.text)
        if service is None or taken[service] > 1:
            service = facts.service(key.text)
        else:
            facts.aliases[file.root_id, canonical(key.text)] = service
        services[key.text] = service
    return services


def _is_own_image(service: NodeKey, name: str, image: yamlite.Node | None) -> bool:
    """Whether an image is built for the service, so that its tag is the service's version."""
    built = canonical(_image_name(image))
    return bool(built) and any(_is_part_of(a, b) for a, b in (
        (built, service[1]), (service[1], built), (built, canonical(name))))


def _read_compose_resources(service: NodeKey, body: yamlite.Node, file: _File,
                            facts: _Facts) -> None:
    deploy = body.get("deploy") or yamlite.Node("map", 0)
    replicas = deploy.scalar("replicas")
    facts.setting(service, "replicas", replicas, _count(replicas), file)
    resources = deploy.get("resources")
    limits = resources.get("limits") if resources else None
    memory = (limits.scalar("memory") if limits else None) or body.scalar("mem_limit")
    facts.setting(service, "memory_limit", memory, _compose_bytes(memory), file)


def _compose_environment(node: yamlite.Node | None) -> Iterator[tuple[str, str | None, int]]:
    """(name, value or None, line) from the mapping or the list form."""
    if node is None:
        return
    for key, value in node.entries:
        yield key.text, None if value.is_null else value.text, key.line
    for item in node.items:
        name, equals, value = item.text.partition("=")
        if name:
            yield name, value if equals else None, item.line


def _read_compose_port(service: NodeKey, port: yamlite.Node, file: _File, facts: _Facts) -> None:
    if port.kind == "map":
        target, published = port.scalar("target"), port.scalar("published")
        inside = target.text if target else ""
        outside = published.text if published else ""
        line = target.line if target else port.line
    else:
        parts = port.text.split("/")[0].rsplit(":", 2)
        inside = parts[-1]
        outside = parts[-2] if len(parts) > 1 else ""
        line = port.line
    if "$" in port.text or "$" in inside + outside:
        facts.refuse(file, f"line {line}: port uses a variable, not read")
        return
    for value, relation in ((inside, "listens_on"), (outside, "publishes_port")):
        if re.fullmatch(r"\d+(-\d+)?", value):
            facts.edge(service, relation, facts.node("port", value), file, line, "compose")


# --------------------------------------------------------------------------- Kubernetes

@dataclass
class _ConfigMaps:
    """ConfigMaps and the workloads that load them; joined once every file is read."""

    maps: list[tuple[str, str, yamlite.Node, _File]] = field(default_factory=list)
    users: dict[tuple[int, str, str], set[NodeKey]] = field(
        default_factory=lambda: defaultdict(set))      # (root, namespace, map name) -> services

    def apply(self, facts: _Facts) -> None:
        for name, namespace, data, file in self.maps:
            holders = self.users.get((file.root_id, namespace, name)) or self._by_name(
                file.root_id, name) or {self._named_after(name, facts) or facts.holder(file)}
            detector = "k8s_configmap" if len(holders) == 1 else SHARED_MAP
            for holder in sorted(holders):
                self._attach(holder, data, file, facts, detector)

    def _by_name(self, root_id: int, name: str) -> set[NodeKey]:
        """Users in another namespace: an overlay often sets the namespace of both."""
        return {service for (root, _, used), services in self.users.items()
                if (root, used) == (root_id, name) for service in services}

    @staticmethod
    def _named_after(name: str, facts: _Facts) -> NodeKey | None:
        """``payroll`` for a map ``payroll-settings`` that no workload of the scan loads."""
        words = [word for word in canonical(name).split("-") if word not in GENERIC_NAMES]
        key = ("service", "-".join(words))
        return key if key in facts.names else None

    @staticmethod
    def _attach(holder: NodeKey, data: yamlite.Node, file: _File, facts: _Facts, detector: str) -> None:
        for key, value in data.entries:
            is_block = value.style in ("literal", "folded")
            text = None if value.is_null or is_block else value.text
            facts.config(holder, key.text, text, file, key.line, detector)
            if is_block:
                for number, line in enumerate(value.text.split("\n"), start=value.text_line):
                    match = _ENV_LINE.fullmatch(line)
                    if match:
                        facts.config(holder, match[1], match[2].strip(), file, number, detector)


def _read_kubernetes(document: yamlite.Node, file: _File, facts: _Facts,
                     config_maps: _ConfigMaps) -> None:
    kind = document.scalar("kind").text
    if kind == "List":
        for item in (document.get("items") or yamlite.Node("seq", 0)).items:
            if item.scalar("kind"):
                _read_kubernetes(item, file, facts, config_maps)
        return
    metadata = document.get("metadata")
    name = metadata.scalar("name") if metadata else None
    if name is None:
        if kind in KUBERNETES_SERVICE_KINDS + ("ConfigMap",):
            facts.refuse(file, f"line {document.line}: {kind} without metadata.name")
        return
    namespace = metadata.scalar("namespace").text if metadata.scalar("namespace") else ""
    if kind == "ConfigMap":
        config_maps.maps.append(
            (name.text, namespace, document.get("data") or yamlite.Node("map", 0), file))
    if _catalog_name(document) is not None:
        _read_catalog_entry(name, document, file, facts)
    if kind == "Ingress":
        _read_ingress(document, metadata, file, facts)
    if kind not in KUBERNETES_SERVICE_KINDS:
        return
    service = _kubernetes_service(name.text, document, file, facts)
    facts.edge(service, "lives_in", facts.repositories[file.root_id], file, name.line, "k8s")
    spec = document.get("spec")
    if spec is None:
        return
    if kind == "Service":
        _read_service_ports(service, spec, file, facts)
        return
    replicas = spec.scalar("replicas")
    facts.setting(service, "replicas", replicas, _count(replicas), file)
    pod = _pod(document)
    _read_workload_labels(service, document, file, facts)
    _read_memory_limit(service, pod, file, facts)
    for group in ("initContainers", "containers"):
        containers = pod.get(group) if pod else None
        for container in (containers.items if containers else []):
            _read_container(service, container, file, facts)
            image = container.scalar("image")
            if group == "containers" and _is_own_image(service, name.text, image):
                facts.version(service, _image_version(image), image.line, file)
            for map_name in _config_maps_of(container):
                config_maps.users[file.root_id, namespace, map_name].add(service)
            for source in (container.get("envFrom") or yamlite.Node("seq", 0)).items:
                reference = source.get("configMapRef")
                if reference and reference.scalar("name"):
                    map_name = reference.scalar("name").text
                    config_maps.users[file.root_id, namespace, map_name].add(service)


def _config_maps_of(container: yamlite.Node) -> Iterator[str]:
    """Maps from which a container takes single variables."""
    for variable in (container.get("env") or yamlite.Node("seq", 0)).items:
        origin = variable.get("valueFrom")
        reference = origin.get("configMapKeyRef") if origin else None
        if reference and reference.scalar("name"):
            yield reference.scalar("name").text


def _kubernetes_service(name: str, document: yamlite.Node, file: _File, facts: _Facts) -> NodeKey:
    """The service of a Kubernetes object: its own name, unless only its labels or image name one."""
    if canonical(name) not in facts.known:
        for other in _other_names(document):
            if canonical(other) in facts.known:
                service = facts.aliases[file.root_id, canonical(name)] = facts.service(other)
                return service
    return facts.service(name)


def _read_workload_labels(service: NodeKey, document: yamlite.Node, file: _File,
                          facts: _Facts) -> None:
    """The recommended version label, and labels or annotations that name the owner."""
    template = (document.get("spec") or yamlite.Node("map", 0)).get("template")
    for part in (document, template):
        metadata = part.get("metadata") if part else None
        for group in ("labels", "annotations"):
            for key, value in ((metadata.get(group) if metadata else None)
                               or yamlite.Node("map", 0)).entries:
                last = key.text.rsplit("/", 1)[-1].lower()
                if key.text == "app.kubernetes.io/version":
                    facts.version(service, value.text, value.line, file)
                elif last in ("owner", "team", "owning-team") and value.text:
                    facts.stated_owners.append((service, value.text, file, value.line))


def _read_catalog_entry(name: yamlite.Node, document: yamlite.Node, file: _File,
                        facts: _Facts) -> None:
    """A software catalogue entry (Backstage): owner and components it depends on."""
    service = facts.service(name.text)
    facts.known.add(service[1])
    facts.edge(service, "lives_in", facts.repositories[file.root_id], file, name.line, "catalog")
    spec = document.get("spec") or yamlite.Node("map", 0)
    owner = spec.scalar("owner")
    if owner is not None and not owner.text.startswith("user:"):
        team = owner.text.split(":", 1)[-1].rsplit("/", 1)[-1]
        facts.stated_owners.append((service, team, file, owner.line))
    for other in (spec.get("dependsOn") or yamlite.Node("seq", 0)).items:
        if other.text.startswith("component:"):
            target = other.text.split(":", 1)[1].rsplit("/", 1)[-1]
            facts.references.append((service, target, file, other.line, "catalog"))


def _read_ingress(document: yamlite.Node, metadata: yamlite.Node, file: _File,
                  facts: _Facts) -> None:
    """Limits that an ingress controller applies for the one service behind it."""
    empty = yamlite.Node("map", 0)
    services = set()
    for rule in ((document.get("spec") or empty).get("rules") or yamlite.Node("seq", 0)).items:
        for path in ((rule.get("http") or empty).get("paths") or yamlite.Node("seq", 0)).items:
            backend = (path.get("backend") or empty).get("service") or empty
            if backend.scalar("name"):
                services.add(canonical(backend.scalar("name").text))
    if len(services) != 1:
        return
    name = services.pop()
    service = facts.aliases.get((file.root_id, name)) or facts.service(name)
    for key, value in (metadata.get("annotations") or empty).entries:
        setting = {"limit-rps": "requests_per_second", "limit-rpm": "requests_per_minute",
                   "proxy-body-size": "max_body"}.get(key.text.rsplit("/", 1)[-1])
        if setting:
            norm = _compose_bytes(value) if setting == "max_body" else _count(value)
            facts.setting(service, setting, value, norm, file)


def _read_memory_limit(service: NodeKey, pod: yamlite.Node | None, file: _File,
                       facts: _Facts) -> None:
    """The memory limit of a replica; not read when several containers share the pod."""
    containers = pod.get("containers") if pod else None
    if containers is None or len(containers.items) != 1:
        return
    resources = containers.items[0].get("resources")
    limits = resources.get("limits") if resources else None
    memory = limits.scalar("memory") if limits else None
    facts.setting(service, "memory_limit", memory, _kubernetes_bytes(memory), file)


def _read_service_ports(service: NodeKey, spec: yamlite.Node, file: _File, facts: _Facts) -> None:
    for port in (spec.get("ports") or yamlite.Node("seq", 0)).items:
        for key, relation in (("port", "publishes_port"), ("targetPort", "listens_on")):
            value = port.scalar(key)
            if value is not None and value.text.isdigit():     # a named target port is no number
                facts.edge(service, relation, facts.node("port", value.text), file, value.line,
                           "k8s")


def _read_container(service: NodeKey, container: yamlite.Node, file: _File,
                    facts: _Facts) -> None:
    for port in (container.get("ports") or yamlite.Node("seq", 0)).items:
        value = port.scalar("containerPort")
        if value is not None:
            facts.edge(service, "listens_on", facts.node("port", value.text), file, value.line,
                       "k8s")
    for variable in (container.get("env") or yamlite.Node("seq", 0)).items:
        name, value = variable.scalar("name"), variable.scalar("value")
        if name is not None:
            # Cite the line that holds the value when there is one.
            line = value.line if value else name.line
            facts.config(service, name.text, value.text if value else None, file, line, "k8s")


# --------------------------------------------------------------------------- values and settings files

#: Where deployment values files keep the same facts, as key paths. The first that exists counts.
_VALUE_SHAPES: dict[str, tuple[tuple[str, ...], ...]] = {
    "replicas": (("replicaCount",), ("replicas",), ("deployment", "replicas"),
                 ("deployment", "replicaCount")),
    "memory_limit": (("resources", "limits", "memory"),
                     ("deployment", "resources", "limits", "memory")),
    "version": (("image", "tag"), ("deployment", "image", "tag")),
    "listens_on": (("containerPort",), ("service", "targetPort"), ("service", "containerPort"),
                   ("deployment", "containerPort"), ("ports", "http", "containerPort")),
    "publishes_port": (("service", "port"), ("port",)),
}
_ENVIRONMENT_SHAPES = (("env",), ("environment",), ("envVars",), ("extraEnv",), ("config",),
                       ("configMap", "data"), ("deployment", "env"))
_VALUES_KEYS = frozenset(("image", "replicaCount", "resources", "containerPort", "autoscaling",
                          "nodeSelector", "ingress", "livenessProbe", "readinessProbe"))
_OWN_SECTIONS = ("config", "settings", "app", "application", "limits", "rateLimit")
MAX_NESTED_KEYS = 500


def _at_path(node: yamlite.Node, path: tuple[str, ...]) -> yamlite.Node | None:
    for key in path:
        node = node.get(key) if node is not None else None
    return node


def _looks_like_values(document: yamlite.Node) -> bool:
    return sum(key.text in _VALUES_KEYS for key, _ in document.entries) >= 2


def _read_values(document: yamlite.Node, file: _File, facts: _Facts) -> None:
    """A values file of one service, or one with a section for each of several."""
    owner = facts.owning_service(file)
    rest = []
    for key, value in document.entries:
        if _looks_like_values(value):
            _read_workload_values(facts.service(key.text), value, file, facts)
        elif owner is None and canonical(key.text) in facts.known and value.kind == "map":
            _read_workload_values(facts.service(key.text), value, file, facts)
        else:
            rest.append((key, value))
    if owner is None:
        if len(rest) == len(document.entries):
            facts.refuse(file, "values file of no known service")
        return
    own = yamlite.Node("map", document.line, entries=rest,
                       positions={key.text: index for index, (key, _) in enumerate(rest)})
    _read_workload_values(owner, own, file, facts)


def _read_workload_values(service: NodeKey, values: yamlite.Node, file: _File,
                          facts: _Facts) -> None:
    for name, paths in _VALUE_SHAPES.items():
        node = next((n for n in (_at_path(values, path) for path in paths)
                     if n is not None and n.kind == "scalar" and not n.is_null), None)
        if node is None:
            continue
        if name == "version":
            facts.version(service, node.text, node.line, file)
        elif name in ("listens_on", "publishes_port"):
            if node.text.isdigit():
                facts.edge(service, name, facts.node("port", node.text), file, node.line, "values")
        elif name == "replicas":
            scaling = _at_path(values, ("autoscaling", "enabled"))
            if scaling is None or scaling.text.lower() != "true":
                facts.setting(service, name, node, _count(node), file)
        else:
            facts.setting(service, name, node, _kubernetes_bytes(node), file)
    for path in _ENVIRONMENT_SHAPES:
        node = _at_path(values, path)
        for name, value, line in _environment_entries(node):
            facts.config(service, name, value, file, line, "values")
    # Other sections belong to the platform (probes, scaling) or to a bundled chart.
    handled = {path[0] for paths in _VALUE_SHAPES.values() for path in paths}
    rest = [(k, v) for k, v in values.entries
            if k.text in _OWN_SECTIONS or (v.kind == "scalar" and k.text not in handled)]
    _read_nested_settings(service, yamlite.Node("map", values.line, entries=rest), file, facts, "values")


def _environment_entries(node: yamlite.Node | None) -> Iterator[tuple[str, str | None, int]]:
    """Variables written as a mapping, as ``NAME=value`` items or as name and value pairs."""
    if node is None:
        return
    for key, value in node.entries:
        if value.kind == "scalar" and re.fullmatch(r"[A-Z][A-Z0-9_]*", key.text):
            yield key.text, None if value.is_null else value.text, key.line
    for item in node.items:
        name, value = item.scalar("name"), item.scalar("value")
        if name is not None:
            yield name.text, value.text if value else None, value.line if value else name.line
    if node.items and all(item.kind == "scalar" for item in node.items):
        yield from _compose_environment(node)


def _profile_of(document: yamlite.Node) -> str:
    """The environment of a Spring document that counts for one profile only, or ''."""
    node = document.get("spring")
    for names in (("config", "activate", "on-profile"), ("profiles",)):
        found = node
        for name in names:
            found = found.get(name) if found is not None and found.kind == "map" else None
        if found is not None and found.kind == "scalar" and not found.is_null:
            return environment_word(found.text.strip()) or ""
    return ""


def _read_nested_settings(holder: NodeKey, document: yamlite.Node, file: _File, facts: _Facts,
                          detector: str) -> None:
    """Plain values at nested keys, under their dotted name (``server.port``)."""
    pending = [("", document)]
    count = 0
    profile = _profile_of(document)
    while pending:
        prefix, node = pending.pop(0)
        for key, value in node.entries:
            name = f"{prefix}.{key.text}" if prefix else key.text
            if value.kind == "map":
                pending.append((name, value))
            elif value.kind == "scalar" and not value.is_null and value.style not in ("literal", "folded"):
                if re.search(r"[._-]|[a-z][A-Z]", name) and " " not in name:
                    facts.config(holder, name, value.text, file, key.line, detector)
                    if profile:
                        facts.scopes[file.root_id, file.path, key.line] = frozenset({profile})
                    count += 1
        if count > MAX_NESTED_KEYS:
            facts.refuse(file, f"more than {MAX_NESTED_KEYS} settings; the rest is not read")
            return


def _read_key_lines(file: _File, facts: _Facts) -> None:
    """``KEY=value`` lines of an environment file, or a ``.properties`` file."""
    is_env = not file.name.lower().endswith(".properties")
    pattern = _ENV_LINE if is_env else _PROPERTIES_LINE
    holder = facts.holder(file)
    for number, line in enumerate(file.text.split("\n"), start=1):
        match = None if line.lstrip().startswith(("#", "!")) else pattern.fullmatch(line.rstrip())
        if match:
            value = match[2].strip()
            if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            facts.config(holder, match[1], value or None, file, number,
                         "env_file" if is_env else "properties")


def _read_toml_settings(file: _File, facts: _Facts) -> None:
    """Plain values of a settings file in TOML, under their dotted name."""
    holder = facts.owning_service(file)
    if holder is None:
        facts.unrecognised.append({"root": file.label, "path": file.path})
        return
    pending = [("", tomllib.loads(file.text))]
    while pending:
        table, content = pending.pop(0)
        for key, value in content.items():
            name = f"{table}.{key}" if table else key
            if isinstance(value, dict):
                pending.append((name, value))
            elif isinstance(value, (str, int, float)) and not isinstance(value, bool):
                line = _toml_line(file.text, table, key)
                if line is not None and re.search(r"[._-]", name):
                    facts.config(holder, name, str(value), file, line, "settings_file")


# --------------------------------------------------------------------------- Dockerfile, CODEOWNERS

def _read_dockerfile(file: _File, facts: _Facts) -> None:
    """``ENV`` instructions, including continued ones, and ``EXPOSE``."""
    holder = facts.holder(file)
    in_env = False
    for number, line in enumerate(file.text.split("\n"), start=1):
        content = line.strip()
        if not in_env:
            exposed = re.match(r"EXPOSE\s+(\d{2,5})(?:/tcp)?$", content, re.IGNORECASE)
            if exposed and holder[0] == "service":
                facts.edge(holder, "listens_on", facts.node("port", exposed[1]), file, number,
                           "dockerfile")
            match = re.match(r"ENV\s+(.*)", content, re.IGNORECASE)
            if match is None:
                continue
            content = match[1]
        elif content.startswith("#"):
            continue
        old_form = None if in_env else re.fullmatch(r"([A-Za-z_]\w*)\s+([^=\\]+)", content)
        pairs = [old_form.groups()] if old_form else re.findall(
            r"([A-Za-z_]\w*)=(\"[^\"]*\"|'[^']*'|[^\s\\]*)", content)
        for name, value in pairs:
            facts.config(holder, name, value.strip("\"'"), file, number, "dockerfile")
        in_env = content.endswith("\\")


def _read_codeowners(file: _File, facts: _Facts) -> None:
    """Ownership rules. Patterns are relative to the folder the repository starts in."""
    base = re.sub(r"(^|/)(\.github|\.gitlab|docs)$", "", file.folder)
    rules: list[tuple[str, list[str], int]] = []
    for number, line in enumerate(file.text.split("\n"), start=1):
        words = line.split(" #")[0].split()
        if not words or words[0].startswith("#"):
            continue
        if words[0].startswith(("[", "^[", "!")):
            facts.refuse(file, f"line {number}: section headers and negation are not supported")
            continue
        owners = [word for word in words[1:] if "@" in word]
        rules.append((words[0], owners, number))
        path = facts.node("path", words[0], f"{file.root_id}:{base}:{words[0]}")
        for owner in owners:
            facts.edge(path, "owned_by", _owner(facts, owner), file, number, "codeowners")
    for (root_id, folder), service in _main_folders(facts):
        inside = folder[len(base) + 1:] if base and folder.startswith(base + "/") else folder
        if root_id == file.root_id and (not base or inside != folder):
            _own_service(service, inside, rules, file, facts)
    if not base and file.root_id in facts.root_services:
        _own_service(facts.root_services[file.root_id], "", rules, file, facts)


def _main_folders(facts: _Facts) -> list[tuple[tuple[int, str], NodeKey]]:
    """Service folders; of several folders of one service in a repository those with its code."""
    by_service: dict[tuple[int, NodeKey], list[str]] = defaultdict(list)
    for (root_id, folder), service in facts.service_folders.items():
        by_service[root_id, service].append(folder)
    chosen = []
    for (root_id, service), folders in by_service.items():
        with_code = [folder for folder in folders if any(
            owner == root_id and (code == folder or code.startswith(folder + "/"))
            for owner, code in facts.code_folders)]
        chosen += [((root_id, folder), service) for folder in with_code or folders]
    return sorted(chosen)


def _owner(facts: _Facts, name: str) -> NodeKey:
    return facts.node("owner", name, name.lower())      # code hosts ignore case in handles


def _own_service(service: NodeKey, folder: str, rules: list[tuple[str, list[str], int]],
                 file: _File, facts: _Facts) -> None:
    """The last rule that covers the whole folder decides, as code hosts do."""
    for pattern, owners, line in reversed(rules):
        if _covers(pattern, folder):
            for owner in owners:
                facts.edge(service, "owned_by", _owner(facts, owner), file, line, "codeowners")
            return


def _covers(pattern: str, folder: str) -> bool:
    """True when a CODEOWNERS pattern certainly covers everything below ``folder``."""
    if pattern in ("*", "**", "/**", "/"):
        return True
    if pattern.endswith("/*") and pattern.strip("/")[:-2] == folder != "":
        return True                 # "payroll/*" names the files of that folder, so its owner
    plain = re.sub(r"/(\*\*)?$", "", pattern)
    if not folder or re.search(r"[*?\[\\]", plain):
        return False
    if "/" not in plain:
        return plain in folder.split("/")
    plain = plain.lstrip("/")
    return folder == plain or folder.startswith(plain + "/")


# --------------------------------------------------------------------------- error strings in code

_LOG_METHODS = r"(?:error|exception|critical|fatal|warning|warn)"
#: What stands before ``.error(`` when it is a logger ("catalog" and "dialog" are not).
_LOG_RECEIVER = re.compile(
    r"(?:^|_)(?:log|logger|logging|LOG|LOGGER|slog|klog|glog)$|(?:^|[a-z0-9])Log(?:ger)?$|^console$")
_LANGUAGES = {
    "python": re.compile(rf"\braise\s+[\w.]+\s*\(|\.{_LOG_METHODS}\s*\("),
    "javascript": re.compile(
        rf"\bnew\s+\w*(?:Error|Exception)\s*\(|\bthrow\s+(?:new\s+)?[\w.]+\s*\("
        rf"|\.{_LOG_METHODS}\s*\("),
    "java": re.compile(rf"\bthrow\s+(?:new\s+)?[\w.]+\s*\(|\.{_LOG_METHODS}\s*\("),
    "go": re.compile(
        r"\berrors\.New\s*\(|\bfmt\.Errorf\s*\(|\bpanic\s*\("
        r"|\.(?:Error|Fatal|Panic|Warn)\w*\s*\("),
}
_LANGUAGE_BY_SUFFIX = {
    "py": "python", "js": "javascript", "jsx": "javascript", "mjs": "javascript",
    "cjs": "javascript", "ts": "javascript", "tsx": "javascript", "java": "java", "kt": "java",
    "go": "go",
}
#: Simple arguments before the message, a message keyword, and a formatting call around it.
_BEFORE_MESSAGE = re.compile(
    r"\s*(?:[^()\"'`,;]{0,80},\s*){0,3}(?:(?:detail|message|msg)\s*=\s*)?"
    r"(?:(?:String\.format|fmt\.Sprintf|util\.format)\(\s*)?")
_STRING_START = {
    "python": re.compile(r"[rbfuRBFU]{0,2}(\"\"\"|'''|\"|')"),
    "javascript": re.compile(r"(\"|'|`)"),
    "java": re.compile(r"(\"\"\"|\"|')"),
    "go": re.compile(r"(\"|`)"),
}
_SIMPLE_ESCAPES = {"n": "\n", "t": "\t", "r": "\r"}
_PLACEHOLDER = re.compile(
    r"\$?\{[^{}]*\}|%(?:\(\w+\))?(?:\d+\$)?[-+#0]*(?:\d+|\*)?(?:\.(?:\d+|\*))?[hlLqjzt]*[a-zA-Z]")
MAX_MESSAGE = 1000


def _read_code(file: _File, facts: _Facts) -> None:
    language = _LANGUAGE_BY_SUFFIX.get(file.name.rsplit(".", 1)[-1].lower())
    if language is None:
        facts.unrecognised.append({"root": file.label, "path": file.path})
        return
    holder = facts.holder(file)
    comment = "#" if language == "python" else ("//", "*", "/*")
    for call in _LANGUAGES[language].finditer(file.text):
        line_start = file.text.rfind("\n", 0, call.start()) + 1
        if file.text[line_start:call.start()].lstrip().startswith(comment):
            continue
        if call.group().startswith(".") and not _is_logger(file.text, call.start()):
            continue
        start = _BEFORE_MESSAGE.match(file.text, call.end()).end()
        if _STRING_START[language].match(file.text, start) is None:
            continue                                    # the message is not a literal
        line = file.text.count("\n", 0, start) + 1
        message = _read_message(file.text, start, language)
        if message is None:
            facts.refuse(file, f"line {line}: message literal could not be read to its end")
        elif re.search(r"[^\W\d_]", _PLACEHOLDER.sub("", message)):
            norm = _PLACEHOLDER.sub("{}", message)
            facts.edge(holder, "emits", facts.node("error_string", message, norm), file, line,
                       f"{language}_call")


def _is_logger(text: str, dot: int) -> bool:
    """Whether the name before the dot at ``dot`` is a logger."""
    receiver = re.search(r"\w*$", text[max(0, dot - 60):dot].removesuffix("()"))
    return _LOG_RECEIVER.search(receiver.group()) is not None


def _read_message(text: str, pos: int, language: str) -> str | None:
    """A literal, or a concatenation in which each expression becomes ``{}``."""
    parts: list[str] = []
    while sum(map(len, parts)) <= MAX_MESSAGE:
        literal = _read_literal(text, pos, language)
        if literal is not None:
            parts.append(literal[0])
            pos = literal[1]
        else:
            end = _skip_expression(text, pos)
            if end is None:
                return None
            parts.append("{}")
            pos = end
        pos = _skip_space(text, pos)
        if text[pos:pos + 1] == "+":
            pos = _skip_space(text, pos + 1)
        elif language == "python" and _STRING_START[language].match(text, pos):
            continue                                    # adjacent literals are joined
        else:
            return "".join(parts) if text[pos:pos + 1] in (",", ")", "%", ".") else None
    return None


def _skip_space(text: str, pos: int) -> int:
    return re.compile(r"\s*").match(text, pos).end()


def _read_literal(text: str, pos: int, language: str) -> tuple[str, int] | None:
    """The string literal at ``pos`` and the position after it, or None."""
    opening = _STRING_START[language].match(text, pos)
    if opening is None:
        return None
    quote = opening[1]
    is_raw = "r" in opening[0].lower() or (language == "go" and quote == "`")
    spans_lines = len(quote) == 3 or quote == "`"
    value: list[str] = []
    pos = opening.end()
    while pos < len(text):
        if text.startswith(quote, pos):
            return "".join(value), pos + len(quote)
        char = text[pos]
        if char == "\n" and not spans_lines:
            return None
        if char == "\\" and not is_raw:
            escaped = text[pos + 1:pos + 2]
            if escaped != "\n":                         # an escaped line break disappears
                value.append(_SIMPLE_ESCAPES.get(escaped, escaped))
            pos += 2
            continue
        value.append(char)
        pos += 1
    return None


def _skip_expression(text: str, pos: int) -> int | None:
    """End of an expression inside a concatenation: the next '+', ',' or ')' at its level."""
    depth = 0
    quote = ""
    for index in range(pos, min(len(text), pos + 500)):
        char = text[index]
        if quote:
            if char == quote and text[index - 1] != "\\":
                quote = ""
        elif char in "\"'`":
            quote = char
        elif depth == 0 and char in "+,)":
            return index if index > pos else None
        elif char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
    return None


# --------------------------------------------------------------------------- templates

def _fragments(template: str) -> list[str]:
    """The literal pieces of an error string between its placeholders."""
    pieces = (piece.replace("%%", "%").strip() for piece in _PLACEHOLDER.split(template))
    return [piece for piece in pieces if piece]


def _letters(fragments: Iterable[str]) -> int:
    return sum(char.isalnum() for piece in fragments for char in piece)


def _find_in_order(text: str, fragments: list[str], start: int, gap: int) -> tuple[int, int] | None:
    """First place where all fragments follow each other, at most ``gap`` characters apart.

    White space inside a fragment matches any white space; a gap never crosses a line.
    """
    patterns = [re.compile(r"\s+".join(map(re.escape, piece.split()))) for piece in fragments]
    for first in patterns[0].finditer(text, start):
        end = first.end()
        for pattern in patterns[1:]:
            following = pattern.search(text, end)
            if (following is None or following.start() - end > gap
                    or "\n" in text[end:following.start()]):
                break
            end = following.end()
        else:
            return first.start(), end
    return None


# --------------------------------------------------------------------------- mentions in documents

MIN_NAME = 4
#: Ordinary hyphenated words that would otherwise look like identifiers.
ORDINARY_COMPOUNDS = frozenset(
    "back-end built-in e-mail end-to-end follow-up front-end full-stack log-in on-call "
    "open-source read-only real-time sign-in sign-up third-party".split())


def is_distinctive(name: str) -> bool:
    """Whether a name may be attached wherever it occurs as a whole token.

    At least four characters, and visibly an identifier: it holds one of
    ``- _ . / @``, a digit, a space, or a capital after a small letter. Ordinary
    compounds ("read-only") are excluded. A single plain word ("payments",
    "PORT") is always treated as a common word; ``_name_pattern`` lists the few
    places where it is still attached.
    """
    if len(name) < MIN_NAME or name.lower() in ORDINARY_COMPOUNDS:
        return False
    return bool(re.search(r"[-_./@\d ]|[a-z][A-Z]", name))


def _name_pattern(name: str) -> re.Pattern[str]:
    """Whole-token, case-sensitive pattern; the last matched group is the name itself.

    A name that is not distinctive is attached only in backticks, before "service"
    or "app", after "service", behind ``services/`` or ``apps/``, or where it stands
    alone: a whole table cell, a whole title, or a whole heading or the part of a
    heading after a colon.
    """
    escaped = re.escape(name)
    if is_distinctive(name):
        return re.compile(rf"(?<![\w-])(?<!\w\.)({escaped})(?![\w-]|\.\w)")
    return re.compile(
        rf"(?<=`)({escaped})(?=`)"
        rf"|(?<![\w-])({escaped})(?= (?:service|app)\b)"
        rf"|(?:(?<=\bservice )|(?<=\bservices/)|(?<=\bapps/))({escaped})(?![\w-]|\.\w)"
        rf"|(?:^#{{1,6}} +(?:[^\n]*: +)?|^title: *)({escaped})(?=[ \r]*$)"
        rf"|\| *({escaped})(?= *\|)", re.MULTILINE)


PATH_TOKEN = re.compile(
    r"(?<![\w/.}-])(?:\b(GET|PUT|POST|DELETE|OPTIONS|HEAD|PATCH|TRACE)[ `]+)?"
    r"((?:/(?:\{[^{}\s/]*\}|[\w.~:@%-])+)+)")
Matches = dict[tuple[int, int], set[NodeKey]]


class _Documents:
    """Distinct passage bodies of the scan's documents, searched through ``passage_fts``."""

    def __init__(self, conn: sqlite3.Connection, scan_id: int) -> None:
        self.conn = conn
        self.places: dict[int, list[sqlite3.Row]] = defaultdict(list)
        for row in conn.execute(
            "SELECT b.body_id, b.body_hash, i.root_id, i.path, p.start_line FROM item i"
            " JOIN doc_text t ON t.doc_text_id = (SELECT MAX(d.doc_text_id) FROM doc_text d"
            "                                     WHERE d.sha256 = i.sha256)"
            " JOIN passage p ON p.doc_text_id = t.doc_text_id"
            " JOIN body b ON b.body_hash = p.body_hash"
            " WHERE i.scan_id = ? AND i.state = 'captured' AND i.kind = 'doc'"
            " ORDER BY i.root_id, i.path, p.ord", (scan_id,),
        ):
            self.places[row["body_id"]].append(row)
        self._texts: dict[int, str] = {}

    def candidates(self, phrases: Iterable[str]) -> list[tuple[int, str]]:
        """(body_id, text) of document bodies that contain every phrase."""
        quoted = ['"' + phrase.replace('"', '""') + '"' for phrase in phrases
                  if re.search(r"[^\W_]", phrase)]
        if not quoted:
            return []
        # The index also holds the sources. Their texts, some of them megabytes, are not fetched.
        rows = self.conn.execute(
            "SELECT rowid FROM passage_fts WHERE passage_fts MATCH ? ORDER BY rowid", (" AND ".join(quoted),))
        return [(row["rowid"], self._text(row["rowid"])) for row in rows if row["rowid"] in self.places]

    def _text(self, body_id: int) -> str:
        if body_id not in self._texts:
            self._texts[body_id] = self.conn.execute(
                "SELECT text FROM passage_fts WHERE rowid = ?", (body_id,)).fetchone()["text"]
        return self._texts[body_id]


def _attach_documents(conn: sqlite3.Connection, scan_id: int, facts: _Facts) -> tuple[int, int]:
    """Write ``map_mention`` and ``map_ambiguous``; returns both counts."""
    documents = _Documents(conn, scan_id)
    found: dict[int, Matches] = defaultdict(lambda: defaultdict(set))
    texts: dict[int, str] = {}
    unknown: set[tuple[int, int, int]] = set()      # endpoint spans whose method is not in the map

    def add(body_id: int, text: str, span: tuple[int, int], keys: Iterable[NodeKey]) -> None:
        texts[body_id] = text
        found[body_id][span].update(keys)

    for key, spellings in sorted(facts.spellings.items()):
        if key[0] in ("service", "config_key", "owner"):
            for name in sorted(spellings):
                pattern = _name_pattern(name)
                for body_id, text in documents.candidates([name]):
                    for match in pattern.finditer(text):
                        add(body_id, text, match.span(match.lastindex), [key])
        elif key[0] == "error_string":
            for body_id, text, span in _template_mentions(documents, facts.names[key]):
                add(body_id, text, span, [key])
    for body_id, text, span, keys, method_known in _endpoint_mentions(documents, facts):
        add(body_id, text, span, keys)
        if not method_known:
            unknown.add((body_id, *span))

    mentions, ambiguous = set(), set()
    for body_id, matches in found.items():
        for span, keys in _drop_nested(matches).items():
            if len(keys) == 1 and (body_id, *span) not in unknown:
                body_hash = documents.places[body_id][0]["body_hash"]
                mentions.add((_node_id(next(iter(keys))), body_hash, *span))
                continue
            name = texts[body_id][span[0]:span[1]]
            nodes = json.dumps(sorted(map(_node_id, keys)))
            for place in documents.places[body_id]:
                line = place["start_line"] + texts[body_id].count("\n", 0, span[0])
                ambiguous.add((name, nodes, place["root_id"], place["path"], line))
    conn.executemany(
        "INSERT OR IGNORE INTO map_mention(node_id, body_hash, start, end) VALUES (?, ?, ?, ?)",
        sorted(mentions))
    conn.executemany(
        "INSERT OR IGNORE INTO map_ambiguous(name, candidates, root_id, path, line)"
        " VALUES (?, ?, ?, ?, ?)", sorted(ambiguous))
    return tuple(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                 for table in ("map_mention", "map_ambiguous"))


def _drop_nested(matches: Matches) -> Matches:
    """Drop a name found strictly inside a longer name ("payments" in "payments app").

    Error strings neither hide the names inside them nor get hidden.
    """
    names = [span for span, keys in matches.items()
             if any(key[0] != "error_string" for key in keys)]
    kept: Matches = {}
    for span, keys in matches.items():
        nested = any(other != span and other[0] <= span[0] and span[1] <= other[1]
                     for other in names)
        remaining = {key for key in keys if key[0] == "error_string" or not nested}
        if remaining:
            kept[span] = remaining
    return kept


_ERROR_CODE = re.compile(r"(?<![\w-])(?:[A-Z][A-Z0-9]+[-_]\d{2,}|[A-Z]{2,}\d{3,})(?![\w-])")
#: Prefixes of standards and algorithms, which are not error codes.
_STANDARDS = re.compile(r"(ISO|RFC|SHA|UTF|HTTP|CVE|AES|RSA|IEC|IEEE|TLS)[-_]?\d")


def _error_codes(template: str) -> list[str]:
    """Codes such as ``PAY-1042`` in the literal part of an error string."""
    literal = _PLACEHOLDER.sub("{}", template)
    return sorted({code for code in _ERROR_CODE.findall(literal) if not _STANDARDS.match(code)})


def _template_mentions(documents: _Documents,
                       template: str) -> Iterator[tuple[int, str, tuple[int, int]]]:
    """Places where a document names an error string.

    Either its error code, or its text with any values in the placeholders; for the
    text, the longest literal piece needs twelve characters and two words.
    """
    for code in _error_codes(template):
        pattern = _name_pattern(code)
        for body_id, text in documents.candidates([code]):
            for match in pattern.finditer(text):
                yield body_id, text, match.span(1)
    fragments = _fragments(template)
    longest = max(fragments, key=len)
    if len(longest) < 12 or " " not in longest:
        return
    words = longest.split()
    phrase = " ".join(words[1:-1] if len(words) > 2 else words)     # edge words may be partial
    for body_id, text in documents.candidates([phrase]):
        start = 0
        while (span := _find_in_order(text, fragments, start, gap=120)) is not None:
            yield body_id, text, span
            start = span[1]


def _endpoint_mentions(
    documents: _Documents, facts: _Facts,
) -> Iterator[tuple[int, str, tuple[int, int], list[NodeKey], bool]]:
    """Endpoint paths in documents: (body, text, span, candidate nodes, method is in the map).

    Parameter names may differ. A path without a method belongs to every method of
    that path, so it is ambiguous when there are several.
    """
    by_path: dict[str, list[NodeKey]] = defaultdict(list)
    for key in facts.names:
        if key[0] == "endpoint":
            by_path[key[1].split(" ", 1)[1]].append(key)
    for path, keys in sorted(by_path.items()):
        for body_id, text in documents.candidates(re.split(r"\{\}|/", path)):
            for match in PATH_TOKEN.finditer(text):
                written = match[2].rstrip(".:")
                if endpoint_norm("", written).strip() != path:
                    continue
                end = match.start(2) + len(written)
                if text[end:end + 1] in ("/", "{"):
                    continue
                exact = [key for key in keys if match[1] and key[1].startswith(match[1] + " ")]
                start = match.start(1) if match[1] else match.start(2)
                known = bool(exact) or not match[1]
                yield body_id, text, (start, end), exact or keys, known


# --------------------------------------------------------------------------- lookup

_RANKS = ("exact", "prefix", "contains")
_TYPE_ORDER = ("service", "endpoint", "config_key", "error_string", "path", "owner",
               "repository", "port")


@dataclass
class _Hit:
    rank: int                   # index into _RANKS
    weight: int = 0             # higher first within the same rank
    via: str = ""               # relation that led here from an exact service match


def lookup(conn: sqlite3.Connection, term: str, limit: int = 20) -> list[dict]:
    """Resolve a service, path, endpoint, configuration key or log line to map nodes.

    Exact canonical matches come first, then prefixes, then partial matches. For a
    log line, an error string is ``exact`` when the template covers the whole line
    and ``contains`` when the line holds more than the message; names and paths
    inside the line are found as well. Each hit lists its edges with their root,
    path and line, and the hashes of the passage bodies that mention it. A hit with
    ``via`` was reached from an exact service match over that relation.
    """
    term = " ".join(term.strip().strip("`").split())
    if not term or limit <= 0:
        return []
    nodes = {row["node_id"]: row for row in conn.execute(
        "SELECT node_id, type, name, norm FROM map_node ORDER BY type, norm")}
    hits: dict[int, _Hit] = {}
    for node_id, node in nodes.items():
        hit = _match_node(node, term)
        if hit is not None:
            hits[node_id] = hit
    for node_id, hit in _match_file_path(conn, nodes, term).items():
        if node_id not in hits or hit.rank < hits[node_id].rank:
            hits[node_id] = hit
    _follow_service_names(conn, nodes, hits)

    def order(node_id: int) -> tuple:
        hit, node = hits[node_id], nodes[node_id]
        return (hit.rank, bool(hit.via), -hit.weight, _TYPE_ORDER.index(node["type"]),
                node["norm"])

    return [_describe(conn, nodes, node_id, hits[node_id])
            for node_id in sorted(hits, key=order)[:limit]]


def _match_node(node: sqlite3.Row, term: str) -> _Hit | None:
    if node["type"] == "endpoint":
        return _match_endpoint(node["name"], term)
    if node["type"] == "port":
        return _Hit(0) if node["name"] == term else None
    if node["type"] == "error_string":
        return _match_error(node["name"], term)
    if node["type"] in ("service", "repository"):
        wanted, stored = canonical(term), node["norm"].split("#")[0]
    else:
        wanted, stored = term, node["name"]
        if node["type"] == "owner":
            wanted, stored = wanted.lower().lstrip("@"), stored.lower().lstrip("@")
    if wanted == stored:
        return _Hit(0)
    if " " in term and len(stored) >= MIN_NAME and _is_word_of(node["type"], stored, term):
        return _Hit(2, weight=len(stored))
    return _match_part(wanted, stored)


def _is_word_of(node_type: str, stored: str, term: str) -> bool:
    """Whether a name is one of the words of a longer term, such as a log line."""
    pattern = re.escape(stored)
    flags = re.IGNORECASE
    if node_type in ("service", "repository"):
        pattern = "[-_ ]".join(map(re.escape, stored.split("-")))
    elif node_type == "config_key":
        flags = 0                       # configuration keys are case-sensitive
    return re.search(rf"(?<![\w-]){pattern}(?![\w-])", term, flags) is not None


def _match_part(wanted: str, stored: str) -> _Hit | None:
    """Prefix (two characters or more) or substring (three or more), ignoring case."""
    wanted, stored = wanted.casefold(), stored.casefold()
    if len(wanted) >= 2 and stored.startswith(wanted):
        return _Hit(1)
    if len(wanted) >= 3 and wanted in stored:
        return _Hit(2)
    return None


def _match_error(template: str, term: str) -> _Hit | None:
    flat = " ".join(template.split())
    if term == flat:
        return _Hit(0, weight=MAX_MESSAGE)
    fragments = _fragments(template)
    weight = _letters(fragments)
    # Eight literal letters or digits are the least that says anything about a log line.
    span = _find_in_order(term, fragments, 0, gap=400) if weight >= 8 else None
    if span is None:
        part = _match_part(term, flat)
        return part and _Hit(part.rank, weight=_letters([term]))    # a quoted piece of the message
    opens_with_value = _PLACEHOLDER.match(flat) is not None
    closes_with_value = re.search(rf"(?:{_PLACEHOLDER.pattern})$", flat) is not None
    covers_start = span[0] == 0 or (opens_with_value and " " not in term[:span[0]].strip())
    covers_end = span[1] == len(term) or (closes_with_value and " " not in term[span[1]:].strip())
    return _Hit(0 if covers_start and covers_end else 2, weight=weight)


def _match_endpoint(name: str, term: str) -> _Hit | None:
    """Match with or without method, scheme, host and query, and concrete path segments."""
    method, path = name.split(" ", 1)
    whole = re.fullmatch(r"(?:([A-Za-z]+) )?(?:[A-Za-z]+://[^/ ]+)?(/[^ ]*)", term)
    if whole:
        return _match_path(method, _segments(path), (whole[1] or "").upper(), whole[2])
    if " " not in term:
        return _match_part(term, name)
    # A log line: look for the path among its words.
    for found in re.finditer(r"(?:\b([A-Z]+) \"?)?(?:[A-Za-z]+://[^/\s]+)?(/[^\s\"',;)\]]+)", term):
        written_method = found[1] if (found[1] or "").lower() in HTTP_METHODS else ""
        hit = _match_path(method, _segments(path), written_method or "", found[2])
        if hit is not None and hit.rank != 1:
            return _Hit(2, weight=hit.weight)
    return None


def _match_path(method: str, template: list[str], wanted_method: str, path: str) -> _Hit | None:
    """Compare path segments; ``{id}`` in the template stands for any one segment."""
    if wanted_method and wanted_method != method:
        return None
    wanted = _segments(re.split(r"[?#]", path)[0])

    def same(stored: list[str], given: list[str]) -> bool:
        return all(a == b or re.fullmatch(r"\{[^{}]*\}", a) for a, b in zip(stored, given))

    literal = sum(a == b for a, b in zip(template, wanted))
    if len(template) == len(wanted) and same(template, wanted):
        return _Hit(0, weight=literal)
    if wanted and len(template) > len(wanted) and same(template, wanted):
        return _Hit(1, weight=literal)
    if 2 <= len(template) < len(wanted):        # the server adds a prefix such as /api
        tail = wanted[-len(template):]
        literal = sum(a == b for a, b in zip(template, tail))
        if literal and same(template, tail):
            return _Hit(2, weight=literal)
    return None


def _match_file_path(conn: sqlite3.Connection, nodes: dict[int, sqlite3.Row],
                     term: str) -> dict[int, _Hit]:
    """Services and CODEOWNERS patterns for a file path, absolute or relative to a root."""
    path = term.replace("\\", "/")
    if "/" not in path or "://" in path:
        return {}
    roots = conn.execute("SELECT root_id, path FROM root ORDER BY LENGTH(path) DESC").fetchall()
    root_id = None
    for spelled in store.spellings(path) if re.match(r"/|[A-Za-z]:/", path) else [path]:
        for root in roots:
            relative = store.relative_under(spelled, root["path"])
            if relative not in (None, "."):
                root_id, path = root["root_id"], relative
                break
        if root_id is not None:
            break
    if root_id is None and (path.startswith("/") or " " in path):
        return {}                       # an endpoint, a log line or a file outside every root
    path = path.removeprefix("./").rstrip("/")
    hits: dict[int, _Hit] = {}
    parts = path.split("/")
    in_folder = len(parts) >= 2 and parts[0] in SERVICE_FOLDERS
    for row in conn.execute(
        "SELECT src, root_id, path, detector FROM map_edge"
        " WHERE detector IN ('folder_name', 'named_folder', 'root_name')"
    ):
        same_root = root_id is None or row["root_id"] == root_id
        if row["detector"] == "folder_name" and in_folder and same_root:
            if row["path"].split("/")[:2] == parts[:2]:
                hits[row["src"]] = _Hit(0)
        elif row["detector"] == "named_folder" and same_root:
            if nodes[row["src"]]["norm"] in map(canonical, parts):
                hits[row["src"]] = _Hit(0)
        elif row["detector"] == "root_name" and row["root_id"] == root_id:
            hits[row["src"]] = _Hit(0)
    for node_id, node in nodes.items():
        if node["type"] != "path":
            continue
        pattern_root, base, pattern = node["norm"].split(":", 2)
        inside = path.removeprefix(base + "/") if base else path
        applies = root_id is None or int(pattern_root) == root_id
        if applies and (not base or inside != path) and _covers(pattern, inside):
            hits[node_id] = _Hit(2, weight=len(pattern))
    return hits


def _follow_service_names(conn: sqlite3.Connection, nodes: dict[int, sqlite3.Row],
                          hits: dict[int, _Hit]) -> None:
    """Add the declared names of an exactly matched service folder, and the reverse."""
    exact = {node_id for node_id, hit in hits.items()
             if hit.rank == 0 and nodes[node_id]["type"] == "service"}
    for row in conn.execute(
        "SELECT src, dst, relation FROM map_edge"
        " WHERE relation IN ('packaged_as', 'holds_spec_of') ORDER BY edge_id"
    ):
        for known, other in ((row["src"], row["dst"]), (row["dst"], row["src"])):
            if known in exact and other not in exact:
                hits[other] = _Hit(0, via=row["relation"])


def _describe(conn: sqlite3.Connection, nodes: dict[int, sqlite3.Row], node_id: int,
              hit: _Hit) -> dict:
    """One lookup result with its cited edges and the bodies that mention it."""
    edges = []
    for row in conn.execute(
        "SELECT e.*, r.label FROM map_edge e JOIN root r ON r.root_id = e.root_id"
        " WHERE e.src = ? OR e.dst = ? ORDER BY e.edge_id", (node_id, node_id),
    ):
        is_source = row["src"] == node_id
        other = nodes[row["dst"] if is_source else row["src"]]
        edges.append({
            "relation": row["relation"], "direction": "out" if is_source else "in",
            "node_id": other["node_id"], "type": other["type"], "name": other["name"],
            "root_id": row["root_id"], "root": row["label"], "path": row["path"],
            "line": row["line"],
        })
    bodies = [row["body_hash"] for row in conn.execute(
        "SELECT DISTINCT m.body_hash, b.body_id FROM map_mention m"
        " JOIN body b ON b.body_hash = m.body_hash WHERE m.node_id = ? ORDER BY b.body_id",
        (node_id,),
    )]
    result = {
        "node_id": node_id, "type": nodes[node_id]["type"], "name": nodes[node_id]["name"],
        "match": _RANKS[hit.rank], "edges": edges, "bodies": bodies,
    }
    if hit.via:
        result["via"] = hit.via
    return result
