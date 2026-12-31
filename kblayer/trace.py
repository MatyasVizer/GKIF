"""The exposure trace: a hash-chained log of what reached an agent.

A row says what was *served* (paths, passages, verdicts, bytes) and by which surface.
It never says what an answer relied on by itself; an agent states that with ``kb_conclude``,
and what it states is kept beside the row of that call. Each row names the coverage level that was
active, because every level has blind spots (``COVERAGE_LIMITS``).

The rows live in the ``trace`` table created by ``store.open_trace``. Each row's hash
covers its sequence number, the previous row's hash and all of the row's content, so an
altered row, a row removed from the middle, and a row inserted out of order are all
detected. Removing the *newest* rows leaves a shorter chain that is still consistent;
detecting that needs a copy of a later hash kept somewhere else.

The content of a conclusion is in ``trace_conclusion``, under the ``seq`` of its row. The row
holds the digest of that content (``conclusion_sha``, part of the row's hash only when set, so
that older traces verify unchanged), and ``verify_chain`` compares the two.

One investigation is one session. The MCP server has an id of its own, and the hooks and the
command line carry the id of the agent's session. Before a ``kb_`` call, the hook writes a row
with the surface ``link``: the agent's session id, the tool and the hash of what is asked. The
first server row after it with the same tool and hash joins that server's id to the agent's
session. Nothing else is stored; the joining is worked out from the chained rows when they are
read. It is not made when two agent sessions wait for the same call at once, or after
``LINK_MINUTES``. A ``link`` row is no call: no summary or report counts it.
"""

from __future__ import annotations

import json
import os
import sqlite3
from collections import Counter
from datetime import datetime, timedelta
from typing import Any, Iterable

from kblayer import redact, store

#: Coverage levels from the one that sees least to the one that sees most.
COVERAGE_LEVELS = ("cli_only", "mcp_only", "mcp_and_file_hooks", "mcp_file_and_shell_hooks")

#: What a trace at each level cannot see.
COVERAGE_LIMITS = {
    "cli_only": "Only commands run through the kblayer command line are recorded.",
    "mcp_only": "File reads, searches and shell commands made outside the kb_ tools are not recorded.",
    "mcp_and_file_hooks": "Shell commands, and files inserted without a tool call, are not recorded.",
    "mcp_file_and_shell_hooks": "Paths hidden by pipes, scripts or encoded commands are not recorded.",
}

#: The surface of the row a hook writes before a ``kb_`` call.
LINK_SURFACE = "link"
#: How long such a row waits for the server's row, a permission question included.
LINK_MINUTES = 10

QUERIES_VARIABLE = "KBLAYER_TRACE_QUERIES"
CONCLUSION_COLUMN = "conclusion_sha"

#: The columns covered by a row's hash, in addition to ``seq`` and ``prev_hash``.
_CONTENT_COLUMNS = (
    "session_id", "ts", "agent", "surface", "tool", "query_hash", "query_text",
    "paths_json", "passages_json", "verdicts_json", "scan_id", "bytes_served",
    "truncated", "outcome", "coverage_level",
)


def record(
    trace_conn: sqlite3.Connection,
    *,
    session_id: str,
    agent: str,
    surface: str,
    tool: str,
    query_text: str = "",
    paths: Iterable[str] = (),
    passages: Iterable[str] = (),
    verdicts: Iterable[str] = (),
    scan_id: int | None = None,
    bytes_served: int = 0,
    truncated: bool = False,
    outcome: str = "ok",
    coverage_level: str,
    store_query: bool = False,
    conclusion: dict | None = None,
) -> int:
    """Append one row to the trace and return its sequence number.

    Commits, unless the caller already has a transaction open. The previous hash is read
    and the new row written under one write lock, because the server and hook processes
    may append to the same file at the same time.

    ``query_text`` itself is stored only when ``store_query`` is true. Its hash is always
    stored; a short query can be guessed from its hash, so the hash is not a secret. Values that
    look like secrets are replaced before either is made. The callers of this package pass
    ``queries_kept()``, so the text is kept unless the person opted out.

    ``conclusion`` is what a ``conclude`` call found; the caller has replaced its secrets.
    """
    query_text = _without_secrets(query_text)
    row: dict[str, Any] = {
        "session_id": session_id,
        "ts": store.utc_now(),
        "agent": agent,
        "surface": surface,
        "tool": tool,
        "query_hash": _hash_of(query_text),
        "query_text": query_text if store_query else "",
        "paths_json": _distinct_json(paths),
        "passages_json": _distinct_json(passages),
        "verdicts_json": _distinct_json(verdicts),
        "scan_id": scan_id,
        "bytes_served": bytes_served,
        "truncated": int(truncated),
        "outcome": outcome,
        "coverage_level": coverage_level,
    }
    owns_transaction = not trace_conn.in_transaction
    if owns_transaction:
        trace_conn.execute("BEGIN IMMEDIATE")
    try:
        content = None
        if conclusion is not None:
            ensure_schema(trace_conn)
            content = store.canonical_json(conclusion)
            row[CONCLUSION_COLUMN] = store.sha256_hex(content.encode("utf-8"))
        seq = _append(trace_conn, row)
        if content is not None:
            trace_conn.execute("INSERT INTO trace_conclusion(seq, content_json) VALUES (?, ?)", (seq, content))
    except BaseException:
        if owns_transaction:
            trace_conn.rollback()
        raise
    if owns_transaction:
        trace_conn.commit()
    return seq


def queries_kept() -> bool:
    """Whether the text of a call is stored. ``KBLAYER_TRACE_QUERIES=0`` keeps the hash only."""
    return os.environ.get(QUERIES_VARIABLE, "").strip() != "0"


def ensure_schema(trace_conn: sqlite3.Connection) -> None:
    """Add what conclusions need, to a new or an older trace. Does not commit."""
    trace_conn.execute(
        "CREATE TABLE IF NOT EXISTS trace_conclusion (seq INTEGER PRIMARY KEY, content_json TEXT NOT NULL)")
    if CONCLUSION_COLUMN not in {row[1] for row in trace_conn.execute("PRAGMA table_info(trace)")}:
        trace_conn.execute(f"ALTER TABLE trace ADD COLUMN {CONCLUSION_COLUMN} TEXT NOT NULL DEFAULT ''")


def conclusions(trace_conn: sqlite3.Connection) -> dict[int, dict]:
    """The stored conclusions by sequence number; one that cannot be read is left out."""
    found = {}
    for seq, content in _stored_conclusions(trace_conn).items():
        try:
            found[seq] = json.loads(content)
        except (TypeError, ValueError):
            continue
    return found


def verify_chain(trace_conn: sqlite3.Connection) -> tuple[bool, int, int | None]:
    """Recompute the chain and the digests of the conclusions. Returns (ok, rows_checked, first_bad_seq)."""
    stored = _stored_conclusions(trace_conn)
    previous_hash = store.GENESIS_HASH
    expected_seq = 1
    for row in trace_conn.execute("SELECT * FROM trace ORDER BY seq"):
        intact = (
            row["seq"] == expected_seq
            and row["prev_hash"] == previous_hash
            and row["hash"] == _stored_row_hash(row)
            and _conclusion_intact(row, stored.pop(row["seq"], None))
        )
        if not intact:
            return False, expected_seq - 1, row["seq"]
        previous_hash = row["hash"]
        expected_seq += 1
    if stored:      # a conclusion without its row
        return False, expected_seq - 1, min(stored)
    return True, expected_seq - 1, None


def row_query(name: str, arguments: dict) -> str:
    """The query text of the row of a ``kb_`` call: what the agent asked, as one string.

    The server records it and the hook computes it too, to join the two (see above).
    """
    asked = arguments.get("question" if name == "kb_conclude" else "query")
    plain = name == "kb_conclude" or (name == "kb_find" and "version" not in arguments)
    if plain and isinstance(asked, str):
        text = asked
    elif arguments:
        text = json.dumps(arguments, ensure_ascii=False, sort_keys=True)
    else:
        return ""
    return text.encode("utf-8", "replace").decode("utf-8")


def session_rows(trace_conn: sqlite3.Connection, session_id: str,
                 current: tuple[str, str] | None = None) -> tuple[str, list[sqlite3.Row], bool]:
    """The calls of the session that ``session_id`` belongs to, under either of its ids.

    Returns (the agent's session id where one is joined, else ``session_id``; the rows in order;
    whether any hook wrote into this session). ``current`` is the (tool, query text) of an MCP
    call that is being served and has no row yet, so that it is joined like the others.
    """
    joined = _links(trace_conn, session_id, current)
    session = joined[session_id][-1][1] if session_id in joined else session_id
    rows, hooked = [], False
    for row in trace_conn.execute("SELECT * FROM trace ORDER BY seq"):
        if row["surface"] == LINK_SURFACE:
            hooked = hooked or row["session_id"] == session
        elif _owner(row, joined) == session:
            rows.append(row)
            hooked = hooked or row["surface"] == "hook"
    return session, rows, hooked


def calls(trace_conn: sqlite3.Connection) -> list[tuple[str, sqlite3.Row]]:
    """Every call with the session it belongs to, in order."""
    joined = _links(trace_conn)
    return [(_owner(row, joined), row) for row in
            trace_conn.execute("SELECT * FROM trace WHERE surface <> ? ORDER BY seq", (LINK_SURFACE,))]


def summarize(trace_conn: sqlite3.Connection, session_id: str | None = None) -> dict:
    """Summarise what was served, for one session or (by default) for all of them.

    ``coverage_level`` is the lowest level found among the rows: a trace is only as
    complete as its least observed part. It is None when there are no rows.
    """
    if session_id is None:
        owned = calls(trace_conn)
        rows, sessions = [row for _, row in owned], len({owner for owner, _ in owned})
    else:
        rows = session_rows(trace_conn, session_id)[1]
        sessions = 1 if rows else 0

    levels = Counter(row["coverage_level"] for row in rows)
    lowest = min(levels, key=_level_rank) if levels else None
    return {
        "session_id": session_id,
        "sessions": sessions,
        "rows": len(rows),
        "first_at": rows[0]["ts"] if rows else None,
        "last_at": rows[-1]["ts"] if rows else None,
        "by_tool": _count(rows, "tool"),
        "by_surface": _count(rows, "surface"),
        "by_outcome": _count(rows, "outcome"),
        "paths": sorted(_served(rows, "paths_json")),
        "passages": sorted(_served(rows, "passages_json")),
        "verdicts": dict(sorted(_served(rows, "verdicts_json").items())),
        "bytes_served": sum(row["bytes_served"] for row in rows),
        "truncated": sum(row["truncated"] for row in rows),
        "coverage_level": lowest,
        "coverage_levels": dict(sorted(levels.items())),
        "not_recorded": COVERAGE_LIMITS.get(lowest, "") if lowest else "Nothing was recorded.",
    }


# --------------------------------------------------------------------------- internals

def _without_secrets(text: str) -> str:
    return redact.redact(text, "code", "query.sh").text


def _hash_of(text: str) -> str:
    return store.sha256_hex(text.encode("utf-8")) if text else ""


def _links(conn: sqlite3.Connection, session_id: str = "",
           current: tuple[str, str] | None = None) -> dict[str, list[tuple[int, str]]]:
    """For each server session that is joined: (seq of a joined row, agent session), in order."""
    rows = [tuple(row) for row in conn.execute(
        "SELECT seq, session_id, surface, tool, query_hash, ts FROM trace WHERE surface IN (?, 'mcp') ORDER BY seq",
        (LINK_SURFACE,))]
    if current is not None:
        tool, text = current
        rows.append((2 ** 62, session_id, "mcp", tool, _hash_of(_without_secrets(text)), store.utc_now()))
    waiting: dict[tuple[str, str], list[tuple[str, str]]] = {}
    joined: dict[str, list[tuple[int, str]]] = {}
    for seq, session, surface, tool, digest, ts in rows:
        if surface == LINK_SURFACE:
            waiting.setdefault((tool, digest), []).append((session, ts))
            continue
        pending = [one for one in waiting.get((tool, digest), []) if _still_waiting(one[1], ts)]
        hosts = {host for host, _ in pending}
        if len(hosts) == 1:
            joined.setdefault(session, []).append((seq, hosts.pop()))
            waiting[tool, digest] = pending[1:]
        else:       # none, or two sessions at once: then it is not known whose call this is
            waiting.pop((tool, digest), None)
    return joined


def _still_waiting(since: str, now: str) -> bool:
    try:
        return datetime.fromisoformat(now) - datetime.fromisoformat(since) <= timedelta(minutes=LINK_MINUTES)
    except (TypeError, ValueError):
        return False


def _owner(row: sqlite3.Row, joined: dict[str, list[tuple[int, str]]]) -> str:
    """The session a row belongs to. A server that outlives an agent's session is joined anew."""
    found = joined.get(row["session_id"])
    if not found:
        return row["session_id"]
    return next((host for seq, host in reversed(found) if seq <= row["seq"]), found[0][1])


def _append(conn: sqlite3.Connection, row: dict[str, Any]) -> int:
    """Link the row to the newest one and insert it. The caller holds the write lock."""
    last = conn.execute("SELECT seq, hash FROM trace ORDER BY seq DESC LIMIT 1").fetchone()
    seq = 1 if last is None else last["seq"] + 1
    prev_hash = store.GENESIS_HASH if last is None else last["hash"]
    linked = {"seq": seq, **row, "prev_hash": prev_hash}
    linked["hash"] = store.digest(linked)
    columns = ", ".join(linked)
    marks = ", ".join("?" for _ in linked)
    conn.execute(f"INSERT INTO trace({columns}) VALUES ({marks})", tuple(linked.values()))
    return seq


def _stored_row_hash(row: sqlite3.Row) -> str | None:
    """Recompute a stored row's hash; None if it holds a type that cannot be hashed."""
    content = {column: row[column] for column in ("seq", *_CONTENT_COLUMNS, "prev_hash")}
    if _digest_of(row) != "":
        content[CONCLUSION_COLUMN] = row[CONCLUSION_COLUMN]
    try:
        return store.digest(content)
    except TypeError:  # a float or a blob, which record() never writes
        return None


def _digest_of(row: sqlite3.Row) -> Any:
    """The row's conclusion digest; '' for a row without one and in a trace made before it existed."""
    return row[CONCLUSION_COLUMN] if CONCLUSION_COLUMN in row.keys() else ""


def _conclusion_intact(row: sqlite3.Row, content: Any) -> bool:
    digest = _digest_of(row)
    if content is None:
        return digest == ""
    return isinstance(content, str) and store.sha256_hex(content.encode("utf-8")) == digest


def _stored_conclusions(trace_conn: sqlite3.Connection) -> dict[int, Any]:
    if not trace_conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'trace_conclusion'").fetchone():
        return {}
    return {row[0]: row[1] for row in trace_conn.execute("SELECT seq, content_json FROM trace_conclusion")}


def _distinct_json(values: Iterable[str]) -> str:
    """JSON list of the values without repeats, in their original order."""
    return store.canonical_json(list(dict.fromkeys(values)))


def _count(rows: list[sqlite3.Row], column: str) -> dict[str, int]:
    return dict(sorted(Counter(row[column] for row in rows).items()))


def _served(rows: list[sqlite3.Row], column: str) -> Counter:
    """For each distinct value in a JSON list column, the number of rows that served it."""
    counts: Counter = Counter()
    for row in rows:
        counts.update(json.loads(row[column]))
    return counts


def _level_rank(level: str) -> int:
    """Position in COVERAGE_LEVELS; an unknown level counts as the lowest."""
    return COVERAGE_LEVELS.index(level) if level in COVERAGE_LEVELS else -1
