"""Inventory of the scanned roots: every entry ends in exactly one state.

Rules, applied to each directory entry in this order. The first match decides.

1.  Name is not valid Unicode ............ ``undecodable``.
2.  Symlink or junction .................. ``link_not_followed``.
3.  Directory:
    a. listed in ``DIRS_NOT_ENTERED``, or holding a ``pyvenv.cfg`` (a Python virtual
       environment under any name) ....... ``dir_not_entered``, "contents not counted".
    b. listed in ``HIDDEN_DIRS_ENTERED`` . entered.
    c. name starts with a dot, or the Windows hidden attribute is set
       ................................... ``hidden``, one entry, "contents not counted".
    d. cannot be listed .................. ``denied``, one entry.
    e. has no entries .................... ``empty``, one entry.
    f. anything else is entered. An entered directory with content has no row of its own;
       its content stands for it.
4.  Not a regular file (pipe, socket) .... ``unsupported_type``.
5.  File whose name starts with a dot, or with the Windows hidden attribute, unless listed
    in ``HIDDEN_FILES_READ`` ............. ``hidden``. The file is not opened, so secrets in
    files such as ``.env`` never reach the state directory.
6.  Generated file (``GENERATED_FILES``) . ``excluded_by_rule``.
7.  Kind is ``other``, which says only that the type is not known by its name:
    a. a name of ``SECRET_FILES`` or ``NOT_FOR_READING`` ... ``excluded_by_rule``; not opened.
    b. a name of ``BINARY_SUFFIXES`` ..... ``unsupported_type``; not opened.
    c. anything else is read, and its content decides (rules 8 to 13).
8.  Larger than the size cap ............. ``oversize``.
9.  Cannot be opened or read ............. ``denied``.
10. Size or mtime changed while reading .. ``changed_during_read``.
11. Zero bytes ........................... ``empty``.
12. NUL byte, UTF-16/32 or other bytes that are not UTF-8 ... ``undecodable``.
    For a file of kind ``other`` this is ``unsupported_type``: it is simply no text.
    a. Server configuration (``CONFIG_SUFFIXES``) or a file of kind ``other`` with a secret in a
       form that cannot be withheld, such as ``requirepass x`` ... ``excluded_by_rule``; nothing
       of it is stored.
    b. A file of kind ``other`` that nobody would read (``unfit_for_reading``): too many control
       characters, a mark of a generator in its first lines, packed or encoded text, a data dump
       ................................... ``excluded_by_rule``.
13. Otherwise ............................ ``captured``.

Values that look like secrets are replaced (``redact``) before anything of a captured file is
stored: its bytes, its text and its passages. ``item.sha256`` stays the hash of the file's own
bytes. The table ``scan_redaction`` records for each stored content how many values were
withheld. A state from before this rule, or from an older version of it, is rewritten by the
next scan, and the space the old text took in the database file is wiped (``_rewrite_old``).

A captured item of kind ``other`` is a text whose type no reader here knows, such as an interface
description or a diagram in a notation of its own. The fixed readers ignore it. It is found by text
search and handed to an assisted reader (``readings``). Its secrets are looked for in every notation.

Names are compared without regard to case. The kind (doc, source, code, other) follows from
the file name alone, so a hidden or oversize document still shows as ``doc``: that tells the
reader what kind of content is missing. Directories and links are always ``other``. The root
itself appears as ``.`` when it is empty or cannot be listed.

``build``, ``dist``, ``target`` and ``vendor`` are entered on purpose: they sometimes hold
real documentation, and a wrong exclusion is harder to notice than a redundant capture.
"""

from __future__ import annotations

import json
import os
import posixpath
import re
import sqlite3
import zlib
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterator

from kblayer import __version__, records, redact, split, store

DEFAULT_MAX_BYTES = 2 * 1024 * 1024

#: Names the decoding and splitting rules. Text stored under another version is rebuilt.
CANON_VERSION = f"utf8-1/{redact.RULES_VERSION}/{split.SPLIT_VERSION}"

REDACTION_SCHEMA = """
-- How many secret-looking values were withheld from each stored content. Every captured content
-- has a row, also with a count of 0; content without one was stored before values were withheld.
CREATE TABLE IF NOT EXISTS scan_redaction (
    sha256        TEXT PRIMARY KEY,     -- of the file's own bytes, as in item and blob
    rules_version TEXT NOT NULL,        -- redact.RULES_VERSION
    withheld      INTEGER NOT NULL,
    stored_sha256 TEXT NOT NULL,        -- of the bytes that blob holds
    read_as       TEXT NOT NULL         -- JSON list: the file types it was searched as
)
"""


def ensure_schema(conn: sqlite3.Connection) -> None:
    """Create this module's own table (one statement, so nothing is committed)."""
    conn.execute(REDACTION_SCHEMA)

# --------------------------------------------------------------------------- rules

DIRS_NOT_ENTERED = frozenset({
    ".git", ".hg", ".svn",
    "node_modules", "bower_components",
    "__pycache__", ".venv", "venv", ".tox", ".nox", "site-packages",
    ".mypy_cache", ".pytest_cache", ".ruff_cache",
    ".gradle", ".terraform", ".next", ".nuxt", ".cache",
})

#: Dot-directories that hold ownership files, workflows or service catalogues.
HIDDEN_DIRS_ENTERED = frozenset({".github", ".gitlab", ".backstage"})

#: Dot-files that describe the system.
HIDDEN_FILES_READ = frozenset({".gitlab-ci.yml"})

#: Generated files whose type would otherwise be captured.
GENERATED_FILES = re.compile(
    r"package-lock\.json|npm-shrinkwrap\.json|pnpm-lock\.yaml|.+\.min\.js", re.IGNORECASE
)

#: Files that hold keys, certificates or credentials. They are not opened.
SECRET_FILES = re.compile(
    r".+\.(?:pem|key|crt|cer|der|csr|p12|pfx|p8|jks|keystore|truststore|kdbx?|ppk|gpg|pgp|asc|ovpn|kubeconfig|htpasswd"
    r"|pgpass|netrc|secrets?|credentials?|vault|tfstate|tfstate\.backup)"
    r"|id_(?:rsa|dsa|ecdsa|ed25519)(?:\.pub)?|htpasswd|kubeconfig|passwd|shadow|secrets?|credentials?|_netrc", re.IGNORECASE)
#: Files of unknown type that tools write or that say nothing about a system.
NOT_FOR_READING: tuple[tuple[str, re.Pattern[str]], ...] = tuple((why, re.compile(names, re.IGNORECASE)) for why, names in (
    ("lock file or list of checksums", r".+\.(?:lock|lockb|lockfile|sum|resolved)|lockfile"),
    ("minified, bundled or generated file", r".+\.min\.\w+|.+\.(?:map|bundle|snap)|gradlew|mvnw"),
    ("log, dump or patch", r".+\.(?:log|out|dump|bak|orig|rej|diff|patch|ndjson|jsonl)"),
    ("drawing or style sheet", r".+\.(?:svg|css|scss|sass|less)"),
    ("licence or list of authors", r"(?:un)?licen[cs]e(?:[-.].*)?|copying(?:[-.].*)?|notice|patents|authors|contributors"),
))
#: Types that are never text.
BINARY_SUFFIXES = frozenset(
    ".png .jpg .jpeg .gif .ico .webp .bmp .tif .tiff .pdf .zip .gz .tgz .tar .bz2 .xz .zst .7z .rar .jar .war .ear .class .so "
    ".dll .exe .dylib .o .a .lib .pyc .pyo .whl .wasm .woff .woff2 .ttf .otf .eot .mp3 .mp4 .mov .avi .webm .wav .ogg .db "
    ".sqlite .sqlite3 .iso .dmg .img .pkl .npy .npz .parquet .avro .doc .docx .xls .xlsx .ppt .pptx .psd".split())

#: What a generator writes at the top of its output.
_GENERATED_MARK = re.compile(r"@generated\b|\b(?:code|file|auto-?|automatically|is|was)[ _-]?generated\b(?! (?:from|for) you)", re.IGNORECASE)
_ENCODED_RUN = re.compile(r"[A-Za-z0-9+/=]{60,}")
MAX_LINE_CHARS = 5_000
MIN_DUMP_LINES = 200


def unfit_for_reading(text: str) -> str:
    """Why a text of unknown type is no source to read, or ''. Decided by its content alone."""
    control = sum(1 for char in text if char < " " and char not in "\t\n\r\f" or "\x7f" <= char <= "\x9f" or char == "\ufffd")
    if control * 100 > len(text):
        return f"not text: {control} control characters"
    lines = [line for line in text.split("\n") if line.strip()]
    if any(_GENERATED_MARK.search(line[:300]) for line in lines[:5]):
        return "generated file: its first lines say so"
    if max(map(len, lines), default=0) > MAX_LINE_CHARS:
        return f"packed text: a line has more than {MAX_LINE_CHARS} characters"
    if sum(len(run) for run in _ENCODED_RUN.findall(text)) * 10 > len(text) * 3:
        return "encoded data"
    if len(lines) >= MIN_DUMP_LINES and _is_dump(lines):
        return f"data dump: {len(lines)} lines of one form"
    return ""


def _is_dump(lines: list[str]) -> bool:
    """Whether most lines are records of one form: equal but for words and numbers, or equal columns."""
    forms = Counter(re.sub(r"\d+", "9", re.sub(r"[^\W\d_]+", "a", line.strip()))[:60] for line in lines)
    if forms.most_common(1)[0][1] * 10 >= len(lines) * 8:
        return True
    return any(count >= 2 and number * 10 >= len(lines) * 9 for mark in ",;\t|"
               for count, number in Counter(line.count(mark) for line in lines).most_common(1))


DOC_SUFFIXES = frozenset({".md", ".markdown", ".txt", ".rst"})
#: Unit files, host inventories, web server and proxy configuration, and job descriptions. A file
#: of these types with a secret that ``redact`` cannot withhold is not captured (rule 12a).
CONFIG_SUFFIXES = frozenset(
    {".ini", ".cfg", ".cnf", ".conf", ".service", ".socket", ".timer", ".container", ".hcl", ".nomad", ".tfvars",
     ".bicepparam"})
CONFIG_NAMES = re.compile(
    r"caddyfile|hosts|inventory|.+\.(?:conf|cfg|ini|service|env|properties)\.(?:j2|jinja2?|tmpl|tpl|tftpl|template|erb)"
    # Tables are captured only when their name says that they list the parts of the estate.
    r"|(?:.*[-_.])?(?:services?|components?|applications?|apps|systems?|catalog(?:ue)?|registry|inventory|owners?"
    r"|ownership|teams|dependencies)(?:[-_.].*)?\.[ct]sv", re.IGNORECASE)
SOURCE_SUFFIXES = frozenset({".yaml", ".yml", ".json", ".toml", ".properties", ".env"}) | CONFIG_SUFFIXES
# Application formats (appformats.py): settings, call graphs and API descriptions.
SOURCE_SUFFIXES |= {".json5", ".jsonc", ".dot", ".gv", ".dsl", ".apib", ".tsp"}
#: Manifests that their extension does not already identify.
SOURCE_NAMES = re.compile(
    r"codeowners|requirements([-_.].+)?\.txt|go\.mod|pom\.xml|dockerfile(\..+)?|.+\.dockerfile"
    rf"|{CONFIG_NAMES.pattern}",
    re.IGNORECASE,
)
CODE_SUFFIXES = frozenset(
    ".bash .bat .c .cc .cjs .clj .cmd .cpp .cs .cxx .dart .erl .ex .exs .fs .go .gradle .graphql "
    ".groovy .h .hpp .java .jl .js .jsx .kt .kts .lua .m .mjs .mm .php .pl .proto .ps1 .psm1 .py "
    ".pyi .r .rb .rs .scala .sh .sql .svelte .swift .tf .ts .tsx .vb .vue .zsh".split()
)

UTF8_BOM = b"\xef\xbb\xbf"
WIDE_BOMS = (
    (b"\xff\xfe\x00\x00", "UTF-32"),
    (b"\x00\x00\xfe\xff", "UTF-32"),
    (b"\xff\xfe", "UTF-16"),
    (b"\xfe\xff", "UTF-16"),
)

NOT_COUNTED = "contents not counted"

#: A file modified this shortly before the previous scan is hashed again even if its size and
#: mtime look unchanged: a later edit could carry the same timestamp on a coarse clock.
RECENT_EDIT_NS = 2_000_000_000


def file_kind(name: str) -> str:
    """Classify a file by its name: 'doc', 'source', 'code' or 'other'."""
    suffix = os.path.splitext(name)[1].lower()
    if suffix in SOURCE_SUFFIXES or SOURCE_NAMES.fullmatch(name):
        return "source"
    if suffix in DOC_SUFFIXES:
        return "doc"
    if suffix in CODE_SUFFIXES:
        return "code"
    return "other"


# --------------------------------------------------------------------------- shapes

@dataclass(frozen=True)
class _Item:
    """One row of the coverage ledger, before it is written."""

    path: str
    state: str
    reason: str = ""
    kind: str = "other"
    sha256: str | None = None
    size: int | None = None
    mtime_ns: int | None = None


@dataclass(frozen=True)
class _Candidate:
    """A file that passed every name rule and must now be read."""

    path: str       # relative to the root
    os_path: str    # what to pass to the operating system
    kind: str


class _ChangedDuringRead(Exception):
    """The file was modified, replaced or removed while it was being read."""


# --------------------------------------------------------------------------- scan

def scan(
    conn: sqlite3.Connection, roots: list[Path], *, max_bytes: int = DEFAULT_MAX_BYTES
) -> dict:
    """Take inventory of ``roots``, capture readable text and return a summary.

    ``passages`` counts the passages of all distinct documents captured by this scan,
    whether new or already stored. ``reused`` counts captured files that did not have to be
    split. Everything is one transaction: a scan that fails leaves no partial record.
    """
    resolved = _check_roots(conn, roots)
    conn.execute("PRAGMA secure_delete = ON")
    try:
        ensure_schema(conn)
        rewritten = _rewrite_old(conn)
        summary = _run(conn, resolved, max_bytes)
        dropped = summary.pop("dropped_passages")
        if dropped:
            conn.execute("INSERT INTO passage_fts(passage_fts) VALUES ('rebuild')")
            for table in _tables_of(conn, "pairing_"):      # an index over rows that are gone
                conn.execute(f"DELETE FROM {table}")
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    if rewritten:
        summary["rewritten_without_secrets"] = rewritten
    if rewritten or dropped:
        summary["old_text_wiped"] = _wipe_free_space(conn)
    return summary


def _check_roots(conn: sqlite3.Connection, roots: list[Path]) -> list[str]:
    """Resolve and validate the roots before anything is written."""
    if not roots:
        raise ValueError("no root given")
    for root in roots:
        if not Path(root).is_dir():
            raise ValueError(f"root is not a directory: {root}")
    database = next(row[2] for row in conn.execute("PRAGMA database_list") if row[1] == "main")
    if database:  # '' for an in-memory database
        store.assert_outside_roots(Path(database).parent, roots)
    found: list[str] = []
    for root in sorted({store.posix(root) for root in roots}):
        if not any(store.same_file(root, other) for other in found):
            found.append(root)
    return found


def _run(conn: sqlite3.Connection, roots: list[str], max_bytes: int) -> dict:
    scan_id = conn.execute(
        "INSERT INTO scan(started_at, tool_version) VALUES (?, ?)", (store.utc_now(), __version__)
    ).lastrowid
    capture = _Capture(conn, max_bytes)
    by_state: Counter[str] = Counter()
    by_kind: Counter[str] = Counter()
    captured: set[str] = set()
    manifest: list[list[str]] = []

    for root in roots:
        root_id, label = _register_root(conn, root)
        previous = _PreviousScan(conn, root_id)
        items = []
        for found in _walk(_os_path(root)):
            item = capture.read(found, previous) if isinstance(found, _Candidate) else found
            items.append(item)
            by_state[item.state] += 1
            by_kind[item.kind] += 1
            manifest.append([label, item.path, item.state, item.sha256 or ""])
            if item.sha256:
                captured.add(item.sha256)
        _write_items(conn, scan_id, root_id, items)

    conn.execute(
        "UPDATE scan SET finished_at = ?, manifest_digest = ? WHERE scan_id = ?",
        (store.utc_now(), store.digest(sorted(manifest)), scan_id),
    )
    return {
        "scan_id": scan_id,
        "entries": len(manifest),
        "by_state": dict(by_state),
        "by_kind": dict(by_kind),
        "passages": sum(_passage_count(conn, sha) for sha in captured),
        "reused": capture.reused,
        "withheld": withheld(conn, scan_id)["values"],
        "dropped_passages": capture.dropped,
    }


def _register_root(conn: sqlite3.Connection, path: str) -> tuple[int, str]:
    """Return (root_id, label), adding the root if it is new. Labels are kept unique."""
    row = conn.execute("SELECT root_id, label FROM root WHERE path = ?", (path,)).fetchone()
    if row is not None:
        return row["root_id"], row["label"]
    known = conn.execute("SELECT root_id, path, label FROM root").fetchall()
    for row in known:       # the same folder, spelled differently
        if store.same_file(row["path"], path):
            return row["root_id"], row["label"]
    taken = {row["label"] for row in known}
    parts = path.rstrip("/").split("/")
    label = next(
        (name for name in (parts[-1], "/".join(parts[-2:])) if name and name not in taken), path
    )
    cursor = conn.execute("INSERT INTO root(path, label) VALUES (?, ?)", (path, label))
    return cursor.lastrowid, label


def _write_items(
    conn: sqlite3.Connection, scan_id: int, root_id: int, items: list[_Item]
) -> None:
    conn.executemany(
        "INSERT INTO item(scan_id, root_id, path, state, reason, kind, sha256, size, mtime_ns)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (scan_id, root_id, item.path, item.state, item.reason, item.kind,
             item.sha256, item.size, item.mtime_ns)
            for item in items
        ],
    )


def _passage_count(conn: sqlite3.Connection, sha: str) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM passage JOIN doc_text USING (doc_text_id)"
        " WHERE sha256 = ? AND canon_version = ?",
        (sha, CANON_VERSION),
    ).fetchone()[0]


# --------------------------------------------------------------------------- enumeration

def _os_path(path: str) -> str:
    """Path for system calls. On Windows the ``\\\\?\\`` form allows long and unusual names."""
    if os.name != "nt":
        return path
    native = path.replace("/", "\\")
    if native.startswith("\\\\"):
        return "\\\\?\\UNC\\" + native[2:]
    return "\\\\?\\" + native


def _printable(text: str) -> str:
    """Escape lone surrogates, which SQLite and UTF-8 cannot store."""
    return text.encode("utf-8", "backslashreplace").decode("utf-8")


def _error_text(error: OSError) -> str:
    """Short cause of an operating system error, without the local path."""
    return _printable(error.strerror or type(error).__name__)


def _walk(root: str) -> Iterator[_Item | _Candidate]:
    """Yield every entry under ``root`` in a fixed order, as a finished item or a candidate."""
    pending = [(root, "")]
    while pending:
        directory, relative = pending.pop()
        try:
            with os.scandir(directory) as listing:
                entries = sorted(listing, key=lambda entry: entry.name)
        except OSError as error:
            reason = f"directory cannot be listed: {_error_text(error)}; {NOT_COUNTED}"
            yield _Item(relative or ".", "denied", reason)
            continue
        if not entries:
            yield _Item(relative or ".", "empty", "directory with no entries")
        subdirectories = []
        for entry in entries:
            path = f"{relative}/{entry.name}" if relative else entry.name
            try:
                found = _classify(entry, path)
            except OSError as error:
                found = _Item(_printable(path), "denied", f"cannot be examined: {_error_text(error)}")
            if found is None:
                subdirectories.append((entry.path, path))
            else:
                yield found
        pending.extend(reversed(subdirectories))


def _classify(entry: os.DirEntry, path: str) -> _Item | _Candidate | None:
    """Apply rules 1 to 7. None means: a directory to enter."""
    if _printable(entry.name) != entry.name:
        return _Item(_printable(path), "undecodable", "name is not valid Unicode")
    if entry.is_symlink():
        return _Item(path, "link_not_followed", "symbolic link")
    if entry.is_junction():
        return _Item(path, "link_not_followed", "junction")
    if entry.is_dir(follow_symlinks=False):
        return _classify_directory(entry, path)

    status = entry.stat(follow_symlinks=False)
    kind = file_kind(entry.name)

    def not_read(state: str, reason: str) -> _Item:
        return _Item(path, state, reason, kind, size=status.st_size, mtime_ns=status.st_mtime_ns)

    if not entry.is_file(follow_symlinks=False):
        return not_read("unsupported_type", "not a regular file")
    hidden = _hidden_reason(entry)
    if hidden and entry.name.lower() not in HIDDEN_FILES_READ:
        return not_read("hidden", hidden)
    if GENERATED_FILES.fullmatch(entry.name):
        return not_read("excluded_by_rule", "generated file (lock file or minified script)")
    if kind == "other":
        if SECRET_FILES.fullmatch(entry.name):
            return not_read("excluded_by_rule", "its name says that it holds a key or credentials; not opened")
        for why, names in NOT_FOR_READING:
            if names.fullmatch(entry.name):
                return not_read("excluded_by_rule", why)
        if os.path.splitext(entry.name)[1].lower() in BINARY_SUFFIXES:
            return not_read("unsupported_type", _type_of(entry.name))
    return _Candidate(path, entry.path, kind)


def _type_of(name: str) -> str:
    suffix = os.path.splitext(name)[1].lower()
    return f"extension {suffix}" if suffix else "no extension"


def _classify_directory(entry: os.DirEntry, path: str) -> _Item | None:
    """Apply rules 3a to 3c. None means: enter it."""
    name = entry.name.lower()
    if name in DIRS_NOT_ENTERED:
        return _Item(path, "dir_not_entered", NOT_COUNTED)
    if os.path.exists(os.path.join(entry.path, "pyvenv.cfg")):
        return _Item(path, "dir_not_entered", f"Python virtual environment; {NOT_COUNTED}")
    if name in HIDDEN_DIRS_ENTERED:
        return None
    hidden = _hidden_reason(entry)
    if hidden:
        return _Item(path, "hidden", f"directory, {hidden}; {NOT_COUNTED}")
    return None


def _hidden_reason(entry: os.DirEntry) -> str:
    """Why an entry counts as hidden, or '' if it does not."""
    if entry.name.startswith("."):
        return "name starts with a dot"
    attributes = getattr(entry.stat(follow_symlinks=False), "st_file_attributes", 0)
    if attributes & 0x2:  # FILE_ATTRIBUTE_HIDDEN
        return "Windows hidden attribute"
    return ""


# --------------------------------------------------------------------------- capture

class _PreviousScan:
    """Captured items of the latest finished scan that covered a root."""

    def __init__(self, conn: sqlite3.Connection, root_id: int) -> None:
        self.items: dict[str, sqlite3.Row] = {}
        self.trusted_before_ns = 0
        latest = conn.execute(
            "SELECT scan_id, started_at FROM scan WHERE finished_at IS NOT NULL AND EXISTS ("
            " SELECT 1 FROM item WHERE item.scan_id = scan.scan_id AND item.root_id = ?)"
            " ORDER BY scan_id DESC LIMIT 1",
            (root_id,),
        ).fetchone()
        if latest is None:
            return
        started = datetime.fromisoformat(latest["started_at"])
        self.trusted_before_ns = int(started.timestamp()) * 1_000_000_000 - RECENT_EDIT_NS
        rows = conn.execute(
            "SELECT path, sha256, size, mtime_ns, reason FROM item"
            " WHERE scan_id = ? AND root_id = ? AND state = 'captured'",
            (latest["scan_id"], root_id),
        )
        self.items = {row["path"]: row for row in rows}

    def unchanged(self, path: str, status: os.stat_result) -> sqlite3.Row | None:
        """The earlier row if size and mtime show that the file was not edited since."""
        row = self.items.get(path)
        if row is None or (row["size"], row["mtime_ns"]) != (status.st_size, status.st_mtime_ns):
            return None
        return row if status.st_mtime_ns < self.trusted_before_ns else None


class _Capture:
    """Reads candidate files and stores their content (rules 8 to 13)."""

    def __init__(self, conn: sqlite3.Connection, max_bytes: int) -> None:
        self.conn = conn
        self.max_bytes = max_bytes
        self.reused = 0
        self.dropped = 0        # passages removed because a secret was found in them later

    def read(self, file: _Candidate, previous: _PreviousScan) -> _Item:
        """Bring one candidate to its final state."""
        try:
            status = os.stat(file.os_path, follow_symlinks=False)
        except FileNotFoundError:
            return _Item(file.path, "changed_during_read", "removed during the scan", file.kind)
        except OSError as error:
            return _Item(file.path, "denied", _error_text(error), file.kind)

        def result(state: str, reason: str, sha: str | None = None) -> _Item:
            return _Item(
                file.path, state, reason, file.kind, sha, status.st_size, status.st_mtime_ns
            )

        if status.st_size > self.max_bytes:
            return result("oversize", f"{status.st_size} bytes, limit {self.max_bytes}")
        earlier = previous.unchanged(file.path, status)
        if earlier is not None and self._has_passages(earlier["sha256"]):
            self.reused += 1
            return result("captured", earlier["reason"], earlier["sha256"])
        try:
            data = _read_bytes(file.os_path, status)
        except (_ChangedDuringRead, FileNotFoundError):
            return result("changed_during_read", "modified or removed while it was being read")
        except OSError as error:
            return result("denied", _error_text(error))
        if not data:
            return result("empty", "zero bytes")
        return self._store(file, data, result)

    def _store(self, file: _Candidate, data: bytes, result) -> _Item:
        """Decode, split and store content, unless the same bytes are already stored."""
        reason = "UTF-8 byte order mark removed" if data.startswith(UTF8_BOM) else ""
        sha = store.sha256_hex(data)
        if self._has_passages(sha):
            self.reused += 1
            self._search_again(sha, file)
            return result("captured", reason, sha)
        text, problem = _decode(data)
        name = file.path.rsplit("/", 1)[-1]
        if file.kind == "other":
            if problem:
                return result("unsupported_type", f"{_type_of(name)}, and not text: {problem}")
            unfit = unfit_for_reading(text) or _unwithheld_secret(text, file)
            if unfit:
                return result("excluded_by_rule", unfit)
        if problem:
            return result("undecodable", problem)
        if os.path.splitext(name)[1].lower() in CONFIG_SUFFIXES or CONFIG_NAMES.fullmatch(name):
            line = records.unreadable_secret(file.path, redact.redact(text, file.kind, file.path).text)
            if line is not None:
                return result("excluded_by_rule", f"line {line} may hold a secret that cannot be withheld")
        self.write(sha, len(data), text, file, bom=data.startswith(UTF8_BOM))
        return result("captured", reason, sha)

    def write(self, sha: str, size: int, text: str, file: _Candidate, *, bom: bool = False,
              withheld: int = 0, read_as: tuple[str, ...] = ()) -> None:
        """Store one content without its secrets. ``withheld`` were replaced in it before."""
        clean = redact.redact(text, file.kind, file.path)
        data = (UTF8_BOM if bom else b"") + clean.text.encode("utf-8")
        withheld += clean.count
        if withheld:
            store.put_withheld_blob(self.conn, sha, size, data)
        else:
            store.put_blob(self.conn, data)
        self.conn.execute(
            "INSERT OR REPLACE INTO scan_redaction VALUES (?, ?, ?, ?, ?)",
            (sha, redact.RULES_VERSION, withheld, store.sha256_hex(data),
             json.dumps(sorted({*read_as, _read_as(file)}))),
        )
        self._write_passages(sha, clean.text, file)

    def _search_again(self, sha: str, file: _Candidate) -> None:
        """Search stored content once more when the same bytes turn up as another type of file.

        ``API_KEY = abc`` is a value in ``x.env`` and an expression in ``x.py``.
        """
        row = self.conn.execute(
            "SELECT withheld, read_as FROM scan_redaction WHERE sha256 = ?", (sha,)).fetchone()
        read_as = tuple(json.loads(row["read_as"]))
        if _read_as(file) in read_as:
            return
        data = store.get_blob(self.conn, sha)
        size = self.conn.execute("SELECT size FROM blob WHERE sha256 = ?", (sha,)).fetchone()[0]
        text = data.removeprefix(UTF8_BOM).decode("utf-8")
        if redact.redact(text, file.kind, file.path).count:
            before = self.conn.execute(
                "SELECT DISTINCT p.body_hash FROM passage p JOIN doc_text d USING (doc_text_id)"
                " WHERE d.sha256 = ?", (sha,)).fetchall()
            self.write(sha, size, text, file, bom=data.startswith(UTF8_BOM),
                       withheld=row["withheld"], read_as=read_as)
            self._drop_unused([passage["body_hash"] for passage in before])
        else:
            self.conn.execute("UPDATE scan_redaction SET read_as = ? WHERE sha256 = ?",
                              (json.dumps(sorted({*read_as, _read_as(file)})), sha))

    def _drop_unused(self, hashes: list[str]) -> None:
        """Delete those passage bodies that no document holds any more, and what rests on them."""
        for body_hash in hashes:
            row = self.conn.execute(
                "SELECT body_id FROM body WHERE body_hash = ?"
                " AND body_hash NOT IN (SELECT body_hash FROM passage)", (body_hash,)).fetchone()
            if row is None:
                continue
            for table in ("map_mention", "atom", "atom_run", "sketch"):
                self.conn.execute(f"DELETE FROM {table} WHERE body_hash = ?", (body_hash,))
            self.conn.execute("DELETE FROM finding WHERE ? IN (left_hash, right_hash)", (body_hash,))
            self.conn.execute(
                "DELETE FROM link WHERE level = 'passage' AND ? IN (a_id, b_id)", (body_hash,))
            self.conn.execute("DELETE FROM passage_fts WHERE rowid = ?", (row["body_id"],))
            self.conn.execute("DELETE FROM body WHERE body_id = ?", (row["body_id"],))
            self.dropped += 1

    def _has_passages(self, sha: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM doc_text WHERE sha256 = ? AND canon_version = ?", (sha, CANON_VERSION)
        ).fetchone()
        return row is not None

    def _write_passages(self, sha: str, text: str, file: _Candidate) -> None:
        """Write the text and its passages, replacing those made under older rules."""
        self.conn.execute(
            "DELETE FROM passage WHERE doc_text_id IN"
            " (SELECT doc_text_id FROM doc_text WHERE sha256 = ?)",
            (sha,),
        )
        self.conn.execute("DELETE FROM doc_text WHERE sha256 = ?", (sha,))
        doc_text_id = self.conn.execute(
            "INSERT INTO doc_text(sha256, canon_version, text) VALUES (?, ?, ?)",
            (sha, CANON_VERSION, text),
        ).lastrowid
        rows = [
            (doc_text_id, order, span.start_char, span.end_char, span.start_line, span.end_line,
             span.kind, span.heading_path, store.put_body(self.conn, span.text))
            for order, span in enumerate(split.split(text, file.kind, file.path, redacted=True))
        ]
        self.conn.executemany(
            "INSERT INTO passage(doc_text_id, ord, start_char, end_char, start_line, end_line,"
            " kind, heading_path, body_hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            rows,
        )


def _unwithheld_secret(text: str, file: _Candidate) -> str:
    """The reason to leave out a file of unknown type that may hold a secret in a form ``redact`` does not know."""
    clean = redact.redact(text, file.kind, file.path).text
    head = next((line for line in clean.split("\n") if line.strip()), "")
    names = [file.path, "x.conf"]
    if len(re.findall(r"[,;\t|]", head)) >= 1:
        names.append("x.csv")
    for name in names:
        line = records.unreadable_secret(name, clean)
        if line is not None:
            return f"line {line} may hold a secret that cannot be withheld"
    return ""


def _read_as(file: _Candidate) -> str:
    """What decides how a file is searched for secrets: its kind and its extension or name."""
    name = file.path.rsplit("/", 1)[-1].lower()
    return f"{file.kind}:{os.path.splitext(name)[1] or name}"


def _read_bytes(path: str, before: os.stat_result) -> bytes:
    """Read a file once; raise ``_ChangedDuringRead`` if it did not hold still."""
    with open(path, "rb") as handle:
        data = handle.read(before.st_size + 1)
    after = os.stat(path, follow_symlinks=False)
    unchanged = (before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns)
    if not unchanged or len(data) != before.st_size:
        raise _ChangedDuringRead
    return data


def _decode(data: bytes) -> tuple[str, str]:
    """Return (text, '') or ('', reason). Line endings are kept."""
    for mark, encoding in WIDE_BOMS:
        if data.startswith(mark):
            return "", f"{encoding} byte order mark; only UTF-8 is read"
    nul = data.find(b"\x00")
    if nul >= 0:
        return "", f"NUL byte at offset {nul}; probably binary"
    try:
        return data.removeprefix(UTF8_BOM).decode("utf-8"), ""
    except UnicodeDecodeError as error:
        return "", f"not valid UTF-8 at offset {error.start}"


# --------------------------------------------------------------------------- withheld values

def withheld(conn: sqlite3.Connection, scan_id: int | None = None) -> dict:
    """How many secret-looking values were withheld from the files of a scan (default: latest).

    Returns ``{"values", "files", "not_searched", "by_file": [{"root", "path", "values"}]}``.
    ``not_searched`` counts captured files stored before values were withheld: their text may
    still hold secrets until the next scan.
    """
    scan_id = store.latest_scan_id(conn) if scan_id is None else scan_id
    exists = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'scan_redaction'").fetchone()
    captured = "FROM item i {} WHERE i.scan_id = ? AND i.state = 'captured'"
    if not exists:
        old = conn.execute("SELECT COUNT(*) " + captured.format(""), (scan_id,)).fetchone()[0]
        return {"values": 0, "files": 0, "not_searched": old, "by_file": []}
    joined = captured.format("LEFT JOIN scan_redaction s USING (sha256) JOIN root r USING (root_id)")
    old = conn.execute(f"SELECT COUNT(*) {joined} AND s.sha256 IS NULL", (scan_id,)).fetchone()[0]
    rows = conn.execute(
        f"SELECT r.label, i.path, s.withheld {joined} AND s.withheld > 0 ORDER BY r.label, i.path",
        (scan_id,)).fetchall()
    return {
        "values": sum(row["withheld"] for row in rows), "files": len(rows), "not_searched": old,
        "by_file": [{"root": row["label"], "path": row["path"], "values": row["withheld"]} for row in rows],
    }


def withheld_sentence(conn: sqlite3.Connection, scan_id: int | None = None) -> str:
    """One sentence for people and agents about what the stored text leaves out."""
    found = withheld(conn, scan_id)
    if found["not_searched"]:
        return (f"{found['not_searched']} files were stored by an older version that did not withhold "
                "secrets; scan again to rebuild them.")
    if not found["values"]:
        return "No value looked like a secret, so none was withheld."
    return (f"{found['values']} values that look like secrets were withheld from {found['files']} files "
            f"(shown as {redact.MARKER}) and are not compared.")


#: Tables whose rows are computed from stored text, children before parents.
_DERIVED = ("map_mention", "map_ambiguous", "map_edge", "map_node", "finding", "link", "atom",
            "atom_run", "sketch", "passage", "doc_text", "body", "passage_fts")


def _tables_of(conn: sqlite3.Connection, *prefixes: str) -> list[str]:
    """The tables that other modules keep for themselves, all of them computed from the text."""
    return [row["name"] for row in conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND sql NOT LIKE 'CREATE VIRTUAL%'")
        if row["name"].startswith(prefixes)]


def _rewrite_old(conn: sqlite3.Connection) -> int:
    """Rewrite content that was stored without the present rules; returns how much there was.

    The files of older scans may no longer exist, so their stored bytes are used. Everything
    computed from text is dropped as well: the later stages compute it again.
    """
    old = conn.execute(
        "SELECT sha256, size FROM blob WHERE sha256 NOT IN"
        " (SELECT sha256 FROM scan_redaction WHERE rules_version = ?)", (redact.RULES_VERSION,)
    ).fetchall()
    if not old:
        return 0
    own = _tables_of(conn, "sysmap_", "pairing_", "revisions_")
    for table in (*own, *_DERIVED):
        conn.execute(f"DELETE FROM {table}")
    capture = _Capture(conn, DEFAULT_MAX_BYTES)
    for blob in conn.execute("SELECT sha256, size FROM blob").fetchall():
        _rewrite_blob(conn, capture, blob["sha256"], blob["size"])
    conn.execute("INSERT INTO passage_fts(passage_fts) VALUES ('rebuild')")
    return len(old)


def _rewrite_blob(conn: sqlite3.Connection, capture: "_Capture", sha: str, size: int) -> None:
    """Store one content again under the present rules, as every type of file it was found as."""
    places = conn.execute(
        "SELECT path, kind FROM item WHERE sha256 = ? GROUP BY path, kind ORDER BY MIN(rowid)", (sha,)
    ).fetchall()
    row = conn.execute("SELECT withheld FROM scan_redaction WHERE sha256 = ?", (sha,)).fetchone()
    try:
        data = store.get_blob(conn, sha)
        text = data.removeprefix(UTF8_BOM).decode("utf-8")
    except (zlib.error, UnicodeDecodeError):
        places = []
    if not places:          # unreadable, or of no recorded file: keep no bytes that were not searched
        conn.execute("DELETE FROM scan_redaction WHERE sha256 = ?", (sha,))
        store.put_withheld_blob(conn, sha, size, b"")
        return
    files = [_Candidate(place["path"], "", place["kind"]) for place in places]
    capture.write(sha, size, text, files[0], bom=data.startswith(UTF8_BOM),
                  withheld=row["withheld"] if row else 0)
    for file in files[1:]:
        capture._search_again(sha, file)


def _wipe_free_space(conn: sqlite3.Connection) -> bool:
    """Rewrite the database file, so that text deleted from it cannot be found in its bytes."""
    try:
        conn.execute("VACUUM")
        busy = conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0]
    except sqlite3.OperationalError:    # another process is reading; the next VACUUM will do it
        return False
    return not busy


# --------------------------------------------------------------------------- lookup

def current_item(conn: sqlite3.Connection, root_id: int, rel_path: str) -> sqlite3.Row | None:
    """The item row for a root-relative path in the latest finished scan, or None."""
    return conn.execute(
        "SELECT * FROM item WHERE scan_id = ? AND root_id = ? AND path = ?",
        (store.latest_scan_id(conn), root_id, rel_path),
    ).fetchone()


def resolve_path(conn: sqlite3.Connection, path: str) -> tuple[int, str] | None:
    """Map an absolute or root-relative path to (root_id, relative path).

    The file need not exist or have been scanned. With nested roots the innermost one wins,
    unless only an outer one holds the path in the latest scan. A relative path is matched
    against the scanned items first, then (with several roots) against the working directory.
    A relative path that fits several roots equally well gives None rather than a guess.
    """
    if not path or "\x00" in path:
        return None
    if os.name == "nt":
        path = path.replace("\\", "/")
    roots = conn.execute("SELECT root_id, path FROM root ORDER BY length(path) DESC").fetchall()
    if os.path.isabs(path) or path.startswith("/"):
        return _locate(conn, roots, path)

    relative = posixpath.normpath(path)
    if not relative.startswith("../") and relative != "..":
        matches = _with_items(conn, [(root["root_id"], relative) for root in roots])
        if len(matches) == 1:
            return matches[0]
        if not matches and len(roots) == 1:
            return roots[0]["root_id"], relative
    return _locate(conn, roots, os.path.abspath(path))


def _locate(
    conn: sqlite3.Connection, roots: list[sqlite3.Row], path: str
) -> tuple[int, str] | None:
    """Find an absolute path under the roots, first with links resolved, then as written."""
    as_written = os.path.abspath(path).replace(os.sep, "/")
    try:
        forms = [store.posix(path), as_written]
    except (OSError, RuntimeError):
        forms = [as_written]
    for form in forms:
        inside = []
        for root in roots:
            relative = store.relative_under(form, root["path"])
            if relative is not None:
                inside.append((root["root_id"], relative))
        if inside:
            return (_with_items(conn, inside) or inside)[0]
    return None


def _with_items(
    conn: sqlite3.Connection, places: list[tuple[int, str]]
) -> list[tuple[int, str]]:
    """Those places that have an item in the latest scan, spelled as they were scanned."""
    paths = {row["root_id"]: row["path"] for row in conn.execute("SELECT root_id, path FROM root")}
    scan_id = store.latest_scan_id(conn)
    found = []
    for root_id, relative in places:
        known = recorded_path(conn, scan_id, root_id, paths[root_id], relative)
        if known is not None:
            found.append((root_id, known))
    return found


def recorded_path(conn: sqlite3.Connection, scan_id: int | None, root_id: int, root_path: str,
                  relative: str) -> str | None:
    """A path as the scan spelled it. Another letter case counts where the file system says so."""
    query = "SELECT path FROM item WHERE scan_id = ? AND root_id = ?"
    for collation in ("", " COLLATE NOCASE") if os.name == "nt" else ("",):
        row = conn.execute(f"{query} AND path = ?{collation}", (scan_id, root_id, relative)).fetchone()
        if row is not None:
            return row["path"]
    if os.name == "nt" or not store.ignores_case(root_path):
        return None
    key = store.name_key(root_path)
    wanted = key(relative)
    found = [row["path"] for row in conn.execute(query, (scan_id, root_id)) if key(row["path"]) == wanted]
    return found[0] if len(found) == 1 else None
