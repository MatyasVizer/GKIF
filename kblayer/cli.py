"""Command line: JSON on stdout, errors as JSON on stderr with a non-zero exit code.

Exit codes: 0 success, 1 the command ran but found a problem or could not finish, 2 wrong usage,
3 ``alerts --fail-on`` found what it was told to fail on.
``hook`` always exits 0, because a hook must never block or fail a read.
"""

from __future__ import annotations

import importlib
import json
import os
import re
import sqlite3
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Iterator

from kblayer import store

if TYPE_CHECKING:
    import argparse

STATE_VARIABLE = "KBLAYER_STATE"
_LINE_SUFFIX = re.compile(r"^(?P<path>.+):(?P<lines>[1-9][0-9]*(?:-[1-9][0-9]*)?)$")


#: ``alerts --fail-on`` uses its own code, so that a pipeline can tell an alert from an error.
ALERT_EXIT = 3
_FORMATS = {"md": "markdown", "html": "html", "json": "json", "sarif": "sarif"}


class UsageError(ValueError):
    """The command line cannot be understood."""


class NotAvailable(RuntimeError):
    """This build lacks a function that the command needs."""


def _load(module: str) -> Any:
    """Import a kblayer module lazily; tests replace this function."""
    return importlib.import_module(f"kblayer.{module}")


def _function(module: str, name: str, parameter: str = "") -> Callable[..., Any]:
    """A function that another part of the package provides, or a clear error without it.

    ``parameter`` names an argument the function must accept.
    """
    try:
        function = getattr(_load(module), name)
        if parameter:
            import inspect      # imported late: every hook call starts through this module

            inspect.signature(function).bind_partial(**{parameter: None})
    except (ModuleNotFoundError, AttributeError, TypeError) as error:
        wanted = f"{module}.{name}" + (f" with '{parameter}'" if parameter else "")
        raise NotAvailable(f"{wanted} is not available in this build") from error
    return function


# --------------------------------------------------------------------------- state directory

def _default_base() -> Path:
    return Path.home() / ".kblayer"


def default_state_dir(roots: list[Path | str]) -> Path:
    """``~/.kblayer/<first 16 hex of the digest of the sorted roots>``."""
    return _default_base() / store.digest(sorted(store.posix(root) for root in roots))[:16]


def _registered_roots(state_dir: Path) -> list[Path]:
    """Roots recorded in an existing index; empty when it cannot be read."""
    try:
        conn = _open_index(state_dir)
    except FileNotFoundError:
        return []
    try:
        return [Path(row["path"]) for row in conn.execute("SELECT path FROM root")]
    except sqlite3.DatabaseError:
        return []
    finally:
        conn.close()


def _find_state_dir(folder: Path) -> Path:
    """The one default state directory whose roots contain ``folder``."""
    folder = folder.resolve()
    base = _default_base()
    candidates = sorted(path for path in base.iterdir() if path.is_dir()) if base.is_dir() else []
    matches = [
        candidate for candidate in candidates
        if any(store.is_within(folder, root) for root in _registered_roots(candidate))
    ]
    if len(matches) == 1:
        return matches[0]
    problem = "several state directories cover" if matches else "no state directory covers"
    raise UsageError(f"{problem} {folder}; pass --state or set {STATE_VARIABLE}")


def resolve_state_dir(
    option: str | None, roots: list[Path | str] = (), folder: Path | None = None
) -> Path:
    """Apply the rule: ``--state``, then ``KBLAYER_STATE``, then the default for the roots.

    A command without roots uses the default state directory whose roots contain ``folder``
    (the current directory unless given).
    """
    chosen = option or os.environ.get(STATE_VARIABLE)
    if chosen:
        return Path(chosen).resolve()
    if roots:
        return default_state_dir(list(roots))
    return _find_state_dir(folder or Path.cwd())


def _open_index(state_dir: Path) -> sqlite3.Connection:
    """Open an existing index. Reading commands never create one."""
    path = state_dir / "index.sqlite"
    if not path.is_file():
        raise FileNotFoundError(f"no index in {state_dir}; run 'scan' first")
    conn = sqlite3.connect(str(path), timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


# --------------------------------------------------------------------------- output and trace

def _emit(value: dict) -> int:
    """Print a result. File names and other copied text in it are made neutral, also those that a
    command took from the index itself."""
    from kblayer import verdicts

    value = verdicts.neutral_payload(value)
    print(json.dumps(value, ensure_ascii=False, indent=2))
    return 0 if value.get("ok", True) else 1


def _emit_error(error: BaseException, code: int) -> int:
    message = {"error": str(error) or type(error).__name__, "type": type(error).__name__}
    print(json.dumps(message, ensure_ascii=False), file=sys.stderr)
    return code


def _values_of(value: Any, key: str) -> Iterator[str]:
    """Every string stored under ``key`` anywhere in a result."""
    if isinstance(value, dict):
        for name, item in value.items():
            if name == key and isinstance(item, str):
                yield item
            else:
                yield from _values_of(item, key)
    elif isinstance(value, list):
        for item in value:
            yield from _values_of(item, key)


def _record(state_dir: Path, tool: str, session: str, query: str, scan_id: int | None, result: dict,
            conclusion: dict | None = None) -> None:
    """Record what this command is about to print."""
    conn = store.open_trace(state_dir)
    try:
        trace = _load("trace")
        trace.record(
            conn,
            session_id=session,
            agent="cli",
            surface="cli",
            tool=tool,
            query_text=query,
            paths=[*_values_of(result, "path"), *getattr(result, "unlisted_paths", ())],
            passages=[*_values_of(result, "body_hash"), *getattr(result, "unlisted_passages", ())],
            verdicts=list(_values_of(result, "verdict")),
            scan_id=scan_id,
            bytes_served=len(json.dumps(result, ensure_ascii=False).encode("utf-8")),
            truncated=bool(result.get("truncated", False)),
            outcome="ok",
            coverage_level="cli_only",
            store_query=trace.queries_kept(),
            conclusion=conclusion,
        )
        conn.commit()
    finally:
        conn.close()


def _serve_status(args: argparse.Namespace, query: str, call: Callable[[Any, sqlite3.Connection], dict],
                  as_text: Callable[[dict], str] | None = None) -> int:
    """Run one agent-facing operation, record it, then print it, as JSON unless ``as_text`` is given.

    Recording comes first: status that could not be recorded is not served.
    """
    state_dir = resolve_state_dir(args.state)
    conn = _open_index(state_dir)
    try:
        result = call(_load("api"), conn)
        scan_id = store.latest_scan_id(conn)
        conn.commit()
    finally:
        conn.close()
    _record(state_dir, args.command, args.session, query, scan_id, result)
    if as_text is None:
        return _emit(result)
    sys.stdout.write(as_text(result))
    return 0


# --------------------------------------------------------------------------- commands

def _scan(args: argparse.Namespace) -> int:
    roots = [Path(root) for root in args.roots]
    state_dir = resolve_state_dir(args.state, roots)
    result = _load("pipeline").run(state_dir, roots)
    _remember_alerts(state_dir)
    return _emit({**result, "state_dir": store.posix(state_dir)})


def _remember_alerts(state_dir: Path) -> None:
    """Keep the alerts of this scan, so that ``alerts --since-scan`` can name the new ones."""
    if not (state_dir / "index.sqlite").is_file():
        return
    conn = _open_index(state_dir)
    try:
        _load("alerts").remember(conn)
    finally:
        conn.close()


def _status(args: argparse.Namespace) -> int:
    return _serve_status(args, "", lambda api, conn: api.status(conn))


def _find(args: argparse.Namespace) -> int:
    wanted = {name: getattr(args, name) for name in ("version", "under") if getattr(args, name) is not None}
    if not wanted:
        return _serve_status(args, args.query, lambda api, conn: api.find(conn, args.query, args.limit))
    find = _function("api", "find", *wanted)
    return _serve_status(args, args.query, lambda api, conn: find(conn, args.query, args.limit, **wanted))


def _versions(args: argparse.Namespace) -> int:
    versions = _function("api", "versions")
    return _serve_status(args, args.document, lambda api, conn: versions(conn, args.document))


def _changes(args: argparse.Namespace) -> int:
    changes = _function("api", "changes")
    return _serve_status(args, args.document, lambda api, conn: changes(
        conn, args.document, from_version=args.from_version, to_version=args.to_version))


def parse_check_target(target: str) -> dict:
    """``PATH[:START[-END]]`` as an item for ``api.check``; a drive letter is not a line number."""
    match = _LINE_SUFFIX.match(target)
    if match is None:
        return {"path": target}
    return {"path": match["path"], "lines": match["lines"]}


def _from_here(conn: sqlite3.Connection, items: list[dict]) -> list[dict]:
    """A path that the layer does not know as written is also tried from the current directory."""
    for item in items:
        here = Path.cwd() / str(item.get("path", ""))
        if here.is_file() and not Path(item["path"]).is_absolute():
            from kblayer import api

            if api._resolve(conn, item["path"]).problem:
                item["path"] = str(here)
    return items


def _check(args: argparse.Namespace) -> int:
    items = [parse_check_target(target) for target in args.paths]
    return _serve_status(args, "\n".join(args.paths), lambda api, conn: api.check(conn, _from_here(conn, items)))


def _facts(args: argparse.Namespace) -> int:
    wanted = {name: getattr(args, name) for name in ("under", "skip") if getattr(args, name)}
    asked = " ".join([args.subject, *(f"{name}={value}" for name, value in
                                      (("kind", args.kind), ("environment", args.environment), *wanted.items()) if value)])
    return _serve_status(args, asked,
                         lambda api, conn: api.facts(conn, args.subject, args.kind, args.environment, **wanted))


def _unchecked(args: argparse.Namespace) -> int:
    """Every value on the pages that does not agree and is no shown difference."""
    def call(api: Any, conn: sqlite3.Connection) -> dict:
        from kblayer import account, verdicts

        totals = account.totals(conn)
        if totals is None:
            return {"message": "No account of the pages exists; run 'scan' first.", "entries": []}
        entries = account.listing(conn, args.page or "")
        return verdicts.neutral_payload({"totals": totals["text"], "entries": [
            {"path": f"{e['root']}/{e['path']}", "line": e["line"], "value": e["value"], "state": e["state"],
             "reason": account.short_reason(e["reason"])} for e in entries]})

    def as_text(result: dict) -> str:
        lines = [result.get("totals") or result["message"]]
        lines += [f"{e['path']}:{e['line']}: {e['state']}: '{e['value']}' ({e['reason']})" for e in result["entries"]]
        return "\n".join(lines) + "\n"

    return _serve_status(args, args.page or "", call, None if args.json else as_text)


def _evidence(args: argparse.Namespace) -> int:
    return _serve_status(args, args.ref, lambda api, conn: api.evidence(conn, args.ref))


#: The whole shape of a conclusion in one line, for the message about one that does not fit it.
CONCLUSION_SHAPE = ('{"question": "...", "conclusions": [{"claim": "...", "value": "30 s", "evidence": '
                    '[{"path": "...", "lines": "2-4", "quote": "optional"}]}], "not_found": ["optional"]}')


def _conclude(args: argparse.Namespace) -> int:
    from kblayer import mcp_server

    try:
        if args.file.lstrip().startswith("{"):
            text = args.file
        else:
            data = sys.stdin.buffer.read() if args.file == "-" else Path(args.file).read_bytes()
            text = data.decode("utf-8-sig")
        arguments = json.loads(text)
        mcp_server.validate(arguments, mcp_server.CONCLUDE_SCHEMA)
    except (ValueError, mcp_server.InvalidArguments) as error:
        raise UsageError(f"not a conclusion: {error}. Give: {CONCLUSION_SHAPE}") from error
    state_dir = resolve_state_dir(args.state)
    conn = _open_index(state_dir)
    try:
        if store.latest_scan_id(conn) is None:
            raise FileNotFoundError(f"no finished scan in {state_dir}; run 'scan' first")
        trace_conn = store.open_trace(state_dir)
        try:
            for conclusion in arguments["conclusions"]:
                _from_here(conn, conclusion.get("evidence", []))
            result = _load("api").conclude(conn, trace_conn, args.session, arguments)
        finally:
            trace_conn.close()
        scan_id = store.latest_scan_id(conn)
    finally:
        conn.close()
    _record(state_dir, "conclude", args.session, result.question, scan_id, result, result.record)
    return _emit(result)


# --------------------------------------------------------------------------- alerts and coverage

def _write_outside_roots(conn: sqlite3.Connection, target: str, text: str) -> str:
    """Write an output file. Nothing is ever written into a scanned root."""
    path = Path(target).resolve()
    try:
        store.assert_outside_roots(path, [row["path"] for row in conn.execute("SELECT path FROM root")])
    except ValueError as error:
        raise ValueError(f"--out {path} is inside a scanned folder; choose a file outside") from error
    path.write_text(text, encoding="utf-8", newline="\n")
    return store.posix(path)


def _fails(collected: dict, fail_on: str) -> bool:
    return bool(collected["total"] if fail_on == "any" else collected["new"] if fail_on == "new" else 0)


def _alerts(args: argparse.Namespace) -> int:
    if args.fail_on == "new" and args.since_scan is None:
        raise UsageError("--fail-on new needs --since-scan")
    alerts = _load("alerts")
    conn = _open_index(resolve_state_dir(args.state))
    try:
        collected = alerts.collect(conn, since_scan=args.since_scan)
        text = alerts.render(collected, _FORMATS[args.format])
        written = _write_outside_roots(conn, args.out, text) if args.out else None
    finally:
        conn.close()
    if written is None:
        sys.stdout.write(text)
    else:
        _emit({"out": written, "format": args.format, "total": collected["total"],
               "new": collected["new"], "by_severity": collected["by_severity"],
               "notice": collected["notice"], "warnings": collected["warnings"]})
    if args.fail_on != "none" and not collected["coverage"]["comparison_ran"]:
        raise RuntimeError("the comparison step has not run for the latest scan; an alert gate "
                           "would pass without a check")
    return ALERT_EXIT if _fails(collected, args.fail_on) else 0


def _report(args: argparse.Namespace) -> int:
    alerts = _load("alerts")
    try:
        revision_status = _function("revisions", "status")
    except NotAvailable:
        revision_status = None
    conn = _open_index(resolve_state_dir(args.state))
    try:
        collected = alerts.collect(conn)
        collected["report"] = alerts.report_sections(conn, revision_status=revision_status)
        written = _write_outside_roots(conn, args.out, alerts.render(collected, "html"))
    finally:
        conn.close()
    return _emit({"out": written, "total": collected["total"],
                  "versions_available": revision_status is not None, "notice": collected["notice"]})


def _coverage(args: argparse.Namespace) -> int:
    state_dir = resolve_state_dir(args.state)
    conn = _open_index(state_dir)
    try:
        if not (state_dir / "trace.sqlite").is_file():
            raise FileNotFoundError(f"no trace in {state_dir}; nothing has been recorded")
        trace_conn = store.open_trace(state_dir)
        try:
            return _emit(_load("coverage").receipt(conn, trace_conn, args.session, args.expect))
        finally:
            trace_conn.close()
    finally:
        conn.close()


# --------------------------------------------------------------------------- readings

def _read_list(args: argparse.Namespace) -> int:
    conn = _open_index(resolve_state_dir(args.state))
    try:
        return _emit(_load("readings").export(conn, args.out))
    finally:
        conn.close()


def _mount(args: argparse.Namespace) -> int:
    roots = [Path(root) for root in args.roots]
    state_dir = resolve_state_dir(args.state, roots)
    mounting = _load("mount")

    def say(text: str) -> None:
        print(text, file=sys.stderr, flush=True)

    result = mounting.mount(roots, state_dir, Path(args.project) if args.project else None, say=say,
                            after_scan=lambda: _remember_alerts(state_dir))
    if args.json:
        return _emit(result)
    from kblayer import verdicts

    sys.stdout.write(verdicts.neutral(mounting.as_text(result)))
    return 0 if result["ok"] else 1


def _reading_surface(args: argparse.Namespace) -> Any:
    """The commands of the reading loop as this caller types them."""
    return _load("reading_loop").shell(_load("mount").command(), store.posix(resolve_state_dir(args.state)))


def _read_next(args: argparse.Namespace) -> int:
    return _serve_status(args, args.group or "", lambda api, conn: api.read_next(
        conn, args.group, from_line=args.from_line, skip=args.skip, instructions=args.instructions or None,
        surface=_reading_surface(args)), None if args.json else _load("reading_loop").next_as_text)


def _read_submit(args: argparse.Namespace) -> int:
    data = sys.stdin.buffer.read() if args.file == "-" else Path(args.file).read_bytes()
    lines = data.decode("utf-8-sig")
    return _serve_status(args, "", lambda api, conn: api.read_submit(
        conn, lines, args.reader, args.packet, surface=_reading_surface(args)),
        None if args.json else _load("reading_loop").submit_as_text)


def _overlay(args: argparse.Namespace) -> int:
    conn = _open_index(resolve_state_dir(args.state))
    try:
        return _emit(_load("overlay").write(conn, args.out))
    finally:
        conn.close()


def _read_import(args: argparse.Namespace) -> int:
    missing = [name for name in args.files if not Path(name).is_file()]
    if missing:
        raise FileNotFoundError(f"no such file: {', '.join(missing)}")
    conn = _open_index(resolve_state_dir(args.state))
    try:
        readings = _load("readings")
        return _emit({"imports": [
            {"file": store.posix(name), **readings.import_file(conn, name, args.reader)} for name in args.files]})
    finally:
        conn.close()


# --------------------------------------------------------------------------- the other commands

def _verify(args: argparse.Namespace) -> int:
    conn = _open_index(resolve_state_dir(args.state))
    try:
        return _emit(_load("verify").run(conn, recompute=args.recompute))
    finally:
        conn.close()


def _serve(args: argparse.Namespace) -> int:
    _load("mcp_server").serve(resolve_state_dir(args.state))
    return 0


def _trace(args: argparse.Namespace) -> int:
    state_dir = resolve_state_dir(args.state)
    if not (state_dir / "trace.sqlite").is_file():
        raise FileNotFoundError(f"no trace in {state_dir}; nothing has been recorded")
    conn = store.open_trace(state_dir)
    try:
        investigation = _load("investigation")
        session = investigation.newest_session(conn) if args.session == "last" else args.session
        if not args.steps:
            if args.json:
                raise UsageError("--json goes with --steps; without --steps the output is JSON already")
            return _emit(_load("trace").summarize(conn, session))
        index = _open_index(state_dir) if (state_dir / "index.sqlite").is_file() else None
        try:
            report = investigation.sessions(conn) if session is None else investigation.steps(conn, index, session)
        finally:
            if index is not None:
                index.close()
        if args.json:
            return _emit(report)
        sys.stdout.write(investigation.as_text(report))
        return 0
    finally:
        conn.close()


def _init(args: argparse.Namespace) -> int:
    roots = [Path(root) for root in args.roots or [args.project]]
    state_dir = resolve_state_dir(args.state, roots)
    return _emit(_load("install").init(
        args.project, state_dir, roots, agent=args.agent, dry_run=args.dry_run
    ))


def _installing_state(project: str) -> Path | None:
    """The one default state directory that has installed into this project."""
    base = _default_base()
    if not base.is_dir():
        return None
    install = _load("install")
    found = [path for path in base.iterdir() if path.is_dir() and install.is_installed(project, path)]
    return found[0] if len(found) == 1 else None


def _project_state(args: argparse.Namespace) -> Path:
    """``--state``, ``KBLAYER_STATE``, the state that installed here, or the one that covers it."""
    if not (args.state or os.environ.get(STATE_VARIABLE)):
        found = _installing_state(args.project)
        if found:
            return found
    return resolve_state_dir(args.state, folder=Path(args.project))


def _doctor(args: argparse.Namespace) -> int:
    state_dir = _project_state(args)
    return _emit(_load("install").doctor(args.project, state_dir))


def _uninstall(args: argparse.Namespace) -> int:
    # Before the first scan an index has no roots to search by, so fall back to init's default.
    try:
        state_dir = _project_state(args)
    except UsageError:
        state_dir = default_state_dir([args.project])
        if not state_dir.is_dir():
            raise
    return _emit(_load("install").uninstall(args.project, state_dir, dry_run=args.dry_run))


# --------------------------------------------------------------------------- the hook command

def _hook_state_option(argv: list[str]) -> str | None:
    """The value of ``--state``, read without argparse to keep the start short."""
    for index, argument in enumerate(argv):
        if argument == "--state" and index + 1 < len(argv):
            return argv[index + 1]
        if argument.startswith("--state="):
            return argument.partition("=")[2]
    return None


def _hook(argv: list[str]) -> int:
    try:
        return _load("hooks").run(
            sys.stdin.buffer.read,
            lambda: resolve_state_dir(_hook_state_option(argv)),
            sys.stdout.write,
            shell_hooks="--shell-hooks" in argv,
        )
    except Exception as error:  # noqa: BLE001 - even a broken installation must not fail a read
        print(f"kblayer hook: nothing shown ({type(error).__name__})", file=sys.stderr)
        return 0


# --------------------------------------------------------------------------- the parser

def _build_parser() -> argparse.ArgumentParser:
    import argparse

    class Parser(argparse.ArgumentParser):
        def error(self, message: str) -> None:
            raise UsageError(message)

    parser = Parser(prog="kblayer", description="Status and evidence for documents an agent reads.")
    commands = parser.add_subparsers(dest="command", required=True, parser_class=Parser)

    def add(name: str, run: Callable[[Any], int], summary: str) -> argparse.ArgumentParser:
        command = commands.add_parser(name, help=summary, description=summary)
        command.add_argument("--state", help=f"state directory (or set {STATE_VARIABLE})")
        command.set_defaults(run=run)
        return command

    def add_status(name: str, run: Callable[[Any], int], summary: str) -> argparse.ArgumentParser:
        command = add(name, run, summary)
        # Claude Code gives its shell tools this variable (seen on 2026-12-31, not documented), so that the
        # commands an agent runs belong to the session its hooks record.
        command.add_argument("--session", default=os.environ.get("CLAUDE_CODE_SESSION_ID") or "cli",
                             help="any word that groups the calls of one task in the trace, which records what was served "
                             "(default: the agent's session where it is known, else cli)")
        return command

    mount = add("mount", _mount, "Scan folders, take in what readers have written, say what is still unread and what to do "
                "next. Run it again at any time.")
    mount.add_argument("roots", nargs="*", metavar="ROOT", help="default: the folders of the last time")
    mount.add_argument("--project", metavar="DIR", help="also add the layer to this project of your agent")
    mount.add_argument("--json", action="store_true", help="print JSON instead of text")
    scan = add("scan", _scan, "Scan folders and build the index.")
    scan.add_argument("roots", nargs="+", metavar="ROOT")
    add_status("status", _status, "Show coverage and scan age.")
    find = add_status("find", _find, "Find passages by name, path, endpoint, key, error or phrase. A short "
                      "one comes with the text that follows it in its file.")
    find.add_argument("query", metavar="QUERY")
    find.add_argument("--limit", type=int, default=10)
    find.add_argument("--version", help="'latest', or one version or date (default: every version)")
    find.add_argument("--under", metavar="FOLDER", action="append",
                      help="a root label or a path prefix: search only below it; may be repeated")
    versions = add_status("versions", _versions, "Show the versions of a document.")
    versions.add_argument("document", metavar="DOCUMENT")
    changes = add_status("changes", _changes, "Show what changed between two versions of a document.")
    changes.add_argument("document", metavar="DOCUMENT")
    changes.add_argument("--from", dest="from_version", metavar="VERSION", help="default: the previous one")
    changes.add_argument("--to", dest="to_version", metavar="VERSION", help="default: the latest one")
    check = add_status("check", _check, "Show the status of files or line ranges.")
    check.add_argument("paths", nargs="+", metavar="PATH[:START-END]")
    unchecked = add_status("unchecked", _unchecked, "List the values on pages that are not checked or are to check, "
                           "with file and line.")
    unchecked.add_argument("page", nargs="?", metavar="PAGE", help="a page as path or root/path (default: all pages)")
    unchecked.add_argument("--json", action="store_true", help="print JSON instead of text")
    facts = add_status("facts", _facts, "Show what the source files say about a service: owner, port, limits, calls, endpoints, "
                       "each with file and line.")
    facts.add_argument("subject", metavar="SUBJECT", help='a service; also a team, an endpoint, or "*" for all services')
    facts.add_argument("--kind", metavar="KIND", help="such as owner, port, timeout, retries, rate, body, memory, replicas, "
                       "version, calls, callers, forbidden, forbidden_callers, errors, endpoints, setting, or the name of a configuration key")
    facts.add_argument("--under", metavar="FOLDER", action="append",
                       help="a root label or a path prefix: only what files below it say; may be repeated")
    facts.add_argument("--skip", type=int, metavar="N", help='with subject "*": rows that were given before')
    facts.add_argument("--environment", metavar="ENV", help="such as production or staging")
    evidence = add_status("evidence", _evidence, "Show both sides of a finding or passage. Their text is quoted "
                          "from scanned files.")
    evidence.add_argument("ref", metavar="REF")
    verify = add("verify", _verify, "Check that the stored records agree with each other.")
    verify.add_argument("--recompute", action="store_true", help="also produce the findings again")
    add("serve", _serve, "Run the MCP server on stdin and stdout.")
    hook = add("hook", lambda args: 0,
               "Read a Claude Code hook input on stdin and print the hook output.")
    hook.add_argument("--shell-hooks", action="store_true", help="the shell tools are hooked as well")
    alerts = add("alerts", _alerts, "List what is not right in the scanned files.")
    alerts.add_argument("--format", choices=sorted(_FORMATS), default="json")
    alerts.add_argument("--since-scan", type=int, metavar="N", help="mark alerts that scan N did not have")
    alerts.add_argument("--fail-on", choices=("any", "new", "none"), default="none",
                        help=f"exit with code {ALERT_EXIT} when there is such an alert")
    alerts.add_argument("--out", metavar="FILE", help="write to a file outside every scanned folder")
    report = add("report", _report, "Write one HTML page with coverage, alerts, versions and system map.")
    report.add_argument("--out", metavar="FILE", required=True)
    coverage = add("coverage", _coverage, "Show the processing coverage receipt of a session.")
    coverage.add_argument("--session", required=True, metavar="ID")
    coverage.add_argument("--expect", nargs="+", required=True, metavar="GLOB",
                          help="files the agent was expected to read; quote each glob")
    read_list = add("read-list", _read_list, "Write the source files and pages that still have to be read, with the task "
                    "for the reader.")
    read_list.add_argument("--out", metavar="DIR", required=True, help="a folder outside every scanned folder")
    read_import = add("read-import", _read_import, "Check what a reader found against the stored text and keep it.")
    read_import.add_argument("--reader", required=True, metavar="NAME", help="who or what read the files")
    read_import.add_argument("files", nargs="+", metavar="FILE", help="JSON lines as INSTRUCTIONS.md describes")
    read_next = add_status("read-next", _read_next, "Give the next unread file as numbered text, with the task for the reader.")
    read_next.add_argument("--group", choices=("source", "page"), help="default: sources first, then pages")
    read_next.add_argument("--from-line", type=int, default=1, metavar="N", help="the next part of a long file")
    read_next.add_argument("--skip", type=int, default=0, metavar="N", help="pass over N unread files, for several readers")
    read_next.add_argument("--instructions", action="store_true", help="show the sheet with the task again (it comes by itself "
                           "until something was handed in)")
    read_next.add_argument("--json", action="store_true", help="print JSON instead of text")
    read_submit = add_status("read-submit", _read_submit, "Check and keep what a reader found; says which lines were refused and why.")
    read_submit.formatter_class = argparse.RawDescriptionHelpFormatter
    read_submit.epilog = (
        "One JSON object per line, the closing line last:\n"
        '  {"line": 14, "quote": "timeout_ms: 4500", "service": "ledger", "service_at": "path", "kind": "timeout", "value": "4500", '
        '"unit": "ms"}\n'
        '  {"read": true}\n'
        "All fields and kinds: kblayer read-next --instructions")
    read_submit.add_argument("--reader", required=True, metavar="NAME", help="who or what read the file, such as a model name")
    read_submit.add_argument("--packet", default="", metavar="ID", help="the packet id that read-next showed; without it every "
                             "line needs 'file' and 'sha256'")
    read_submit.add_argument("--json", action="store_true", help="print JSON instead of text")
    read_submit.add_argument("file", nargs="?", default="-", metavar="FILE", help="the lines; - or nothing: standard input")
    overlay = add("overlay", _overlay, "Write what the source files say as linked Markdown pages, one for each service and team.")
    overlay.add_argument("--out", metavar="DIR", required=True, help="a folder outside every scanned folder")
    trace = add("trace", _trace, "Summarise what was served.")
    trace.add_argument("--session", default=None, help="only this session; 'last' is the newest")
    trace.add_argument("--steps", action="store_true", help="report the investigation call by call, with the conclusions; "
                       "without --session, list the sessions")
    trace.add_argument("--json", action="store_true", help="with --steps: print JSON instead of text")
    conclude = add_status("conclude", _conclude, "Check what was concluded against the places it rests on, and keep it in the trace.")
    conclude.formatter_class = argparse.RawDescriptionHelpFormatter
    conclude.epilog = (
        "One JSON object:\n"
        '  {"question": "What is the timeout?", "conclusions": [{"claim": "The timeout is 30 s.", "value": "30 s",\n'
        '    "evidence": [{"path": "svc/config.yaml", "lines": "2"}]}], "not_found": ["a staging value"]}')
    conclude.add_argument("file", nargs="?", default="-", metavar="JSON|FILE",
                          help="the JSON itself or a file that holds it; - or nothing: standard input")

    for name, run, summary in (
        ("init", _init, "Add the layer to the project of an agent."),
        ("doctor", _doctor, "Report the state of the installation."),
        ("uninstall", _uninstall, "Remove what init added."),
    ):
        command = add(name, run, summary)
        command.add_argument("--project", default=".", help="project folder (default: current)")
        if name == "init":
            command.add_argument("roots", nargs="*", metavar="ROOT", help="default: the project")
            command.add_argument("--agent", default="claude-code")
        if name != "doctor":
            command.add_argument("--dry-run", action="store_true", help="change nothing")
    return parser


def _use_utf8() -> None:
    """Windows consoles and pipes may use another encoding, which would break on document text."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def main(argv: list[str]) -> int:
    """Run one command and return its exit code."""
    if argv[:1] == ["hook"] and not {"-h", "--help"} & set(argv):
        return _hook(argv[1:])
    _use_utf8()
    try:
        args = _build_parser().parse_args(argv)
        return args.run(args)
    except UsageError as error:
        return _emit_error(error, 2)
    except SystemExit as finished:  # argparse after --help
        return int(finished.code or 0)
    except Exception as error:  # noqa: BLE001 - reported as JSON with a non-zero exit code
        return _emit_error(error, 1)
