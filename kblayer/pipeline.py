"""Run the build stages in the contract's order and report plainly what did not complete."""

from __future__ import annotations

import importlib
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping

from kblayer import store, verify


@dataclass(frozen=True)
class Stage:
    """One pipeline stage and the stages whose results it reads."""

    name: str
    module: str
    function: str
    needs: tuple[str, ...] = ()


#: A stage runs only when everything it needs completed. Running it on partial input would
#: write links or findings that look complete.
STAGES = (
    Stage("scan", "scan", "scan"),
    Stage("atoms", "atoms", "extract_all", ("scan",)),
    Stage("sketches", "pairing", "build_sketches", ("scan",)),
    Stage("sysmap", "sysmap", "build", ("scan",)),
    Stage("links", "pairing", "propose_links", ("atoms", "sketches", "sysmap")),
    Stage("revisions", "revisions", "build", ("scan", "links")),
    # Needs no revisions: it runs without them and then merely knows no versions.
    Stage("findings", "compare", "run", ("atoms", "sysmap", "links")),
    # Statements checked against the system map itself (owners, endpoints, ports, dependencies,
    # configuration values). Added by the lead at integration, after the comparison stage because
    # it hides findings the comparison already shows.
    Stage("conformance", "conformance", "run", ("sysmap", "links", "findings")),
)


def _load(stage: Stage) -> Callable[..., Any]:
    """Import a stage lazily, so one missing module fails one stage and not the package."""
    return getattr(importlib.import_module(f"kblayer.{stage.module}"), stage.function)


def _milliseconds_since(start_ns: int) -> int:
    return (time.perf_counter_ns() - start_ns) // 1_000_000


def _run_stage(
    conn: sqlite3.Connection, stage: Stage, override: Callable[..., Any] | None, roots: list[Path]
) -> dict:
    """Run one stage, committing on success and rolling back on failure."""
    start = time.perf_counter_ns()
    try:
        function = override or _load(stage)
        summary = function(conn, roots) if stage.name == "scan" else function(conn)
        conn.commit()
    except Exception as error:  # noqa: BLE001 - recorded in the result
        conn.rollback()
        return {
            "status": "failed",
            "ms": _milliseconds_since(start),
            "error": f"{type(error).__name__}: {error}",
        }
    return {"status": "completed", "ms": _milliseconds_since(start), "summary": summary}


def _append_scan_event(conn: sqlite3.Connection, scan_id: int, not_completed: list[str]) -> str:
    """Seal the scan's ledger in the event chain. Takes the write lock before reading the head."""
    conn.execute("BEGIN IMMEDIATE")
    row = conn.execute("SELECT manifest_digest FROM scan WHERE scan_id = ?", (scan_id,)).fetchone()
    entries, ledger_digest = verify.ledger_digest(conn, scan_id)
    event_hash = store.append_event(conn, "scan", {
        "scan_id": scan_id,
        "manifest_digest": row["manifest_digest"] if row else None,
        "entries": entries,
        "ledger_digest": ledger_digest,
        "stages_not_completed": not_completed,
    })
    conn.commit()
    return event_hash


def _check_roots(state_dir: Path, roots: list[Path]) -> None:
    if not roots:
        raise ValueError("no root given; name at least one folder to scan")
    for root in roots:
        if not Path(root).is_dir():
            raise ValueError(f"root {root} is not a folder")
    store.assert_outside_roots(state_dir, roots)


def run(
    state_dir: Path,
    roots: list[Path],
    *,
    stages: Mapping[str, Callable[..., Any]] | None = None,
) -> dict:
    """Scan the roots and build every derived table.

    ``stages`` maps a stage name to a stand-in, for tests. Raises ``ValueError`` before anything
    is created when a root is missing or contains the state directory.
    """
    roots = [Path(root) for root in roots]
    _check_roots(state_dir, roots)
    overrides = dict(stages or {})
    unknown = set(overrides) - {stage.name for stage in STAGES}
    if unknown:
        raise ValueError(f"unknown stages: {', '.join(sorted(unknown))}")

    start = time.perf_counter_ns()
    results: dict[str, dict] = {}
    conn = store.open_index(state_dir)
    try:
        for stage in STAGES:
            missing = [name for name in stage.needs if results[name]["status"] != "completed"]
            if missing:
                results[stage.name] = {
                    "status": "skipped",
                    "ms": 0,
                    "reason": f"needs {', '.join(missing)}, which did not complete",
                }
                continue
            results[stage.name] = _run_stage(conn, stage, overrides.get(stage.name), roots)

        not_completed = [name for name, result in results.items() if result["status"] != "completed"]
        scan_id = event_hash = None
        said = ""
        if results["scan"]["status"] == "completed":
            scan_id = results["scan"]["summary"]["scan_id"]
            event_hash = _append_scan_event(conn, scan_id, not_completed)
            from kblayer import readings    # imported late, as every stage is

            said = readings.sentence(conn)
    finally:
        conn.close()

    if not_completed:
        message = (
            f"Incomplete: {', '.join(not_completed)} did not complete. "
            "Results that depend on these stages may be missing or left over from an earlier scan."
        )
    else:
        message = "Every stage completed."
    return {
        "ok": not not_completed,
        "message": message,
        "not_completed": not_completed,
        "scan_id": scan_id,
        "event_hash": event_hash,
        **({"assisted_reading": said} if said else {}),
        "stages": results,
        "total_ms": _milliseconds_since(start),
    }
