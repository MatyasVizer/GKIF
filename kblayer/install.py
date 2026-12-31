"""Install into, inspect and remove from the project of an agent.

Formats confirmed on 2026-12-22 and 2026-12-23 (see ``hooks.py`` for the pages):

* Hooks live in ``<project>/.claude/settings.json`` under ``hooks.<event>`` as groups of
  ``{"matcher": ..., "hooks": [handler]}``. ``Stop`` has no matcher. A ``command`` handler with ``args`` starts the
  program directly, without a shell, which avoids quoting problems on Windows.
* A running session picks up edits to hooks in settings files.
* Project servers live in ``<project>/.mcp.json`` under ``mcpServers``. That file is read at
  session start, and an interactive session asks for approval first.

Entries are inserted as text and the inserted text is recorded in the state directory. Removing
exactly that text gives back the original bytes, also when other parts were edited meanwhile.

Every agent gets the same three files: the server in ``.mcp.json``, a marked block of instructions in
``AGENTS.md``, and the hooks in ``.claude/settings.json``, an extra that other agents ignore.
"""

from __future__ import annotations

import json
import re
import sqlite3
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from json.decoder import scanstring
from pathlib import Path
from typing import Any

from kblayer import agents, store

SERVER_NAME = "kblayer"
#: Both shell tools, because on Windows an agent may have either or both.
HOOK_MATCHER = "Read|Grep|Glob|Bash|PowerShell"
#: This layer's own MCP tools; the hook before them joins the server's session to the agent's.
OWN_MATCHER = f"mcp__{SERVER_NAME}__.*"
#: Tells the hook command that shell reads are hooked too, for the trace's coverage level.
SHELL_FLAG = "--shell-hooks"
#: Seconds. The documented default is 600, far too long to hold up a read.
HOOK_TIMEOUT = 5
MARKER_NAME = "hooks_installed"
RECORD_NAME = "install.json"
OLD_SCAN_HOURS = 24


class InstallError(ValueError):
    """The project's configuration cannot be changed safely. Nothing was written."""


# --------------------------------------------------------------------------- the entries

def _launch(command: str, state_dir: Path) -> tuple[str, list[str]]:
    """Interpreter and arguments that work from any working directory.

    ``-I`` and ``-S`` keep the project's folder and site-packages off the import path.
    """
    main = Path(__file__).resolve().parent / "__main__.py"
    options = ["-I", "-S", "-X", "utf8"]
    return sys.executable, [*options, str(main), command, "--state", str(state_dir)]


def _hook_handler(state_dir: Path) -> dict:
    command, args = _launch("hook", state_dir)
    return {"type": "command", "command": command, "args": [*args, SHELL_FLAG],
            "timeout": HOOK_TIMEOUT}


def _read_group(state_dir: Path) -> dict:
    """Notes for the agent after a file read, a search or a shell command."""
    return {"matcher": HOOK_MATCHER, "hooks": [_hook_handler(state_dir)]}


def _join_group(state_dir: Path) -> dict:
    """Before a call of this layer: which agent session makes it."""
    return {"matcher": OWN_MATCHER, "hooks": [_hook_handler(state_dir)]}


def _stop_group(state_dir: Path) -> dict:
    """The summary for the person when the agent has finished responding."""
    return {"hooks": [_hook_handler(state_dir)]}


def _server_entry(state_dir: Path) -> dict:
    """``tools`` is what Copilot wants in addition; one entry serves every agent."""
    command, args = _launch("serve", state_dir)
    return {"type": "stdio", "command": command, "args": args, "tools": ["*"]}


# --------------------------------------------------------------------------- editing JSON as text

_SPACE = re.compile(r"[ \t\r\n]*")


def _skip_space(text: str, position: int) -> int:
    return _SPACE.match(text, position).end()


def _find_value(text: str, start: int, key: str) -> int | None:
    """Offset of the value of ``key`` in the object starting at ``start``; the last one wins."""
    decoder = json.JSONDecoder()
    found = None
    position = _skip_space(text, start + 1)
    while text[position] != "}":
        name, position = scanstring(text, position + 1, True)
        position = _skip_space(text, _skip_space(text, position) + 1)  # past the colon
        if name == key:
            found = position
        _, position = decoder.raw_decode(text, position)
        position = _skip_space(text, position)
        if text[position] == ",":
            position = _skip_space(text, position + 1)
    return found


def _insert(text: str, keys: list[str], addition: Any) -> tuple[str, str]:
    """Add to the container reached by ``keys`` and return (new text, inserted text).

    ``addition`` is a one-entry dict for an object, or the new element for a list.
    """
    start = _skip_space(text, 0)
    for key in keys:
        start = _find_value(text, start, key)
    _, end = json.JSONDecoder().raw_decode(text, start)
    closing = end - 1
    last = closing
    while text[last - 1] in " \t\r\n":
        last -= 1
    is_empty = last == start + 1

    newline = "\r\n" if "\r\n" in text else "\n"
    indent_match = re.search(r'\n([ \t]+)"', text)
    unit = indent_match.group(1) if indent_match else "  "
    inner = newline + unit * (len(keys) + 1)
    if text[start] == "{":
        ((name, value),) = addition.items()
        rendered = f"{json.dumps(name)}: {json.dumps(value, indent=unit, ensure_ascii=False)}"
    else:
        rendered = json.dumps(addition, indent=unit, ensure_ascii=False)
    snippet = ("" if is_empty else ",") + inner + rendered.replace("\n", inner)
    if closing == last:  # nothing separates the last entry from the closing bracket
        snippet += newline + unit * len(keys)
    return text[:last] + snippet + text[last:], snippet


def _parse(raw: bytes, path: Path) -> tuple[str, dict]:
    """Decode a configuration file; the text keeps its byte order mark out."""
    try:
        text = raw.decode("utf-8").removeprefix("\ufeff")
        value = json.loads(text)
    except ValueError as error:
        raise InstallError(f"{path} is not valid JSON, so it was left alone: {error}") from error
    if not isinstance(value, dict):
        raise InstallError(f"{path} does not hold a JSON object, so it was left alone")
    return text, value


# --------------------------------------------------------------------------- the two files

@dataclass(frozen=True)
class Entry:
    """One entry and the container it belongs in."""

    keys: tuple[str, ...]
    value: Any
    server_name: str = ""   # set when the entry is a named member, not a list element
    existing: int = 0       # how many of the containers in ``keys`` were there before init


@dataclass(frozen=True)
class Target:
    """One file and what belongs in it: JSON entries or a marked block of text."""

    name: str
    path: Path
    entries: tuple[Entry, ...] = ()
    kind: str = "json"          # "json" or "block"
    text: str = ""              # the block, with "\n" line endings
    optional: bool = False      # left alone with a note, instead of refusing the whole install


def _targets(project_dir: Path, state_dir: Path) -> list[Target]:
    return [
        Target("settings", project_dir / ".claude" / "settings.json", (
            Entry(("hooks", "PostToolUse"), _read_group(state_dir)),
            Entry(("hooks", "Stop"), _stop_group(state_dir)),
            Entry(("hooks", "PreToolUse"), _join_group(state_dir)),
        )),
        Target("mcp", project_dir / ".mcp.json", (
            Entry(("mcpServers",), _server_entry(state_dir), SERVER_NAME),
        )),
        Target("instructions", project_dir / "AGENTS.md", kind="block", text=agents.BLOCK, optional=True),
    ]


def _container(value: dict, entry: Entry, path: Path) -> Any:
    """The container for the entry, or None when it does not exist yet."""
    current: Any = value
    for depth, key in enumerate(entry.keys):
        if not isinstance(current, dict):
            raise InstallError(f"{'.'.join(entry.keys[:depth])} in {path} is not an object")
        if key not in current:
            return None
        current = current[key]
    if not isinstance(current, dict if entry.server_name else list):
        raise InstallError(f"{'.'.join(entry.keys)} in {path} has an unexpected type")
    return current


def _holds(value: dict, entry: Entry, path: Path) -> bool:
    container = _container(value, entry, path)
    if container is None:
        return False
    if entry.server_name:
        return container.get(entry.server_name) == entry.value
    return entry.value in container


def _with_entry(value: dict, entry: Entry) -> tuple[dict, list[str], Any]:
    """The wanted structure, plus where and what to insert to get it."""
    wanted = json.loads(json.dumps(value))
    keys: list[str] = []
    current = wanted
    for key in entry.keys:
        if key not in current:
            break
        current = current[key]
        keys.append(key)
    if isinstance(current, list):
        current.append(entry.value)
        return wanted, keys, entry.value
    addition = {entry.server_name: entry.value} if entry.server_name else [entry.value]
    for key in reversed(entry.keys[len(keys):]):
        addition = {key: addition}
    current.update(addition)
    return wanted, keys, addition


def _recorded_entries(file: dict | None) -> list[dict]:
    """The entries of an install record, oldest first; reads records of the first version too."""
    if not file:
        return []
    if "entries" in file:
        return file["entries"]
    is_server = Path(file["path"]).name == ".mcp.json"
    return [{"keys": ["mcpServers"] if is_server else ["hooks", "PostToolUse"],
             "server_name": SERVER_NAME if is_server else "",
             "value": file["entry"], "snippet": file["snippet"]}]


def _entry_of(recorded: dict) -> Entry:
    return Entry(tuple(recorded["keys"]), recorded["value"], recorded["server_name"],
                 recorded.get("existing", 0))


def _record_entry(entry: Entry, snippet: str | None, existing: int = 0) -> dict:
    return {"keys": list(entry.keys), "server_name": entry.server_name, "value": entry.value,
            "snippet": snippet, "existing": existing}


def _add_entry(text: str, entry: Entry, path: Path) -> tuple[str, dict]:
    """Insert one entry into the file's text and return (new text, record of the entry)."""
    value = json.loads(text)
    if entry.server_name and entry.server_name in (_container(value, entry, path) or {}):
        raise InstallError(f"{path} already has a different server named {entry.server_name}")
    _container(value, entry, path)  # refuses unexpected types
    wanted, keys, addition = _with_entry(value, entry)
    new_text, snippet = _insert(text, keys, addition)
    if json.loads(new_text) != wanted:
        raise InstallError(f"{path} could not be edited safely, so it was left alone")
    return new_text, _record_entry(entry, snippet, len(keys))


def _fresh(target: Target, raw: bytes | None) -> dict:
    """The plan for a JSON file that holds nothing but our entries."""
    wanted: dict = {}
    for entry in target.entries:
        wanted, _, _ = _with_entry(wanted, entry)
    text = json.dumps(wanted, indent=2, ensure_ascii=False) + "\n"
    return {"target": target, "raw": raw, "after": text.encode("utf-8"), "created": True,
            "entries": [_record_entry(entry, None) for entry in target.entries]}


def _untouched(raw: bytes | None, recorded: dict | None) -> bool:
    """Is the file as the last init left it?"""
    return raw is not None and bool(recorded) and store.sha256_hex(raw) == recorded["after_sha256"]


def _is_earlier_server(old: dict, target: Target) -> bool:
    """A server entry written before ``tools`` was part of it: safe to replace."""
    return any(entry.server_name and old["server_name"] == entry.server_name
               and old["value"] == {key: entry.value[key] for key in ("type", "command", "args")}
               for entry in target.entries)


def _plan(target: Target, recorded: dict | None) -> dict:
    """Work out one file's change without writing anything."""
    raw = target.path.read_bytes() if target.path.exists() else None
    if target.kind == "block":
        return _plan_block(target, raw, recorded)
    plan = {"target": target, "raw": raw, "after": raw, "entries": [], "created": False}
    if raw is None:
        return _fresh(target, raw)

    text, value = _parse(raw, target.path)
    earlier = _recorded_entries(recorded)
    wanted_values = [entry.value for entry in target.entries]
    outdated = [old for old in earlier if old["value"] not in wanted_values
                and _holds(value, _entry_of(old), target.path)]
    for old in outdated:
        if _is_earlier_server(old, target) and recorded["created"] and _untouched(raw, recorded):
            return _fresh(target, raw)
        removed = _text_removal(text, _entry_of(old), old["snippet"]) if _is_earlier_server(old, target) else None
        if removed is None:
            raise InstallError(
                f"{target.path} holds an entry from an earlier init with different settings, "
                "interpreter or state directory; run 'uninstall' first"
            )
        text, value = removed, json.loads(removed)
    kept = [old for old in earlier if old["value"] in wanted_values
            and _holds(value, _entry_of(old), target.path)]
    added = []
    for entry in target.entries:
        if not _holds(json.loads(text), entry, target.path):
            text, record = _add_entry(text, entry, target.path)
            added.append(record)
    if not added:
        return plan
    bom = raw[:3] if raw.startswith(b"\xef\xbb\xbf") else b""
    return {**plan, "after": bom + text.encode("utf-8"), "entries": kept + added}


# --------------------------------------------------------------------------- text files

def _decode(raw: bytes, path: Path) -> str:
    """The text of a file, byte order mark included, so that encoding it gives the bytes back."""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise InstallError(f"{path} is not UTF-8 text, so it was left alone") from error


def _lf(text: str) -> str:
    return text.replace("\r\n", "\n")


def _cut(text: str, snippet: str) -> str | None:
    """``text`` without the inserted snippet, or None. Line endings may have been converted."""
    unix = _lf(snippet)
    for variant in (snippet, unix, unix.replace("\n", "\r\n")):
        if variant and text.count(variant) == 1:
            before, after = text.split(variant)
            if before and after and not before.endswith("\n"):
                before += "\r\n" if "\r\n" in variant else "\n"
            return before + after
    return None


def _plan_block(target: Target, raw: bytes | None, recorded: dict | None) -> dict:
    """Append the marked block; other text is never changed."""
    plan = {"target": target, "raw": raw, "after": raw, "created": False, "snippet": None}
    if raw is None:
        snippet = target.text + "\n"
        return {**plan, "after": snippet.encode("utf-8"), "created": True, "snippet": snippet}
    text = _decode(raw, target.path)
    if agents.BLOCK_START in text:
        if target.text in _lf(text):
            return plan
        without = _cut(text, recorded["snippet"]) if recorded else None
        if without is None or agents.BLOCK_START in without:
            raise InstallError(f"{target.path} holds a different kblayer block, so it was left alone")
        text = without
    newline = "\r\n" if "\r\n" in text else "\n"
    body = text.removeprefix("\ufeff")
    if not body or body.endswith(newline * 2):
        separator = ""
    else:
        separator = newline if body.endswith("\n") else newline * 2
    snippet = separator + target.text.replace("\n", newline) + newline
    return {**plan, "after": (text + snippet).encode("utf-8"), "snippet": snippet}


# --------------------------------------------------------------------------- the install record

def _read_record(state_dir: Path) -> dict:
    path = state_dir / RECORD_NAME
    return json.loads(path.read_text("utf-8")) if path.is_file() else {"projects": {}}


def _write_record(state_dir: Path, record: dict) -> None:
    """Save the record and keep the marker file in step with it."""
    marker = state_dir / MARKER_NAME
    path = state_dir / RECORD_NAME
    if record["projects"]:
        path.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
        marker.write_text("".join(f"{name}\n" for name in record["projects"]), encoding="utf-8")
    else:
        path.unlink(missing_ok=True)
        marker.unlink(missing_ok=True)


def _back_up(state_dir: Path, project: str, target: Target, raw: bytes) -> str:
    """Copy a file into the state directory before it is changed; never overwrites a backup."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder = state_dir / "backups" / store.digest(project)[:16]
    store.private_dir(folder)
    backup = folder / f"{target.path.name}.{stamp}.bak"
    backup.write_bytes(raw)
    return str(backup)


def _as_text(raw: bytes | None) -> str | None:
    return None if raw is None else raw.decode("utf-8", errors="replace")


# --------------------------------------------------------------------------- init

def is_installed(project_dir: Path | str, state_dir: Path | str) -> bool:
    """Has this state installed into the project?"""
    record = _read_record(Path(state_dir).resolve())
    return _recorded_name(record, Path(project_dir).resolve()) in record["projects"]


def _recorded_name(record: dict, project_dir: Path) -> str:
    """The name under which the record holds a project, however it is spelled now."""
    project = store.posix(project_dir)
    if project in record["projects"]:
        return project
    return next((name for name in record["projects"] if store.same_file(name, project)), project)


def _missing_folders(path: Path, project_dir: Path) -> list[str]:
    """The folders below the project that writing ``path`` creates, deepest first."""
    return [str(folder) for folder in path.parents
            if project_dir in folder.parents and not folder.exists()]


def _record_file(plan: dict, previous: dict | None, project_dir: Path) -> dict:
    """What uninstall needs to know about one changed file; ``backup`` is filled in by the caller."""
    target, raw = plan["target"], plan["raw"]
    untouched = _untouched(raw, previous)
    folders = _missing_folders(target.path, project_dir)
    earlier = (previous or {}).get("created_folders", [])
    record = {
        "path": str(target.path),
        "kind": target.kind,
        "created": plan["created"] or (untouched and previous["created"]),
        "created_folder": str(target.path.parent) in folders or bool((previous or {}).get("created_folder")),
        "created_folders": [*folders, *(folder for folder in earlier if folder not in folders)],
        "before_sha256": previous["before_sha256"] if untouched else None if raw is None else store.sha256_hex(raw),
        "after_sha256": store.sha256_hex(plan["after"]),
        "backup": None,
    }
    if target.kind == "json":
        record["entries"] = plan["entries"]
    else:
        record["snippet"] = plan["snippet"]
    return record


def init(
    project_dir: Path | str,
    state_dir: Path | str,
    roots: list[Path | str],
    *,
    agent: str = "claude-code",
    dry_run: bool = False,
) -> dict:
    """Add the hooks, the server and the instructions to a project. Running it twice changes nothing more."""
    if agent != "claude-code":
        raise InstallError(f"agent {agent!r} is not supported; only 'claude-code' is")
    project_dir, state_dir = Path(project_dir).resolve(), Path(state_dir).resolve()
    if not project_dir.is_dir():
        raise InstallError(f"project {project_dir} is not a folder")
    store.assert_outside_roots(state_dir, [project_dir, *roots])

    record = _read_record(state_dir)
    project = _recorded_name(record, project_dir)
    recorded_files = record["projects"].get(project, {}).get("files", {})
    # Every file is planned before any is written.
    plans, notes = [], []
    for wanted in _targets(project_dir, state_dir):
        try:
            plans.append(_plan(wanted, recorded_files.get(wanted.name)))
        except InstallError as error:
            if not wanted.optional:
                raise
            notes.append(f"{error}.")
    if passed_over := agents.passed_over(project_dir):
        notes.append(passed_over)
    changes = [plan for plan in plans if plan["after"] != plan["raw"]]

    if not dry_run:
        store.private_dir(state_dir)
        files = dict(recorded_files)
        for plan in changes:
            wanted, raw = plan["target"], plan["raw"]
            files[wanted.name] = _record_file(plan, recorded_files.get(wanted.name), project_dir)
            if raw is not None:
                files[wanted.name]["backup"] = _back_up(state_dir, project, wanted, raw)
        record["projects"][project] = {
            "agent": agent,
            "roots": [store.posix(root) for root in roots], "files": files,
        }
        _write_record(state_dir, record)
        for plan in changes:
            plan["target"].path.parent.mkdir(parents=True, exist_ok=True)
            plan["target"].path.write_bytes(plan["after"])

    return {
        "ok": True,
        "dry_run": dry_run,
        "project": project,
        "state_dir": store.posix(state_dir),
        "files": [
            {
                "path": store.posix(plan["target"].path),
                "changed": plan["after"] != plan["raw"],
                "before": _as_text(plan["raw"]),
                "after": _as_text(plan["after"]),
            }
            for plan in plans
        ],
        "notes": notes,
        "next_steps": [
            "Run 'scan' for the roots if no scan exists yet.",
            "Open the project in your agent, trust it and approve the server 'kblayer' when you are asked. "
            "'doctor' checks that the server answers. Claude Code's hooks apply to running sessions.",
            "The entries hold paths of this machine. Review them before committing the files.",
        ],
    }


# --------------------------------------------------------------------------- uninstall

def _without_entry(value: dict, entry: Entry) -> bool:
    """Remove the entry from a parsed file, with containers that init added and this empties."""
    parents, current = [], value
    for key in entry.keys:
        if not isinstance(current, dict) or key not in current:
            return False
        parents.append((current, key))
        current = current[key]
    if entry.server_name:
        if not isinstance(current, dict) or current.get(entry.server_name) != entry.value:
            return False
        del current[entry.server_name]
    else:
        if not isinstance(current, list) or entry.value not in current:
            return False
        current.remove(entry.value)
    for parent, key in reversed(parents[entry.existing:]):
        if parent[key]:
            break
        del parent[key]
    return True


def _text_removal(text: str, entry: Entry, snippet: str | None) -> str | None:
    """Cut out exactly the inserted text, or None when that is not possible."""
    if not snippet or text.count(snippet) != 1:
        return None
    remaining = text.replace(snippet, "")
    try:
        value = json.loads(remaining)
    except ValueError:
        return None
    return None if _without_entry(value, entry) else remaining


def _plan_text_removal(file: dict, path: Path, raw: bytes) -> dict:
    """Removal from a text file that init wrote into or created."""
    if file["created"] and store.sha256_hex(raw) == file["after_sha256"]:
        return {"action": "deleted", "path": path, "message": "init had created this file."}
    text = _decode(raw, path)
    remaining = _cut(text, file["snippet"])
    if remaining is None:
        return {"action": "not_found", "path": path, "incomplete": True,
                "message": "What init added is gone or was edited by hand, so the file was left alone."}
    if file["created"] and not remaining.strip():
        return {"action": "deleted", "path": path, "message": "init had created this file."}
    after = remaining.encode("utf-8")
    message = ("The file is byte-identical to before init." if store.sha256_hex(after) == file["before_sha256"]
               else "Only the inserted text was removed; later edits were kept.")
    return {"action": "restored", "path": path, "after": after, "message": message}


def _plan_removal(file: dict) -> dict:
    """Decide what happens to one file: ``after`` is its new content, None means delete it."""
    path = Path(file["path"])
    if not path.is_file():
        return {"action": "missing", "path": path, "message": "The file no longer exists."}
    raw = path.read_bytes()
    if file.get("kind", "json") != "json":
        return _plan_text_removal(file, path, raw)
    if file["created"] and store.sha256_hex(raw) == file["after_sha256"]:
        return {"action": "deleted", "path": path, "message": "init had created this file."}
    text, _ = _parse(raw, path)
    bom = raw[:3] if raw.startswith(b"\xef\xbb\xbf") else b""

    # Newest first: a later entry may stand inside the text that an earlier one inserted.
    gone, by_structure = 0, []
    recorded = _recorded_entries(file)
    for old in reversed(recorded):
        entry = _entry_of(old)
        if not _without_entry(json.loads(text), entry):
            gone += 1
            continue
        remaining = _text_removal(text, entry, old["snippet"])
        if remaining is None:
            by_structure.append(entry)
        else:
            text = remaining
    if gone == len(recorded):
        return {
            "action": "not_found", "path": path, "incomplete": True,
            "message": "The entries are gone or were edited by hand, so the file was left alone.",
        }
    left = " An entry that is gone or was edited by hand was left alone." if gone else ""
    if not by_structure:
        after = bom + text.encode("utf-8")
        exact = store.sha256_hex(after) == file["before_sha256"]
        message = (
            "The file is byte-identical to before init." if exact
            else "Only the inserted text was removed; later edits were kept." + left
        )
        return {"action": "restored", "path": path, "after": after, "message": message,
                "incomplete": bool(gone)}

    value = json.loads(text)
    for entry in by_structure:
        _without_entry(value, entry)
    if file["created"] and not value:
        return {"action": "deleted", "path": path, "message": "init had created this file."}
    newline = "\r\n" if "\r\n" in text else "\n"
    rendered = json.dumps(value, indent=2, ensure_ascii=False).replace("\n", newline) + newline
    return {
        "action": "rewritten", "path": path, "after": bom + rendered.encode("utf-8"),
        "incomplete": bool(gone),
        "message": "The file was edited around an entry, so it was written again with new formatting."
                   + left,
    }


def _remove_folders(files: list[dict]) -> None:
    """Remove the folders that init created and that are empty now, the deepest first."""
    created = {Path(folder) for file in files for folder in file.get("created_folders", [])}
    # Records of the first version say only that the file's own folder was created.
    created |= {Path(file["path"]).parent for file in files if file.get("created_folder")}
    for folder in sorted(created, key=lambda path: len(path.parts), reverse=True):
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()


def uninstall(project_dir: Path | str, state_dir: Path | str, *, dry_run: bool = False) -> dict:
    """Remove exactly what ``init`` added to a project. The index and trace are kept."""
    project_dir, state_dir = Path(project_dir).resolve(), Path(state_dir).resolve()
    record = _read_record(state_dir)
    project = _recorded_name(record, project_dir)
    installed = record["projects"].get(project)
    if installed is None:
        return {
            "ok": True, "dry_run": dry_run, "project": project, "files": [],
            "message": "Nothing to remove: init is not recorded for this project.",
        }
    # Every file is planned before any is written.
    plans = [(file, _plan_removal(file)) for file in installed["files"].values()]
    if not dry_run:
        for file, plan in plans:
            if plan["action"] == "deleted":
                plan["path"].unlink()
            elif "after" in plan:
                plan["path"].write_bytes(plan["after"])
        _remove_folders([file for file, _ in plans])
        del record["projects"][project]
        _write_record(state_dir, record)
    complete = not any(plan.get("incomplete") for _, plan in plans)
    return {
        "ok": complete,
        "dry_run": dry_run,
        "project": project,
        "files": [
            {"path": store.posix(plan["path"]), "action": plan["action"], "message": plan["message"]}
            for _, plan in plans
        ],
        "message": "Entries removed." if complete else "Some entries need to be removed by hand.",
    }


# --------------------------------------------------------------------------- doctor

def _check(name: str, status: str, message: str) -> dict:
    return {"name": name, "status": status, "message": message}


def _check_runtime() -> list[dict]:
    version = ".".join(str(part) for part in sys.version_info[:3])
    python_ok = sys.version_info >= (3, 12)
    results = [_check(
        "python", "ok" if python_ok else "problem",
        f"Python {version} is in use." if python_ok else f"Python {version} is too old; 3.12 is needed.",
    )]
    results.append(_check("sqlite", "ok", f"SQLite {sqlite3.sqlite_version} is in use."))
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("CREATE VIRTUAL TABLE probe USING fts5(text)")
        results.append(_check("fts5", "ok", "SQLite full-text search (FTS5) is available."))
    except sqlite3.OperationalError as error:
        results.append(_check("fts5", "problem", f"SQLite full-text search (FTS5) is missing: {error}."))
    finally:
        conn.close()
    return results


def _open_existing(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path), timeout=5)
    conn.row_factory = sqlite3.Row
    return conn


def _check_scan(state_dir: Path) -> dict:
    path = state_dir / "index.sqlite"
    if not path.is_file():
        return _check("scan", "problem", "There is no index yet; run 'scan'.")
    conn = _open_existing(path)
    try:
        row = conn.execute(
            "SELECT scan_id, finished_at FROM scan WHERE finished_at IS NOT NULL "
            "ORDER BY scan_id DESC LIMIT 1"
        ).fetchone()
    except sqlite3.DatabaseError as error:
        return _check("scan", "problem", f"The index cannot be read: {error}.")
    finally:
        conn.close()
    if row is None:
        return _check("scan", "problem", "No scan has finished yet; run 'scan'.")
    finished = datetime.fromisoformat(row["finished_at"])
    hours = int((datetime.now(timezone.utc) - finished).total_seconds() // 3600)
    message = f"Scan {row['scan_id']} finished at {row['finished_at']}, {hours} hours ago."
    if hours >= OLD_SCAN_HOURS:
        return _check("scan", "warning", message + " Files may have changed since; scan again.")
    return _check("scan", "ok", message)


def _check_text(target: Target) -> dict:
    """Is the instruction block in place?"""
    text = _lf(target.path.read_bytes().decode("utf-8", errors="replace")) if target.path.is_file() else ""
    if target.text in text:
        passed_over = agents.passed_over(target.path.parent)
        return _check(target.name, "warning" if passed_over else "ok", " ".join(
            filter(None, (f"The instruction block is present in {target.path}.", passed_over))))
    return _check(target.name, "warning", f"The instruction block is not in {target.path} as init writes it; run 'init'.")


def _check_server(server: Target, state_dir: Path, project_dir: Path) -> dict:
    """Run the server as ``.mcp.json`` says. Only an entry equal to ours is ever started."""
    if not (state_dir / "index.sqlite").is_file():
        return _check("server", "warning", "The server was not tried, because there is no index yet.")
    value = server.entries[0].value
    ok, message = agents.server_check(value["command"], value["args"], project_dir)
    return _check("server", "ok" if ok else "problem", message)


def _check_entry(target: Target) -> dict:
    """Is the entry for this state directory present in the project's file?"""
    label = "hook configuration" if target.name == "settings" else "MCP server"
    if not target.path.is_file():
        return _check(target.name, "warning", f"The {label} is not in place: {target.path} does not exist.")
    try:
        _, value = _parse(target.path.read_bytes(), target.path)
        held = [_holds(value, entry, target.path) for entry in target.entries]
        present = all(held)
    except InstallError as error:
        return _check(target.name, "problem", f"{error}.")
    if present and target.name == "settings" and value.get("disableAllHooks") is True:
        return _check(target.name, "problem", f"The hooks are configured, but {target.path} disables all hooks.")
    if present:
        return _check(target.name, "ok", f"The {label} is present in {target.path}.")
    if target.name == "settings" and held[:2] == [True, True]:
        return _check(target.name, "warning", f"The hooks in {target.path} are from an earlier init: calls of the "
                      "kb_ tools are not joined with the agent's own reads. Run 'init'.")
    return _check(
        target.name, "warning",
        f"The {label} for this interpreter and state directory is not in {target.path}; run 'init'.",
    )


def _default_verify_chain(conn: sqlite3.Connection) -> tuple[bool, int, int | None]:
    from kblayer import trace

    return trace.verify_chain(conn)


def _check_trace(state_dir: Path, verify_chain: Any) -> dict:
    path = state_dir / "trace.sqlite"
    if not path.is_file():
        return _check("trace", "warning", "Nothing has been recorded in the trace yet.")
    conn = _open_existing(path)
    try:
        ok, checked, first_bad = verify_chain(conn)
    except Exception as error:  # noqa: BLE001 - doctor reports, it does not fail
        return _check("trace", "problem", f"The trace could not be checked: {error}.")
    finally:
        conn.close()
    if not ok:
        return _check("trace", "problem", f"The trace chain breaks at row {first_bad}.")
    return _check("trace", "ok", f"The trace chain is consistent over {checked} rows.")


def doctor(project_dir: Path | str, state_dir: Path | str, *, verify_chain: Any = None) -> dict:
    """Report the state of an installation without changing any file of the project.

    The server is started once, and that call of ``kb_status`` is recorded in the trace.

    ``verify_chain`` replaces ``trace.verify_chain`` in tests.
    """
    project_dir, state_dir = Path(project_dir).resolve(), Path(state_dir).resolve()
    checks = _check_runtime()
    if state_dir.is_dir():
        checks.append(_check("state_dir", "ok", f"The state directory is {state_dir}."))
    else:
        checks.append(_check("state_dir", "problem", f"The state directory {state_dir} does not exist."))
    checks.append(_check_scan(state_dir))
    wanted = _targets(project_dir, state_dir)
    checks.extend(_check_entry(one) if one.kind == "json" else _check_text(one) for one in wanted)
    checks.append(_check_trace(state_dir, verify_chain or _default_verify_chain))
    server = next(one for one in wanted if one.name == "mcp")
    if any(check["name"] == "mcp" and check["status"] == "ok" for check in checks):
        checks.append(_check_server(server, state_dir, project_dir))
    else:
        checks.append(_check("server", "warning", "The server was not tried, because its entry is not in place."))
    return {"ok": all(check["status"] != "problem" for check in checks), "checks": checks}
