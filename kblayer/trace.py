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
"""

from __future__ import annotations

import json
import os
import sqlite3
from collections import Counter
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
    query_text = redact.redact(query_text, "code", "query.sh").text
    row: dict[str, Any] = {
        "session_id": session_id,
        "ts": store.utc_now(),
        "agent": agent,
        "surface": surface,
        "tool": tool,
        "query_hash": store.sha256_hex(query_text.encode("utf-8")) if query_text else "",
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


def summarize(trace_conn: sqlite3.Connection, session_id: str | None = None) -> dict:
    """Summarise what was served, for one session or (by default) for all of them.

    ``coverage_level`` is the lowest level found among the rows: a trace is only as
    complete as its least observed part. It is None when there are no rows.
    """
    query = "SELECT * FROM trace"
    parameters: tuple[str, ...] = ()
    if session_id is not None:
        query += " WHERE session_id = ?"
        parameters = (session_id,)
    rows = trace_conn.execute(query + " ORDER BY seq", parameters).fetchall()

    levels = Counter(row["coverage_level"] for row in rows)
    lowest = min(levels, key=_level_rank) if levels else None
    return {
        "session_id": session_id,
        "sessions": len({row["session_id"] for row in rows}),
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
