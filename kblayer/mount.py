"""One command from folders to a governed agent, safe to run again at any time.

Every run does the same: scan, take in what readers have written, scan again when that added
something, write the list of what is still unread, install into a project when one is named, and say
what to do next. State that is already there is used, so an interrupted run is simply repeated.

Everything is written below the state folder, which must lie outside every scanned folder. The only
exception is the installation, and it is refused when the project is itself scanned.

    STATE/reading/INSTRUCTIONS.md, worklist.json, packets/, pages/     what to read
    STATE/reading/out/<reader>/*.jsonl                                 what readers wrote
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable, Iterable
from contextlib import closing
from pathlib import Path

from kblayer import api, install, pipeline, readings, store, verdicts

READING, OUT = "reading", "out"
#: The reader of files that lie directly in ``out``.
UNNAMED = "unnamed reader"


def recorded_roots(state_dir: Path) -> list[Path]:
    """The folders of the earlier scans of this state."""
    if not (state_dir / "index.sqlite").is_file():
        return []
    with closing(store.open_index(state_dir)) as conn:
        return [Path(row["path"]) for row in conn.execute("SELECT path FROM root ORDER BY root_id")]


def _import_all(conn: sqlite3.Connection, out: Path) -> tuple[list[dict], list[dict]]:
    """Import every file below ``out``. (what was new, what could not be read)."""
    new, failed = [], []
    for path in sorted(out.rglob("*.jsonl")):
        relative = path.relative_to(out)
        reader = relative.parts[0] if len(relative.parts) > 1 else UNNAMED
        try:
            done = readings.import_file(conn, path, reader)
        except (OSError, ValueError) as error:
            failed.append({"file": relative.as_posix(), "problem": verdicts.one_line(str(error), 200)})
            continue
        if not done["already_imported"]:
            new.append({"file": relative.as_posix(), "reader": done["reader"], "accepted": done["accepted"],
                        "refused": done["rejected"], "refused_by_reason": done["rejected_by_reason"]})
    return new, failed


def _is_below(path: Path, folders: Iterable[Path]) -> bool:
    return any(store.is_within(path, folder) for folder in folders)


def mount(roots: list[Path], state_dir: Path, project: Path | None = None, *,
          say: Callable[[str], None] = lambda text: None, after_scan: Callable[[], None] = lambda: None) -> dict:
    """Bring a state up to date and report. ``say`` gets a line before each longer step."""
    state_dir = state_dir.resolve()
    roots = [Path(root).resolve() for root in roots] or recorded_roots(state_dir)
    if not roots:
        raise ValueError("name the folders to mount; this state has none yet")
    missing = [store.posix(root) for root in roots if not root.is_dir()]
    if missing:
        raise ValueError(f"no such folder: {', '.join(missing)}")
    store.assert_outside_roots(state_dir, roots)
    known = recorded_roots(state_dir)
    # A folder of an earlier scan keeps its earlier spelling.
    roots = [next((old for old in known if store.same_file(old, root)), root) for root in roots]
    left_out = [store.posix(root) for root in known if root not in roots]
    if left_out:
        raise ValueError(f"this state also holds {', '.join(left_out)}; name all folders, or use another --state")

    result: dict = {"ok": True, "state": store.posix(state_dir), "roots": [store.posix(root) for root in roots]}

    def scan() -> bool:
        done = pipeline.run(state_dir, roots)
        result["ok"] = done["ok"]
        result["stages_not_completed"] = [name for name, stage in done["stages"].items() if stage["status"] != "completed"]
        after_scan()
        return done["ok"]

    say(f"Scanning {len(roots)} folder{'s' if len(roots) > 1 else ''} ...")
    complete = scan()
    folder = state_dir / READING
    store.private_dir(folder / OUT)
    with closing(store.open_index(state_dir)) as conn:
        if store.latest_scan_id(conn) is None:
            raise ValueError("the scan did not finish, so nothing was mounted; run 'kblayer scan' to see why")
        result["imported"], result["not_imported"] = _import_all(conn, folder / OUT)
    if any(entry["accepted"] for entry in result["imported"]):
        say("New readings were taken in. Scanning again so that they are used ...")
        complete = scan()
    with closing(store.open_index(state_dir)) as conn:
        say("Writing the list of what is still unread ...")
        result["unread"] = {key: value for key, value in readings.export(conn, folder).items() if key in ("files", "pages")}
        result["reading_folder"] = store.posix(folder)
        result["readings"] = readings.summary(conn)
        conn.commit()
        if project is not None:
            result["project"] = _install(Path(project).resolve(), state_dir, roots)
        result["status"] = api.status(conn)
    result["ok"] = complete and not result["not_imported"] and result.get("project", {}).get("ok", True)
    result["next"] = _next(result)
    return result


def _install(project: Path, state_dir: Path, roots: list[Path]) -> dict:
    """Add the hooks and the server, but never to a scanned folder."""
    shown = store.posix(project)
    if _is_below(project, roots):
        return {"ok": False, "project": shown, "message": "Not installed: the project is a scanned folder, and mount writes nothing "
                f"there. Name a project outside, or decide it yourself with: {command()} init --project DIR --state DIR ROOT..."}
    done = install.init(project, state_dir, roots)
    changed = [file["path"] for file in done["files"] if file["changed"]]
    message = f"added to {', '.join(changed)}." if changed else "it had the layer already."
    return {"ok": True, "project": shown, "files_changed": changed,
            "message": " ".join([message, *done.get("notes", [])])}


def command() -> str:
    """See ``store.command``."""
    return store.command()


def _next(result: dict) -> list[str]:
    """What a person does now: at most three steps, the same for every agent."""
    folder, unread = result["reading_folder"], result["unread"]
    state = f'--state {store.quoted(result["state"])}'
    again = f"run this again: {command()} mount {state}"
    again = f"Correct the reading files named above, then {again}" if result["not_imported"] else f"Then {again}"
    waiting = unread["files"] or unread["pages"]
    count = f"{unread['files']} source files and {unread['pages']} pages wait; until they are read the layer finds much less."
    ask = ("\"Read what kblayer has not read yet: call kb_read_next, hand in what the file states with kb_read_submit, "
           "and repeat until nothing is left.\"")
    project = result.get("project", {})
    if project.get("ok"):
        steps = [f"Open {project['project']} in your agent, trust it and approve the server 'kblayer' when asked. "
                 f'Check: {command()} doctor --project {store.quoted(project["project"])} {state}']
        if waiting:
            steps += [f"Tell the agent: {ask} ({count})", again]
        else:
            steps.append("Ask it: \"Which port does <one of your services> listen on? Give file and line.\"")
            steps.append(again)
    elif waiting:
        steps = [f"Have the files read: {count} Tell an agent that has this layer: {ask}\n"
                 f"In a shell: {command()} read-next {state}\n"
                 f"Or give a reader of your own {folder}/INSTRUCTIONS.md, {folder}/worklist.json and {folder}/packets "
                 f"(pages: {folder}/pages), and put its .jsonl files into {folder}/{OUT}/NAME-OF-THE-READER/",
                 again, f'Give an agent this layer: {command()} mount {state} --project "FOLDER OF ITS PROJECT"']
    else:
        steps = [f"Nothing is unread. After files have changed, {again[0].lower()}{again[1:]}",
                 f'Give an agent this layer: {command()} mount {state} --project "FOLDER OF ITS PROJECT"',
                 f"Look at what is known: {command()} overlay {state} --out FOLDER"]
    return steps[:3]


def as_text(result: dict) -> str:
    """The result for a person."""
    status, read = result["status"], result["readings"]
    covered = status["coverage"] if "coverage" in status else {}
    lines = [f"Mounted {len(result['roots'])} folders. State: {result['state']}"]
    if result["stages_not_completed"]:
        lines.append(f"NOT COMPLETE. These steps failed: {', '.join(result['stages_not_completed'])}")
    if covered:
        lines.append(f"Captured: {covered['files_captured']} files; {covered['entries_not_captured']} entries were left out.")
    if read:
        sources = read["files_with_reading"] + read["files_without_reading"]
        pages = read["pages_with_reading"] + read["pages_without_reading"]
        lines.append(f"Read: {read['files_with_reading']} of {sources} source files, {read['pages_with_reading']} of {pages} pages"
                     f" ({', '.join(verdicts.show_name(name) for name in read['readers'][:5])}).")
    else:
        lines.append(f"Read: nothing yet. {result['unread']['files']} source files and {result['unread']['pages']} pages wait.")
    for entry in result["imported"]:
        lines.append(f"Taken in: {verdicts.show_plain_path(entry['file'])}: {entry['accepted']} accepted, {entry['refused']} refused.")
    for entry in result["not_imported"]:
        lines.append(f"NOT taken in: {verdicts.show_plain_path(entry['file'])}: {entry['problem']}")
    shown = {kind: count for kind, count in status.get("findings_shown", {}).items() if kind != "values_match"}
    lines.append(f"Differences shown: {sum(shown.values())}"
                 + (f" ({', '.join(f'{kind}: {count}' for kind, count in shown.items())})." if shown else "."))
    if "statements" in status:
        lines.append(f"Values on pages: {status['statements']}. List the open ones: {command()} unchecked")
    if "project" in result:
        lines.append(f"Project {result['project']['project']}: {result['project']['message']}")
    lines += ["", "What next:", *(f"{number}. {step}".replace("\n", "\n   ") for number, step in enumerate(result["next"], start=1))]
    return "\n".join(lines) + "\n"
