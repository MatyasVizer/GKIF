"""Shared storage contract for kblayer.

This module is the integration contract between all other modules: they exchange
data through these tables, not through each other's internals. It is owned by
the lead. Other modules must not edit it; a module that needs extra storage
creates its own tables (prefixed with the module name) in its own
``ensure_schema(conn)`` function and reports the addition.

Rules that every writer must keep:

* The state directory is never inside a scanned root (see ``assert_outside_roots``).
* Nothing here writes to a scanned root.
* Evidence binds to bytes: a blob is addressed by the SHA-256 of its raw bytes,
  a passage body by the SHA-256 of its exact UTF-8 text (``body_hash``).
* No floating-point numbers inside hashed records (``canonical_json`` rejects them).
"""

from __future__ import annotations

import functools
import hashlib
import json
import os
import re
import shlex
import sqlite3
import sys
import unicodedata
import zlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

SCHEMA_VERSION = "1"

#: Every enumerated entry ends in exactly one of these states.
ITEM_STATES = (
    "captured",             # bytes stored, text decoded, passages written
    "empty",                # zero bytes
    "unsupported_type",     # extension or content type not handled; reason says which
    "excluded_by_rule",     # matched an exclusion rule; reason names the rule
    "hidden",               # dot-file or hidden path, not captured
    "oversize",             # larger than the size cap
    "denied",               # could not be opened (permissions, lock)
    "undecodable",          # not valid UTF-8 text
    "link_not_followed",    # symlink or junction
    "changed_during_read",  # size or mtime changed between stat and read
    "dir_not_entered",      # a directory that was deliberately not entered (e.g. .git)
)

#: What an item is for the layer.
ITEM_KINDS = (
    "doc",     # prose: Markdown, text
    "source",  # machine-readable truth: YAML, JSON, TOML, OpenAPI, manifests, CODEOWNERS
    "code",    # program source, captured so error strings and identifiers can be found
    "other",   # everything else; captured only when its content is readable text (see ``scan.py``)
)

LINK_LEVELS = ("doc", "passage")
LINK_RELATIONS = ("exact_copy", "near_copy", "shares_values", "cites", "declared_source")
#: ``a_from_b`` means: a is derived from b.
LINK_DIRECTIONS = ("a_from_b", "b_from_a", "unknown")
LINK_BASES = ("declared", "inferred")

ORIGINS = ("declared_original", "declared_derived", "probably_derived", "unknown")

#: Verdicts in precedence order: the lowest index is the headline.
VERDICTS = (
    "NOT_SCANNED",
    "CHANGED_SINCE_SCAN",
    "STALE",
    "DIFFERS_FROM_SOURCE",
    "CONTESTED",
    "NEEDS_RECHECK",
    "UNVERIFIABLE",
    "VALUES_MATCH_SOURCE",
    "UNVERIFIED",
)

BASES = ("none", "checks", "person")

FINDING_TYPES = (
    "value_differs",   # a typed value here has a different value at the aligned place in its source
    "value_missing",   # a typed value here has no match anywhere in its source
    "values_match",    # every comparable value matched; detail_json holds the counts
    "contested",       # two passages with no known direction disagree on the same key
    "stale",           # matches an older captured version of its source, not the newest
    "unverifiable",    # declared derived, but no source was captured
)


def _in(values: Iterable[str]) -> str:
    return ", ".join(f"'{v}'" for v in values)


INDEX_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- A registered root: one repository or folder. Several roots form one estate.
CREATE TABLE IF NOT EXISTS root (
    root_id INTEGER PRIMARY KEY,
    path    TEXT NOT NULL UNIQUE,     -- absolute, resolved, POSIX separators
    label   TEXT NOT NULL             -- short name shown to agents (default: folder name)
);

CREATE TABLE IF NOT EXISTS scan (
    scan_id         INTEGER PRIMARY KEY,
    started_at      TEXT NOT NULL,
    finished_at     TEXT,
    manifest_digest TEXT,             -- digest over (root, path, state, sha256) of every item
    tool_version    TEXT NOT NULL
);

-- Raw bytes, stored once per distinct content. raw is zlib-compressed.
CREATE TABLE IF NOT EXISTS blob (
    sha256 TEXT PRIMARY KEY,
    size   INTEGER NOT NULL,
    raw    BLOB NOT NULL
);

-- The coverage ledger: one row per enumerated entry per scan.
CREATE TABLE IF NOT EXISTS item (
    scan_id  INTEGER NOT NULL REFERENCES scan(scan_id),
    root_id  INTEGER NOT NULL REFERENCES root(root_id),
    path     TEXT NOT NULL,           -- relative to the root, POSIX separators
    state    TEXT NOT NULL CHECK (state IN ({_in(ITEM_STATES)})),
    reason   TEXT NOT NULL DEFAULT '',
    kind     TEXT NOT NULL CHECK (kind IN ({_in(ITEM_KINDS)})),
    sha256   TEXT REFERENCES blob(sha256),   -- set only when state = 'captured'
    size     INTEGER,
    mtime_ns INTEGER,
    PRIMARY KEY (scan_id, root_id, path)
);
CREATE INDEX IF NOT EXISTS item_sha ON item(sha256);

-- Decoded text of a captured blob. canon_version names the decoding rules.
CREATE TABLE IF NOT EXISTS doc_text (
    doc_text_id   INTEGER PRIMARY KEY,
    sha256        TEXT NOT NULL REFERENCES blob(sha256),
    canon_version TEXT NOT NULL,
    text          TEXT NOT NULL,
    UNIQUE (sha256, canon_version)
);

-- Each distinct passage body, stored once. rowid doubles as the FTS rowid.
CREATE TABLE IF NOT EXISTS body (
    body_id   INTEGER PRIMARY KEY,
    body_hash TEXT NOT NULL UNIQUE,
    text      TEXT NOT NULL
);
CREATE VIRTUAL TABLE IF NOT EXISTS passage_fts USING fts5(text, tokenize = 'unicode61');

-- Passages tile the text of a document: no gap, no overlap, blanks included.
CREATE TABLE IF NOT EXISTS passage (
    passage_id   INTEGER PRIMARY KEY,
    doc_text_id  INTEGER NOT NULL REFERENCES doc_text(doc_text_id),
    ord          INTEGER NOT NULL,    -- 0-based position within the document
    start_char   INTEGER NOT NULL,
    end_char     INTEGER NOT NULL,    -- exclusive
    start_line   INTEGER NOT NULL,    -- 1-based
    end_line     INTEGER NOT NULL,    -- inclusive
    kind         TEXT NOT NULL,       -- heading, para, list, table, code, blank, frontmatter, data, block
    heading_path TEXT NOT NULL DEFAULT '',   -- e.g. "Payments > Timeouts"
    body_hash    TEXT NOT NULL REFERENCES body(body_hash),
    UNIQUE (doc_text_id, start_char)
);
CREATE INDEX IF NOT EXISTS passage_body ON passage(body_hash);

-- Typed values found in a passage body. start/end are offsets within the body text.
CREATE TABLE IF NOT EXISTS atom (
    atom_id           INTEGER PRIMARY KEY,
    body_hash         TEXT NOT NULL REFERENCES body(body_hash),
    type              TEXT NOT NULL,
    raw               TEXT NOT NULL,
    norm              TEXT NOT NULL,  -- canonical comparable form, always a string
    unit              TEXT NOT NULL DEFAULT '',
    start             INTEGER NOT NULL,
    end               INTEGER NOT NULL,
    extractor_version TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS atom_body ON atom(body_hash);
CREATE INDEX IF NOT EXISTS atom_norm ON atom(type, norm);

-- One row per (body, extractor version) that has been processed, including bodies with no atoms.
CREATE TABLE IF NOT EXISTS atom_run (
    body_hash         TEXT NOT NULL REFERENCES body(body_hash),
    extractor_version TEXT NOT NULL,
    count             INTEGER NOT NULL,
    PRIMARY KEY (body_hash, extractor_version)
);

-- Similarity sketch of a body: JSON list of the smallest shingle hashes.
CREATE TABLE IF NOT EXISTS sketch (
    body_hash TEXT PRIMARY KEY REFERENCES body(body_hash),
    hashes    TEXT NOT NULL
);

-- The system map: typed nodes and edges, each edge citing the file and line that created it.
CREATE TABLE IF NOT EXISTS map_node (
    node_id INTEGER PRIMARY KEY,
    type    TEXT NOT NULL,            -- service, endpoint, config_key, owner, repository, error_string, ...
    name    TEXT NOT NULL,            -- as written at first sight
    norm    TEXT NOT NULL,            -- canonical lookup form
    UNIQUE (type, norm)
);
CREATE TABLE IF NOT EXISTS map_edge (
    edge_id  INTEGER PRIMARY KEY,
    src      INTEGER NOT NULL REFERENCES map_node(node_id),
    dst      INTEGER NOT NULL REFERENCES map_node(node_id),
    relation TEXT NOT NULL,           -- exposes, depends_on, owned_by, configured_by, lives_in, emits, ...
    root_id  INTEGER NOT NULL REFERENCES root(root_id),
    path     TEXT NOT NULL,
    line     INTEGER NOT NULL,        -- 1-based; 0 when the fact comes from a path, not a line
    detector TEXT NOT NULL,
    UNIQUE (src, dst, relation, root_id, path, line)
);
-- Exact-name attachment of a passage body to a map node.
CREATE TABLE IF NOT EXISTS map_mention (
    node_id   INTEGER NOT NULL REFERENCES map_node(node_id),
    body_hash TEXT NOT NULL REFERENCES body(body_hash),
    start     INTEGER NOT NULL,
    end       INTEGER NOT NULL,
    PRIMARY KEY (node_id, body_hash, start)
);
-- Names that could not be attached to exactly one node. Listed, never guessed.
CREATE TABLE IF NOT EXISTS map_ambiguous (
    name       TEXT NOT NULL,
    candidates TEXT NOT NULL,         -- JSON list of node ids
    root_id    INTEGER NOT NULL,
    path       TEXT NOT NULL,
    line       INTEGER NOT NULL,
    PRIMARY KEY (name, root_id, path, line)
);

-- Lineage and similarity links. Inferred and declared links are separate rows and never merged.
-- a_id / b_id are blob sha256 for level 'doc' and body_hash for level 'passage'.
CREATE TABLE IF NOT EXISTS link (
    link_id       INTEGER PRIMARY KEY,
    level         TEXT NOT NULL CHECK (level IN ({_in(LINK_LEVELS)})),
    a_id          TEXT NOT NULL,
    b_id          TEXT NOT NULL,
    relation      TEXT NOT NULL CHECK (relation IN ({_in(LINK_RELATIONS)})),
    direction     TEXT NOT NULL CHECK (direction IN ({_in(LINK_DIRECTIONS)})),
    basis         TEXT NOT NULL CHECK (basis IN ({_in(LINK_BASES)})),
    score_milli   INTEGER NOT NULL DEFAULT 0,   -- score x 1000, integer so records stay float-free
    detector      TEXT NOT NULL,
    evidence_json TEXT NOT NULL DEFAULT '{{}}',
    UNIQUE (level, a_id, b_id, relation, detector)
);
CREATE INDEX IF NOT EXISTS link_a ON link(level, a_id);
CREATE INDEX IF NOT EXISTS link_b ON link(level, b_id);

-- Owner declarations of origin. An original is declared, never inferred.
CREATE TABLE IF NOT EXISTS declaration (
    decl_id     INTEGER PRIMARY KEY,
    root_id     INTEGER REFERENCES root(root_id),   -- NULL = every root
    pattern     TEXT NOT NULL,                      -- glob on the root-relative path
    origin      TEXT NOT NULL CHECK (origin IN ('declared_original', 'declared_derived')),
    source_glob TEXT NOT NULL DEFAULT '',           -- for declared_derived: where its sources live
    declared_by TEXT NOT NULL,                      -- 'rules_file', 'front_matter', 'command'
    declared_at TEXT NOT NULL
);

-- Findings produced by detectors. finding_id is a digest, so a finding keeps its identity
-- while both texts are unchanged.
CREATE TABLE IF NOT EXISTS finding (
    finding_id  TEXT PRIMARY KEY,
    type        TEXT NOT NULL CHECK (type IN ({_in(FINDING_TYPES)})),
    left_hash   TEXT NOT NULL,        -- body_hash of the passage the finding is about
    right_hash  TEXT NOT NULL DEFAULT '',   -- body_hash of the other side, '' if none
    detail_json TEXT NOT NULL,
    detector    TEXT NOT NULL,
    display     INTEGER NOT NULL DEFAULT 1,
    scan_id     INTEGER NOT NULL REFERENCES scan(scan_id)
);
CREATE INDEX IF NOT EXISTS finding_left ON finding(left_hash);
CREATE INDEX IF NOT EXISTS finding_right ON finding(right_hash);

-- Authoritative acts (scans, declarations, dismissals) in a hash chain.
CREATE TABLE IF NOT EXISTS event (
    seq         INTEGER PRIMARY KEY,
    kind        TEXT NOT NULL,
    payload     TEXT NOT NULL,        -- canonical JSON
    prev_hash   TEXT NOT NULL,
    hash        TEXT NOT NULL,
    recorded_at TEXT NOT NULL
);
"""

TRACE_SCHEMA = """
-- The exposure trace: what reached the agent. It records exposure and status served,
-- never what the answer relied on.
CREATE TABLE IF NOT EXISTS trace (
    seq            INTEGER PRIMARY KEY,
    session_id     TEXT NOT NULL,
    ts             TEXT NOT NULL,
    agent          TEXT NOT NULL,     -- 'claude-code', 'copilot-cli', 'cli', 'unknown'
    surface        TEXT NOT NULL,     -- 'mcp', 'hook', 'cli'
    tool           TEXT NOT NULL,     -- kb_find, Read, Grep, ...
    query_hash     TEXT NOT NULL DEFAULT '',
    query_text     TEXT NOT NULL DEFAULT '',   -- stored only when enabled
    paths_json     TEXT NOT NULL DEFAULT '[]',
    passages_json  TEXT NOT NULL DEFAULT '[]', -- body hashes served
    verdicts_json  TEXT NOT NULL DEFAULT '[]',
    scan_id        INTEGER,
    bytes_served   INTEGER NOT NULL DEFAULT 0,
    truncated      INTEGER NOT NULL DEFAULT 0,
    outcome        TEXT NOT NULL DEFAULT 'ok',
    coverage_level TEXT NOT NULL,     -- 'cli_only', 'mcp_only', 'mcp_and_file_hooks', 'mcp_file_and_shell_hooks'
    prev_hash      TEXT NOT NULL,
    hash           TEXT NOT NULL
);
"""

GENESIS_HASH = "0" * 64


# --------------------------------------------------------------------------- helpers

def sha256_hex(data: bytes) -> str:
    """SHA-256 of raw bytes, lower-case hex."""
    return hashlib.sha256(data).hexdigest()


def body_hash(text: str) -> str:
    """Identity of a passage body: SHA-256 of its exact UTF-8 text, no normalisation."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _reject_floats(value: Any) -> None:
    if isinstance(value, float):
        raise TypeError("floats are not allowed in hashed records; use strings or integers")
    if isinstance(value, dict):
        for item in value.values():
            _reject_floats(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _reject_floats(item)


def canonical_json(value: Any) -> str:
    """Deterministic JSON for hashing: sorted keys, compact, UTF-8, no floats."""
    _reject_floats(value)
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value: Any) -> str:
    """SHA-256 of the canonical JSON of a value."""
    return sha256_hex(canonical_json(value).encode("utf-8"))


def utc_now() -> str:
    """Current UTC time, second precision, ISO 8601 with a Z suffix."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def posix(path: Path | str) -> str:
    """Absolute resolved path with forward slashes."""
    return Path(path).resolve().as_posix()


# --------------------------------------------------------------------------- systems differ

@functools.lru_cache(maxsize=None)
def ignores_case(folder: str) -> bool:
    """Does the file system of ``folder`` take a name in any letter case? Found out once per folder.

    Always true on Windows; on macOS it is the default. A name in the folder, or the folder's own
    name, is asked for with its case swapped: that it is found, but not listed, gives the answer.
    """
    if os.name == "nt":
        return True
    try:
        with os.scandir(folder) as listing:
            places = [(folder, sorted(entry.name for entry in listing))]
        parent = os.path.dirname(os.path.abspath(folder))
        places.append((parent, [os.path.basename(os.path.abspath(folder))]))
        for place, names in places:
            for name in names:
                if name.swapcase() != name:
                    return name.swapcase() not in os.listdir(place) and os.path.exists(
                        os.path.join(place, name.swapcase()))
    except OSError:
        pass
    return False


def name_key(root: str) -> Callable[[str], str]:
    """What two spellings of one name below ``root`` have in common."""
    if os.name == "nt":
        return str.casefold
    if ignores_case(root):      # such a system also takes composed and decomposed letters as one
        return lambda name: unicodedata.normalize("NFC", name).casefold()
    return str


def relative_under(path: str, root: str) -> str | None:
    """The part of an absolute path below ``root`` ('.' for the root), or None if it lies outside.

    Both are written with forward slashes.
    """
    key = name_key(root)
    base, parts = root.rstrip("/").split("/"), path.split("/")
    if len(parts) < len(base) or any(key(a) != key(b) for a, b in zip(parts, base)):
        return None
    return "/".join(parts[len(base):]) or "."


def same_file(first: Path | str, second: Path | str) -> bool:
    """Do two existing paths lead to one file or folder? Sees through case, links and letter forms."""
    try:
        return os.path.samefile(first, second)
    except (OSError, ValueError):
        return False


def is_within(path: Path, folder: Path) -> bool:
    """Is the resolved ``path`` the resolved ``folder`` or below it, however either is spelled?"""
    return any(part == folder or same_file(part, folder) for part in (path, *path.parents))


def quoted(text: str) -> str:
    """``text`` as one word of a command that a person pastes into the shell of this system."""
    if os.name != "nt" and re.search(r'["$`\\!]', text):
        return shlex.quote(text)
    return f'"{text}"'


def command() -> str:
    """How this program is started on this machine, for commands that a person copies.

    Windows has the launcher ``py``; elsewhere the interpreter that is running is named.
    """
    main = posix(Path(__file__).resolve().parent / "__main__.py")
    if os.name == "nt":
        return f'py -{sys.version_info[0]}.{sys.version_info[1]} "{main}"'
    return f"{quoted(sys.executable)} {quoted(main)}"


def private_dir(path: Path) -> None:
    """``mkdir -p``; a folder made here is for its owner alone. Windows keeps its own rules."""
    if os.name == "nt":
        path.mkdir(parents=True, exist_ok=True)
        return
    for folder in reversed([p for p in (path, *path.parents) if not p.exists()]):
        folder.mkdir(mode=0o700, exist_ok=True)


def _private_database(path: Path) -> None:
    """A database holds copies of documents: owner only. SQLite gives its side files the same mode."""
    private_dir(path.parent)
    if os.name == "nt":
        return
    try:
        if not path.exists():
            if not any(path.parent.iterdir()):      # a folder that holds nothing else is ours
                path.parent.chmod(0o700)
            os.close(os.open(path, os.O_WRONLY | os.O_CREAT, 0o600))
        path.chmod(0o600)
    except OSError:
        pass        # a file system without modes, or a file of another owner


def spellings(path: str) -> list[str]:
    """An absolute path as given and, where that differs, with its links resolved. Network paths are not touched."""
    if path.startswith("//"):
        return [path]
    try:
        resolved = posix(path)
    except (OSError, ValueError, RuntimeError):
        return [path]
    return [path] if resolved == path else [path, resolved]


def assert_outside_roots(state_dir: Path | str, roots: Iterable[Path | str]) -> None:
    """Refuse a state directory that lies inside (or equals) any scanned root."""
    state = Path(state_dir).resolve()
    for root in roots:
        resolved = Path(root).resolve()
        if is_within(state, resolved):
            raise ValueError(f"state directory {state} is inside scanned root {resolved}")


def _connect(path: Path) -> sqlite3.Connection:
    _private_database(path)
    conn = sqlite3.connect(str(path), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    # Do not wait for the disk at every commit: with a write-ahead log the file stays consistent, a crash of the
    # program loses nothing, and a power cut can lose the newest rows. Waiting took a second per answer on a hard disk.
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def open_index(state_dir: Path | str) -> sqlite3.Connection:
    """Open (creating if needed) ``index.sqlite`` in the state directory.

    The caller owns the connection and must close it (Windows keeps files locked
    while a connection is open).
    """
    conn = _connect(Path(state_dir) / "index.sqlite")
    conn.executescript(INDEX_SCHEMA)
    conn.execute(
        "INSERT OR IGNORE INTO meta(key, value) VALUES ('schema_version', ?)", (SCHEMA_VERSION,)
    )
    conn.commit()
    return conn


def open_trace(state_dir: Path | str) -> sqlite3.Connection:
    """Open (creating if needed) ``trace.sqlite`` in the state directory."""
    conn = _connect(Path(state_dir) / "trace.sqlite")
    # Every hook call opens and closes this file; moving the log into it at each close would wait for the disk again.
    conn.setconfig(sqlite3.SQLITE_DBCONFIG_NO_CKPT_ON_CLOSE, True)
    conn.executescript(TRACE_SCHEMA)
    conn.commit()
    return conn


def put_blob(conn: sqlite3.Connection, data: bytes) -> str:
    """Store raw bytes once and return their SHA-256."""
    sha = sha256_hex(data)
    conn.execute(
        "INSERT OR IGNORE INTO blob(sha256, size, raw) VALUES (?, ?, ?)",
        (sha, len(data), zlib.compress(data)),
    )
    return sha


def put_withheld_blob(conn: sqlite3.Connection, sha: str, size: int, data: bytes) -> None:
    """Store ``data`` under the SHA-256 and size of a file whose own bytes must not be kept.

    Used when secrets were replaced: ``data`` is the file with the replacements, so it does not
    hash to its key. ``scan_redaction.stored_sha256`` holds the hash of what is stored.
    """
    conn.execute(
        "INSERT INTO blob(sha256, size, raw) VALUES (?, ?, ?)"
        " ON CONFLICT(sha256) DO UPDATE SET size = excluded.size, raw = excluded.raw",
        (sha, size, zlib.compress(data)),
    )


def get_blob(conn: sqlite3.Connection, sha: str) -> bytes:
    """Return the stored bytes of a blob. Raises KeyError if absent.

    They are the file's own bytes unless secrets were replaced (``put_withheld_blob``).
    """
    row = conn.execute("SELECT raw FROM blob WHERE sha256 = ?", (sha,)).fetchone()
    if row is None:
        raise KeyError(sha)
    return zlib.decompress(row["raw"])


def put_body(conn: sqlite3.Connection, text: str) -> str:
    """Store a passage body once (and index it for text search); return its body_hash."""
    bh = body_hash(text)
    cur = conn.execute("INSERT OR IGNORE INTO body(body_hash, text) VALUES (?, ?)", (bh, text))
    if cur.rowcount:
        conn.execute("INSERT INTO passage_fts(rowid, text) VALUES (?, ?)", (cur.lastrowid, text))
    return bh


def get_body(conn: sqlite3.Connection, bh: str) -> str | None:
    """Return the text of a stored body, or None if this text was never scanned."""
    row = conn.execute("SELECT text FROM body WHERE body_hash = ?", (bh,)).fetchone()
    return None if row is None else row["text"]


def latest_scan_id(conn: sqlite3.Connection) -> int | None:
    """The most recent finished scan, or None."""
    row = conn.execute(
        "SELECT scan_id FROM scan WHERE finished_at IS NOT NULL ORDER BY scan_id DESC LIMIT 1"
    ).fetchone()
    return None if row is None else row["scan_id"]


def append_event(conn: sqlite3.Connection, kind: str, payload: dict) -> str:
    """Append an authoritative event to the hash chain and return its hash."""
    last = conn.execute("SELECT hash FROM event ORDER BY seq DESC LIMIT 1").fetchone()
    prev = GENESIS_HASH if last is None else last["hash"]
    body = canonical_json(payload)
    recorded_at = utc_now()
    this = sha256_hex(f"{prev}\n{kind}\n{body}\n{recorded_at}".encode("utf-8"))
    conn.execute(
        "INSERT INTO event(kind, payload, prev_hash, hash, recorded_at) VALUES (?, ?, ?, ?, ?)",
        (kind, body, prev, this, recorded_at),
    )
    return this


def verify_event_chain(conn: sqlite3.Connection) -> tuple[bool, int, int | None]:
    """Recompute the event chain. Returns (ok, events_checked, first_bad_seq)."""
    prev = GENESIS_HASH
    checked = 0
    for row in conn.execute(
        "SELECT seq, kind, payload, prev_hash, hash, recorded_at FROM event ORDER BY seq"
    ):
        expected = sha256_hex(
            f"{prev}\n{row['kind']}\n{row['payload']}\n{row['recorded_at']}".encode("utf-8")
        )
        if row["prev_hash"] != prev or row["hash"] != expected:
            return False, checked, row["seq"]
        prev = row["hash"]
        checked += 1
    return True, checked, None
