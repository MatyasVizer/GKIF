"""Claude Code hook adapter: a status note for the agent, and a summary for the person.

A completed file read, search or shell command gets a short note for the agent and a trace row.
When the agent has finished responding, the person at the keyboard gets a short summary.
Before a ``kb_`` call of this layer, one row is written that joins the server's session to the
agent's (``trace.py``); nothing is printed, so the call and its permission stay as they are.
``PreToolUse`` and the ``mcp__<server>__<tool>`` names were read on the hooks page on 2026-12-31.

Formats below were taken from the live documentation, not from memory. Read on 2026-12-22:

* https://code.claude.com/docs/en/settings           (file locations, precedence, reload in a session)
* https://code.claude.com/docs/en/mcp                (project ``.mcp.json`` format, approval)
* https://code.claude.com/docs/en/mcp-quickstart     (``.mcp.json`` is read at session start)
* https://code.claude.com/docs/en/permissions        (what runs before a folder is trusted)

Read (again) on 2026-12-23:

* https://code.claude.com/docs/en/hooks              (input, output, exit codes, matchers, events)
* https://code.claude.com/docs/en/tools-reference    (Bash and PowerShell tools, working folder)
* https://code.claude.com/docs/en/agent-sdk/typescript  (tool input and output types)

Confirmed there:

* Input on stdin is one JSON object with ``session_id``, ``cwd``, ``hook_event_name``,
  ``tool_name`` and ``tool_input``. ``PostToolUse`` adds ``tool_response``.
* ``tool_input``: Read has ``file_path``; Grep and Glob have ``pattern`` and an optional ``path``
  (Grep: file or directory, Glob: directory).
* Bash: the command is ``tool_input.command`` (with optional ``description``, ``timeout`` and
  ``run_in_background``); the output is ``tool_response`` with ``stdout``, ``stderr``,
  ``interrupted`` and ``isImage``. The PowerShell tool takes the same input. The page advises
  matching both, because on Windows without Git Bash there is no Bash tool.
* ``PostToolUse`` does not fire for a failed call; ``PostToolUseFailure`` does. This adapter does
  not handle that event, so a command that printed a file and then failed leaves no row.
* A matcher made only of letters, digits, ``_``, ``-``, spaces, ``,`` and ``|`` is a list of exact
  names separated by ``|`` or ``,``. ``Stop`` has no matcher.
* Output that adds context for the model:
  ``{"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "..."}}``.
  Exit code 0 with empty stdout means "nothing to report".
* Output for the person: the top-level field ``systemMessage``, "Warning message shown to the
  user", at most 10,000 characters. Every event accepts it, but some discard it.
* ``Stop`` fires when the main agent has finished responding, so once per turn and not after an
  interrupt. It accepts the common output fields and is not listed among the events that discard
  ``systemMessage``. ``additionalContext`` or ``decision`` on ``Stop`` would make the agent
  continue, so this adapter returns neither.
* ``SubagentStop`` fires when a subagent has finished. Its reads carry the parent's session id, so
  the summary at ``Stop`` includes them and the event is not used here.
* ``SessionEnd`` output is discarded, ``systemMessage`` included, so it cannot show a summary.
* On ``PostToolUse``, exit code 2 shows stderr to the model and any other non-zero code is a
  non-blocking error. This adapter always exits 0.
* Settings-file hooks also fire for subagent tool calls; the input then carries ``agent_id``.
* Matching hooks run in parallel, so two processes may handle the first two reads at once.

UNCONFIRMED: that ``systemMessage`` from ``Stop`` appears on screen in every client; read in the
documentation, not seen in a live session.
UNCONFIRMED: the exact ``tool_response`` of Read, Grep and Glob inside a hook. The hooks page says
only that it "depends on the tool". ``filenames`` and ``mode`` come from the Agent SDK's types.
Without ``filenames`` the path is unknown; without ``mode`` a Grep counts as showing names only.
UNCONFIRMED: ``tool_response`` of the PowerShell tool; ``backgroundTaskId`` is assumed as for Bash.
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path
from typing import Any, Callable

from kblayer import coverage, store

FILE_TOOLS = ("Read", "Grep", "Glob")
#: How the host names this layer's MCP tools.
OWN_TOOLS = "mcp__kblayer__"
#: Shell tools and the dialect in which their commands are written.
SHELL_TOOLS = {"Bash": "bash", "PowerShell": "powershell"}
FILE_LEVEL = "mcp_and_file_hooks"
SHELL_LEVEL = "mcp_file_and_shell_hooks"
AGENT = "claude-code"
#: The note contract's cap, in characters.
MAX_NOTE_CHARS = 2000
#: How many search result paths one trace row lists.
MAX_TRACE_PATHS = 50
#: How many files of one shell command are looked up for notes; the rest are only traced.
MAX_SHELL_NOTES = 10
#: A read must not wait long for a database that a scan is writing.
BUSY_TIMEOUT_MS = 2000

HOOK_TABLES = """
-- One row per agent context that has received its first note. The primary key makes the claim
-- atomic, because Claude Code runs hooks for parallel tool calls at the same time.
CREATE TABLE IF NOT EXISTS hooks_first_note (
    session_id TEXT NOT NULL,
    agent_id   TEXT NOT NULL,   -- '' for the main conversation
    claimed_at TEXT NOT NULL,
    PRIMARY KEY (session_id, agent_id)
);
-- The last summary shown to the person per session, so that an unchanged one is not repeated.
CREATE TABLE IF NOT EXISTS hooks_summary (
    session_id TEXT PRIMARY KEY,
    digest     TEXT NOT NULL,
    shown_at   TEXT NOT NULL
);
"""


def ensure_schema(trace_conn: sqlite3.Connection) -> None:
    """Create this module's own tables in the trace database."""
    trace_conn.executescript(HOOK_TABLES)


# --------------------------------------------------------------------------- reading the payload

def _absolute(path: str, cwd: str) -> str:
    """Make a path from the payload absolute, using the payload's working directory."""
    candidate = Path(path)
    if not candidate.is_absolute() and cwd:
        candidate = Path(cwd) / candidate
    return str(candidate)


def _paths_seen(payload: dict) -> list[str]:
    """Files this tool call is known to have shown, as absolute paths."""
    tool_input = payload.get("tool_input") or {}
    cwd = str(payload.get("cwd") or "")
    if payload.get("tool_name") == "Read":
        file_path = tool_input.get("file_path")
        return [_absolute(file_path, cwd)] if file_path else []

    searched = tool_input.get("path")
    if searched:
        absolute = _absolute(searched, cwd)
        if Path(absolute).is_file():
            return [absolute]
    response = payload.get("tool_response")
    filenames = response.get("filenames") if isinstance(response, dict) else None
    if not isinstance(filenames, list):
        return []
    return [_absolute(name, cwd) for name in filenames if isinstance(name, str) and name]


# --------------------------------------------------------------------------- first note tracking

def _claim_first_note(trace_conn: sqlite3.Connection, session_id: str, agent_id: str) -> bool:
    """True when this agent context has not received a note yet; the claim is committed."""
    claimed = trace_conn.execute(
        "INSERT OR IGNORE INTO hooks_first_note(session_id, agent_id, claimed_at) VALUES (?, ?, ?)",
        (session_id, agent_id, store.utc_now()),
    ).rowcount
    trace_conn.commit()
    if not claimed:
        return False
    if agent_id:
        # A subagent shares the session id but starts with an empty context, so notes shown to
        # the main conversation do not count for it.
        return True
    earlier = trace_conn.execute(
        "SELECT 1 FROM trace WHERE session_id = ? AND surface = 'hook' AND bytes_served > 0 LIMIT 1",
        (session_id,),
    ).fetchone()
    return earlier is None


def _release_first_note(trace_conn: sqlite3.Connection, session_id: str, agent_id: str) -> None:
    """Give the claim back when no note reached the agent after all."""
    trace_conn.rollback()
    trace_conn.execute(
        "DELETE FROM hooks_first_note WHERE session_id = ? AND agent_id = ?", (session_id, agent_id)
    )
    trace_conn.commit()


# --------------------------------------------------------------------------- the adapter

def _open_index(state_dir: Path) -> sqlite3.Connection:
    """Open an existing index without the schema script, which would need a write lock."""
    path = Path(state_dir) / "index.sqlite"
    if not path.is_file():
        raise FileNotFoundError(f"no index in {state_dir}; run 'scan' first")
    conn = sqlite3.connect(str(path), timeout=BUSY_TIMEOUT_MS / 1000)
    conn.row_factory = sqlite3.Row
    return conn


def _verdict_names(verdicts: Any) -> list[str]:
    """Accept verdict names or verdict dicts."""
    names = [v.get("verdict") if isinstance(v, dict) else v for v in verdicts or []]
    return [name for name in names if isinstance(name, str)]


def _default_note(conn: sqlite3.Connection, payload: dict) -> dict:
    from kblayer import api

    return api.note(conn, payload)


def _default_record(trace_conn: sqlite3.Connection, **row: Any) -> int:
    from kblayer import trace

    return trace.record(trace_conn, **row)


def _shows_names_only(payload: dict) -> bool:
    """True for a search that listed file names or counts instead of file content."""
    if payload["tool_name"] == "Glob":
        return True
    if payload["tool_name"] != "Grep":
        return False
    response = payload.get("tool_response")
    mode = response.get("mode") if isinstance(response, dict) else None
    return (mode or (payload.get("tool_input") or {}).get("output_mode")) != "content"


class _Call:
    """One handled tool call: asks for notes and records a trace row for each answer."""

    def __init__(self, index: sqlite3.Connection, trace_conn: sqlite3.Connection, payload: dict,
                 level: str, note: Callable[..., dict], record: Callable[..., int]) -> None:
        self.index = index
        self.trace_conn = trace_conn
        self.payload = payload
        self.tool = payload["tool_name"]
        self.session_id = str(payload.get("session_id") or "unknown")
        self.level = level
        self._note = note
        self._record = record

    def ask(self, path: str | None, first: bool) -> dict:
        request = {"tool": self.tool, "session_id": self.session_id, "first_in_session": first}
        if path is not None:
            request["path"] = path
        return self._note(self.index, request)

    def record(self, paths: list[str], *, answer: dict | None = None, text: str = "",
               outcome: str = "ok", query: str = "") -> None:
        """Record what is about to be shown. ``text`` is the part of the note that is shown."""
        from kblayer import trace       # imported late, as ``_default_record`` does

        answer = answer or {}
        self._record(
            self.trace_conn,
            session_id=self.session_id,
            agent=AGENT,
            surface="hook",
            tool=self.tool,
            query_text=query,
            paths=paths,
            passages=list(answer.get("passages") or []),
            verdicts=_verdict_names(answer.get("verdicts")),
            scan_id=store.latest_scan_id(self.index),
            bytes_served=len(text.encode("utf-8")),
            truncated=len(text) < len(str(answer.get("text") or "")),
            outcome=outcome,
            coverage_level=self.level,
            store_query=trace.queries_kept(),
        )


def _file_tool(call: _Call, first: bool) -> str:
    """Note and trace row for Read, Grep and Glob."""
    seen = _paths_seen(call.payload)
    answer = call.ask(seen[0] if len(seen) == 1 else None, first)
    text = str(answer.get("text") or "")[:MAX_NOTE_CHARS]
    call.record(
        seen[:MAX_TRACE_PATHS] or list(answer.get("paths") or []),
        answer=answer,
        text=text,
        outcome=coverage.NAMES_ONLY if _shows_names_only(call.payload) else "ok",
        query=str((call.payload.get("tool_input") or {}).get("pattern") or ""),
    )
    return text


def _shell_tool(call: _Call, reads: coverage.ShellReads, first: bool) -> str:
    """Notes and trace rows for the files a shell command read: one row per file."""
    shown: list[str] = []
    command = str((call.payload.get("tool_input") or {}).get("command") or "")
    answers = [(path, call.ask(path, first and number == 0))
               for number, path in enumerate(reads.paths[:MAX_SHELL_NOTES])]
    waiting = [len(str(answer.get("short") or "")) + 1 for _, answer in answers]
    for number, (path, answer) in enumerate(answers):
        text = _without_repeated_notice(str(answer.get("text") or ""), shown)
        room = MAX_NOTE_CHARS - sum(len(part) + 1 for part in shown)
        # A note without room is replaced by one line that says what to ask for, and room for
        # those lines is kept. Only a single note is cut in the middle.
        part = text if len(text) + sum(waiting[number + 1:]) <= room else str(answer.get("short") or "")
        if len(part) > room or not part:
            part = text[:room] if not shown else ""
        if part:
            shown.append(part)
        call.record([path], answer={**answer, "text": text}, text=part, query=command)
    rest = list(reads.paths[MAX_SHELL_NOTES:])
    if rest:
        call.record(rest[:MAX_TRACE_PATHS], query=command)
    if reads.unresolved or len(rest) > MAX_TRACE_PATHS:
        call.record([], outcome=coverage.UNRESOLVED, query=command)
    return "\n".join(shown)


def _without_repeated_notice(text: str, shown: list[str]) -> str:
    """The note without the sentence about quoted text when an earlier note of this result has it."""
    from kblayer import verdicts    # imported late, as ``_default_note`` does

    notice = verdicts.QUOTED_NOTICE
    if not any(notice in part for part in shown):
        return text
    return "\n".join(line for line in text.split("\n") if line != notice)


def _reads_of(payload: dict) -> coverage.ShellReads:
    """The files a Bash or PowerShell call read."""
    tool_input = payload.get("tool_input") or {}
    reads = coverage.shell_reads(
        str(tool_input.get("command") or ""), str(payload.get("cwd") or ""),
        SHELL_TOOLS[payload["tool_name"]],
    )
    response = payload.get("tool_response")
    in_background = tool_input.get("run_in_background") is True or (
        isinstance(response, dict) and bool(response.get("backgroundTaskId")))
    if in_background and (reads.paths or reads.unresolved):
        # Its output has not reached the agent yet, and later output is not tied to this call.
        return coverage.ShellReads((), ("the command runs in the background",))
    return reads


def handle(
    payload: dict,
    state_dir: Path,
    *,
    shell_hooks: bool = False,
    note: Callable[..., dict] | None = None,
    record: Callable[..., int] | None = None,
    summary: Callable[..., dict] | None = None,
) -> dict:
    """Handle one hook input and return the hook output object; ``{}`` means "print nothing".

    ``shell_hooks`` says that the shell tools are hooked too, which sets the coverage level of
    rows for file tools. ``note``, ``record`` and ``summary`` replace ``api.note``,
    ``trace.record`` and ``alerts.session_summary`` in tests. Errors are raised here; ``run``
    turns them into a silent, successful exit so that a read never fails.
    """
    event, tool = payload.get("hook_event_name"), payload.get("tool_name")
    if event == "Stop":
        return _summarise(payload, state_dir, summary or _default_summary)
    if event == "PreToolUse" and str(tool).startswith(OWN_TOOLS):
        _join(payload, state_dir, record or _default_record)
        return {}
    if event != "PostToolUse" or (tool not in FILE_TOOLS and tool not in SHELL_TOOLS):
        return {}
    reads = None
    if tool in SHELL_TOOLS:
        reads = _reads_of(payload)
        if not reads.paths and not reads.unresolved:
            return {}
    level = SHELL_LEVEL if shell_hooks or tool in SHELL_TOOLS else FILE_LEVEL
    session_id = str(payload.get("session_id") or "unknown")
    agent_id = str(payload.get("agent_id") or "")

    text = ""
    index = _open_index(state_dir)
    try:
        trace_conn = _open_trace(state_dir)
        try:
            call = _Call(index, trace_conn, payload, level,
                         note or _default_note, record or _default_record)
            if reads is not None and not reads.paths:
                _shell_tool(call, reads, False)     # only the gap is recorded; no note is due
                trace_conn.commit()
                return {}
            first = _claim_first_note(trace_conn, session_id, agent_id)
            try:
                text = _file_tool(call, first) if reads is None else _shell_tool(call, reads, first)
                trace_conn.commit()
            finally:
                if first and not text:
                    _release_first_note(trace_conn, session_id, agent_id)
        finally:
            trace_conn.close()
    finally:
        index.close()

    if not text:
        return {}
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}}


def _join(payload: dict, state_dir: Path, record: Callable[..., int]) -> None:
    """Write which agent session is about to make which ``kb_`` call. No index is opened."""
    from kblayer import trace

    session_id = str(payload.get("session_id") or "")
    if not session_id or not (Path(state_dir) / "index.sqlite").is_file():
        return
    name = str(payload["tool_name"]).removeprefix(OWN_TOOLS)
    arguments = payload.get("tool_input")
    trace_conn = store.open_trace(state_dir)
    try:
        trace_conn.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS}")
        record(trace_conn, session_id=session_id, agent=AGENT, surface=trace.LINK_SURFACE, tool=name,
               query_text=trace.row_query(name, arguments if isinstance(arguments, dict) else {}),
               coverage_level=SHELL_LEVEL)
    finally:
        trace_conn.close()


def _open_trace(state_dir: Path) -> sqlite3.Connection:
    trace_conn = store.open_trace(state_dir)
    try:
        trace_conn.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS}")
        ensure_schema(trace_conn)
    except BaseException:
        trace_conn.close()
        raise
    return trace_conn


# --------------------------------------------------------------------------- the person's summary

def _default_summary(conn: sqlite3.Connection, trace_conn: sqlite3.Connection, session: str) -> dict:
    from kblayer import alerts

    return alerts.session_summary(conn, trace_conn, session)


def _summarise(payload: dict, state_dir: Path, summary: Callable[..., dict]) -> dict:
    """The message for the person when a turn ends, if it says something new."""
    session_id = str(payload.get("session_id") or "unknown")
    index = _open_index(state_dir)
    try:
        trace_conn = _open_trace(state_dir)
        try:
            result = summary(index, trace_conn, session_id)
            text = str(result.get("text") or "")
            if not text or not _is_new_summary(trace_conn, session_id, result):
                return {}
        finally:
            trace_conn.close()
    finally:
        index.close()
    return {"systemMessage": text}


def _is_new_summary(trace_conn: sqlite3.Connection, session_id: str, result: dict) -> bool:
    """False when the last message already said this. A mere further unresolved read is not news."""
    news = {key: value for key, value in result.items() if key not in ("text", "unresolved_shell_reads")}
    news["any_unresolved"] = bool(result.get("unresolved_shell_reads"))
    digest = store.digest(news)
    changed = trace_conn.execute(
        "INSERT INTO hooks_summary(session_id, digest, shown_at) VALUES (?, ?, ?) "
        "ON CONFLICT(session_id) DO UPDATE SET digest = excluded.digest, shown_at = excluded.shown_at "
        "WHERE digest <> excluded.digest",
        (session_id, digest, store.utc_now()),
    ).rowcount
    trace_conn.commit()
    return changed > 0


def run(read_input: Callable[[], bytes], state_dir: Callable[[], Path], write: Callable[[str], None],
        *, shell_hooks: bool = False) -> int:
    """Run the hook command. Always returns 0: a hook must never block or fail a read.

    The state directory is resolved by a callable so that its errors are contained here too.
    """
    try:
        payload = json.loads(read_input().decode("utf-8-sig"))
        if not isinstance(payload, dict):
            raise ValueError("the hook input is not a JSON object")
        output = handle(payload, state_dir(), shell_hooks=shell_hooks)
        if output:
            write(json.dumps(output))
    except Exception as error:  # noqa: BLE001 - containment is the purpose of this function
        reason = " ".join(f"{type(error).__name__}: {error}".split())
        print(f"kblayer hook: nothing shown ({reason})", file=sys.stderr)
    return 0
