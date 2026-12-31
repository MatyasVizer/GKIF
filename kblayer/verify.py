"""Consistency checks over the index.

These checks show that the stored records agree with each other. They do not show that a source
is true, that a link is right, or that no conflict was missed. Someone who can write the database
can also rewrite its hashes, so they find mistakes and partial edits, not a careful forger.
"""

from __future__ import annotations

import graphlib
import hashlib
import json
import sqlite3
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterator

from kblayer import redact, store

PASS = "pass"
FAIL = "fail"
NOTHING = "nothing to check"
MAX_ROWS = 10


@dataclass
class Tally:
    """Counts what a check looked at and keeps the first offending rows."""

    checked: int = 0
    offending_total: int = 0
    offending: list[dict] = field(default_factory=list)
    note: str = ""

    def bad(self, problem: str, **where: Any) -> None:
        self.offending_total += 1
        if len(self.offending) < MAX_ROWS:
            self.offending.append({"problem": problem, **where})


def ledger_digest(conn: sqlite3.Connection, scan_id: int) -> tuple[int, str]:
    """Entry count and digest over every ledger row of one scan.

    The pipeline stores both in the scan's event, so that a ledger row that is later added,
    removed or changed without an event can be noticed.
    """
    digest = hashlib.sha256()
    count = 0
    rows = conn.execute(
        "SELECT r.path AS root, i.path, i.state, i.kind, i.sha256 FROM item i "
        "LEFT JOIN root r USING (root_id) WHERE i.scan_id = ? ORDER BY i.root_id, i.path",
        (scan_id,),
    )
    for row in rows:
        digest.update(store.canonical_json(list(row)).encode("utf-8") + b"\n")
        count += 1
    return count, digest.hexdigest()


# --------------------------------------------------------------------------- ledger and bytes

def check_item_states(conn: sqlite3.Connection) -> Tally:
    """Every item has exactly one valid state, and the entries equal the sum by state."""
    tally = Tally()
    for row in conn.execute("SELECT scan_id, root_id, path, state, sha256 FROM item"):
        tally.checked += 1
        where = {"scan_id": row["scan_id"], "root_id": row["root_id"], "path": row["path"]}
        if row["state"] not in store.ITEM_STATES:
            tally.bad("state is not valid", state=row["state"], **where)
        if (row["state"] == "captured") != (row["sha256"] is not None):
            tally.bad("only captured items have a content hash, and all of them do", **where)
    marks = ", ".join("?" for _ in store.ITEM_STATES)
    counted = conn.execute(
        f"SELECT count(*) FROM item WHERE state IN ({marks})", store.ITEM_STATES
    ).fetchone()[0]
    if counted != tally.checked:
        tally.bad("entries do not equal the sum by state", entries=tally.checked, by_state=counted)
    for row in conn.execute(
        "SELECT scan_id, root_id, path, count(*) AS n FROM item "
        "GROUP BY scan_id, root_id, path HAVING n > 1"
    ):
        tally.bad("entry has more than one state", **dict(row))
    return tally


def check_ledger_events(conn: sqlite3.Connection) -> Tally:
    """The ledger of each scan still equals what its scan event recorded."""
    tally = Tally()
    recorded = set()
    for row in conn.execute("SELECT seq, payload FROM event WHERE kind = 'scan' ORDER BY seq"):
        payload = json.loads(row["payload"])
        if "ledger_digest" not in payload:
            continue
        scan_id = payload["scan_id"]
        recorded.add(scan_id)
        tally.checked += 1
        scan = conn.execute(
            "SELECT manifest_digest FROM scan WHERE scan_id = ?", (scan_id,)
        ).fetchone()
        if scan is None:
            tally.bad("the scan row is missing", seq=row["seq"], scan_id=scan_id)
            continue
        if scan["manifest_digest"] != payload["manifest_digest"]:
            tally.bad("the manifest digest changed", seq=row["seq"], scan_id=scan_id)
        entries, digest = ledger_digest(conn, scan_id)
        if digest != payload["ledger_digest"]:
            tally.bad(
                "the ledger rows changed after the scan was recorded",
                seq=row["seq"], scan_id=scan_id, entries_then=payload["entries"], entries_now=entries,
            )
    finished = {r[0] for r in conn.execute("SELECT scan_id FROM scan WHERE finished_at IS NOT NULL")}
    without_event = sorted(finished - recorded)
    if without_event:
        tally.note = f"finished scans without a scan event, not checked: {without_event[:MAX_ROWS]}"
    return tally


def check_blobs(conn: sqlite3.Connection) -> Tally:
    """Every captured item's blob exists and re-hashes to its key."""
    tally = Tally()
    stored_as = _stored_hashes(conn)
    rows = conn.execute(
        "SELECT i.sha256 AS sha, min(i.path) AS path, count(*) AS items, b.sha256 AS found, "
        "b.size, b.raw FROM item i LEFT JOIN blob b ON b.sha256 = i.sha256 "
        "WHERE i.state = 'captured' GROUP BY i.sha256"
    )
    for row in rows:
        tally.checked += row["items"]
        where = {"path": row["path"], "sha256": row["sha"]}
        if row["found"] is None:
            tally.bad("the captured bytes are missing", **where)
            continue
        try:
            data = zlib.decompress(row["raw"])
        except (zlib.error, TypeError) as error:
            tally.bad(f"the stored bytes cannot be read: {error}", **where)
            continue
        withheld = row["sha"] in stored_as      # then the bytes differ from the file's on purpose
        if store.sha256_hex(data) != stored_as.get(row["sha"], row["sha"]) or (
                not withheld and len(data) != row["size"]):
            tally.bad("the stored bytes do not match their hash or size", **where)
    return tally


def _has_redaction_table(conn: sqlite3.Connection) -> bool:
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'scan_redaction'"
                        ).fetchone() is not None


def _stored_hashes(conn: sqlite3.Connection) -> dict[str, str]:
    """Hash of the stored bytes, for each file from which secret-looking values were withheld."""
    if not _has_redaction_table(conn):
        return {}
    return {row["sha256"]: row["stored_sha256"] for row in conn.execute(
        "SELECT sha256, stored_sha256 FROM scan_redaction WHERE withheld > 0")}


def check_secrets_withheld(conn: sqlite3.Connection) -> Tally:
    """Every captured file was searched for secret-looking values by the present rules."""
    tally = Tally(note=f"rules version: {redact.RULES_VERSION}")
    searched = "NULL"
    if _has_redaction_table(conn):
        searched = "(SELECT s.rules_version FROM scan_redaction s WHERE s.sha256 = i.sha256)"
    for row in conn.execute(
        f"SELECT i.sha256, min(i.path) AS path, {searched} AS rules FROM item i "
        "WHERE i.state = 'captured' GROUP BY i.sha256"
    ):
        tally.checked += 1
        if row["rules"] is None:
            tally.bad("stored by an older version that did not withhold secrets; scan again to rebuild",
                      path=row["path"], sha256=row["sha256"])
        elif row["rules"] != redact.RULES_VERSION:
            tally.bad("searched by older rules; scan again to rebuild", path=row["path"],
                      sha256=row["sha256"], rules_version=row["rules"])
    return tally


def check_texts(conn: sqlite3.Connection) -> Tally:
    """Every captured blob has a decoded text, and that text equals its stored bytes."""
    tally = Tally()
    for row in conn.execute(
        "SELECT DISTINCT i.sha256 FROM item i LEFT JOIN doc_text d ON d.sha256 = i.sha256 "
        "WHERE i.state = 'captured' AND d.sha256 IS NULL"
    ):
        tally.checked += 1
        tally.bad("captured content has no decoded text", sha256=row["sha256"])
    for row in conn.execute(
        "SELECT d.doc_text_id, d.sha256, d.text, b.raw FROM doc_text d "
        "LEFT JOIN blob b ON b.sha256 = d.sha256"
    ):
        tally.checked += 1
        try:
            decoded = zlib.decompress(row["raw"]).decode("utf-8-sig")
        except (zlib.error, TypeError, UnicodeDecodeError) as error:
            tally.bad(f"the bytes behind this text cannot be read: {error}", doc_text_id=row["doc_text_id"])
            continue
        if decoded != row["text"]:
            tally.bad("the text differs from its captured bytes", doc_text_id=row["doc_text_id"])
    return tally


# --------------------------------------------------------------------------- passages and values

def _documents(conn: sqlite3.Connection) -> Iterator[tuple[int, str, list[sqlite3.Row]]]:
    """Each document text with its passages in order."""
    for doc in conn.execute("SELECT doc_text_id, text FROM doc_text ORDER BY doc_text_id"):
        passages = conn.execute(
            "SELECT * FROM passage WHERE doc_text_id = ? ORDER BY start_char", (doc["doc_text_id"],)
        ).fetchall()
        yield doc["doc_text_id"], doc["text"], passages


def check_tiling(conn: sqlite3.Connection) -> Tally:
    """Passages tile each document text with no gap or overlap."""
    tally = Tally()
    for doc_id, text, passages in _documents(conn):
        tally.checked += 1
        position = 0
        for order, passage in enumerate(passages):
            where = {"doc_text_id": doc_id, "passage_id": passage["passage_id"]}
            if passage["start_char"] != position:
                kind = "gap" if passage["start_char"] > position else "overlap"
                tally.bad(f"{kind} before this passage", expected_start=position, **where)
            if passage["end_char"] <= passage["start_char"]:
                tally.bad("the passage is empty or reversed", **where)
            if passage["ord"] != order:
                tally.bad("the passage is out of order", expected_ord=order, **where)
            position = passage["end_char"]
        if position != len(text):
            tally.bad(
                "the passages do not end where the text ends",
                doc_text_id=doc_id, passages_end=position, text_length=len(text),
            )
    return tally


def check_passage_text(conn: sqlite3.Connection) -> Tally:
    """Each passage's range hashes to its body, and each body's text hashes to its key."""
    tally = Tally()
    for row in conn.execute("SELECT body_hash, text FROM body"):
        tally.checked += 1
        if store.body_hash(row["text"]) != row["body_hash"]:
            tally.bad("the body text does not match its hash", body_hash=row["body_hash"])
    for doc_id, text, passages in _documents(conn):
        for passage in passages:
            tally.checked += 1
            part = text[passage["start_char"]:passage["end_char"]]
            if store.body_hash(part) != passage["body_hash"]:
                tally.bad(
                    "the passage range does not match its body",
                    doc_text_id=doc_id, passage_id=passage["passage_id"],
                )
    for row in conn.execute(
        "SELECT passage_id, body_hash FROM passage "
        "WHERE body_hash NOT IN (SELECT body_hash FROM body)"
    ):
        tally.bad("the passage's body is missing", **dict(row))
    return tally


def check_atom_text(conn: sqlite3.Connection) -> Tally:
    """Each atom's text equals its range in the body."""
    tally = Tally()
    for row in conn.execute(
        "SELECT a.atom_id, a.body_hash, a.raw, a.start, a.end, b.text FROM atom a "
        "LEFT JOIN body b ON b.body_hash = a.body_hash"
    ):
        tally.checked += 1
        where = {"atom_id": row["atom_id"], "body_hash": row["body_hash"]}
        if row["text"] is None:
            tally.bad("the atom's body is missing", **where)
        elif not 0 <= row["start"] < row["end"] or row["text"][row["start"]:row["end"]] != row["raw"]:
            tally.bad("the atom's text does not equal its range", **where)
    return tally


def check_atom_runs(conn: sqlite3.Connection) -> Tally:
    """Every body was processed by the extractor version in use, and its count is right."""
    tally = Tally()
    # Older versions legitimately lack rows for newer bodies, so only the latest version counts.
    latest = conn.execute(
        "SELECT extractor_version FROM atom_run ORDER BY rowid DESC LIMIT 1"
    ).fetchone()
    version = latest["extractor_version"] if latest else ""
    tally.note = f"extractor version: {version}" if latest else "no extractor run is recorded"
    for row in conn.execute(
        "SELECT b.body_hash, r.count AS recorded, "
        "(SELECT count(*) FROM atom a WHERE a.body_hash = b.body_hash AND a.extractor_version = ?) "
        "AS stored FROM body b LEFT JOIN atom_run r "
        "ON r.body_hash = b.body_hash AND r.extractor_version = ?",
        (version, version),
    ):
        tally.checked += 1
        if row["recorded"] is None:
            tally.bad("no extractor result for this body", body_hash=row["body_hash"])
        elif row["recorded"] != row["stored"]:
            tally.bad("the number of atoms differs from the extractor's count", **dict(row))
    return tally


# --------------------------------------------------------------------------- links and findings

def check_references(conn: sqlite3.Connection) -> Tally:
    """Every link endpoint and finding side exists."""
    tally = Tally()
    bodies = {row[0] for row in conn.execute("SELECT body_hash FROM body")}
    blobs = {row[0] for row in conn.execute("SELECT sha256 FROM blob")}
    for row in conn.execute("SELECT link_id, level, a_id, b_id FROM link"):
        tally.checked += 1
        known = blobs if row["level"] == "doc" else bodies
        for side in ("a_id", "b_id"):
            if row[side] not in known:
                tally.bad("the link endpoint is missing", link_id=row["link_id"], side=side, id=row[side])
    for row in conn.execute("SELECT finding_id, left_hash, right_hash FROM finding"):
        tally.checked += 1
        for side in ("left_hash", "right_hash"):
            absent_by_design = side == "right_hash" and row[side] == ""
            if not absent_by_design and row[side] not in bodies:
                tally.bad("the finding side is missing", finding_id=row["finding_id"], side=side, id=row[side])
    return tally


def _strings(value: Any) -> Iterator[str]:
    """Every key and string value inside a JSON value."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)


def _names_a_declaration(evidence: Any, declaration_ids: set[int]) -> bool:
    """True when link evidence cites an existing declaration row or a front-matter key."""
    if not isinstance(evidence, dict):
        return False
    for key in ("decl_id", "declaration_id"):
        if key in evidence:
            return evidence[key] in declaration_ids
    words = (text.lower().replace("_", "").replace("-", "").replace(" ", "") for text in _strings(evidence))
    return any(word == "frontmatter" for word in words)


def check_declared_basis(conn: sqlite3.Connection) -> Tally:
    """No link is called declared without a declaration or front matter behind it."""
    tally = Tally()
    declaration_ids = {row[0] for row in conn.execute("SELECT decl_id FROM declaration")}
    for row in conn.execute("SELECT link_id, relation, basis, evidence_json FROM link"):
        tally.checked += 1
        if row["basis"] == "inferred":
            if row["relation"] == "declared_source":
                tally.bad("an inferred link claims a declared source", link_id=row["link_id"])
            continue
        try:
            evidence = json.loads(row["evidence_json"])
        except ValueError:
            evidence = None
        if not _names_a_declaration(evidence, declaration_ids):
            tally.bad("a declared link cites no declaration or front matter", link_id=row["link_id"])
    return tally


def check_no_cycle(conn: sqlite3.Connection) -> Tally:
    """Declared derivation has no cycle."""
    tally = Tally(note="at most one cycle per level is shown")
    graphs: dict[str, dict[str, set[str]]] = {level: {} for level in store.LINK_LEVELS}
    for row in conn.execute(
        "SELECT level, a_id, b_id, direction FROM link "
        "WHERE basis = 'declared' AND direction <> 'unknown'"
    ):
        tally.checked += 1
        derived, source = row["a_id"], row["b_id"]
        if row["direction"] == "b_from_a":
            derived, source = source, derived
        graphs[row["level"]].setdefault(derived, set()).add(source)
    for level, graph in graphs.items():
        try:
            graphlib.TopologicalSorter(graph).prepare()
        except graphlib.CycleError as error:
            tally.bad("declared derivation runs in a circle", level=level, cycle=error.args[1][:MAX_ROWS])
    return tally


def check_event_chain(conn: sqlite3.Connection) -> Tally:
    """The event chain is consistent."""
    ok, checked, first_bad = store.verify_event_chain(conn)
    tally = Tally(checked=checked, note="removal of the newest events cannot be noticed from here")
    if not ok:
        tally.checked += 1
        tally.bad("the chain breaks at this event", seq=first_bad)
    return tally


# --------------------------------------------------------------------------- trace and alerts

def _state_dir(conn: sqlite3.Connection) -> Path | None:
    """The folder of the open index; None for an index in memory."""
    file = next(row[2] for row in conn.execute("PRAGMA database_list") if row[1] == "main")
    return Path(file).parent if file else None


def check_trace_chain(conn: sqlite3.Connection) -> Tally:
    """The exposure trace beside the index is consistent."""
    state_dir = _state_dir(conn)
    path = state_dir / "trace.sqlite" if state_dir else None
    if path is None or not path.is_file():
        return Tally(note="no trace has been recorded")
    from kblayer import trace

    trace_conn = sqlite3.connect(str(path), timeout=30)
    trace_conn.row_factory = sqlite3.Row
    try:
        ok, checked, first_bad = trace.verify_chain(trace_conn)
    finally:
        trace_conn.close()
    tally = Tally(checked=checked, note="removal of the newest rows cannot be noticed from here")
    if not ok:
        tally.checked += 1
        tally.bad("the trace chain breaks at this row", seq=first_bad)
    return tally


def check_alerts(conn: sqlite3.Connection) -> Tally:
    """Every alert refers to a stored finding whose places hold its passages."""
    from kblayer import alerts, verdicts

    scan_id = store.latest_scan_id(conn)
    tally = Tally()
    if scan_id is None:
        return tally
    for alert in alerts.collect(conn)["alerts"]:
        tally.checked += 1
        finding_id = alert["finding_id"]
        row = conn.execute("SELECT left_hash, right_hash FROM finding WHERE finding_id = ?",
                           (finding_id,)).fetchone()
        if row is None:
            tally.bad("the finding does not exist", finding_id=finding_id)
            continue
        for side in ("left", "right"):
            body_hash, place = row[f"{side}_hash"], alert[side] or {}
            if not body_hash:
                continue
            found = any(
                (p.root_id, p.path) == (place.get("root_id"), place.get("path"))
                and p.start_line <= (place.get("line") or p.start_line) <= p.end_line
                for p in verdicts.places_of(conn, scan_id, body_hash))
            if not found:
                tally.bad("the passage is not at the stated place", finding_id=finding_id, side=side,
                          path=place.get("path"), line=place.get("line"))
    return tally


# --------------------------------------------------------------------------- recomputation

_FINDING_ROWS = (
    "SELECT finding_id, type, left_hash, right_hash, detail_json, detector, display FROM finding"
)


def _default_compare(conn: sqlite3.Connection) -> dict:
    """Rerun the stages that write findings after revisions, in pipeline order."""
    from kblayer import compare

    result = compare.run(conn)
    try:
        from kblayer import conformance
    except ImportError:
        return result
    conformance.run(conn)
    return result


def _rebuild_revisions(conn: sqlite3.Connection) -> None:
    """Rerun the revisions stage if this build has one."""
    try:
        from kblayer import revisions
    except ImportError:
        return
    revisions.build(conn)


def _recompute_check(compare_run: Callable[[sqlite3.Connection], Any]) -> Callable[[sqlite3.Connection], Tally]:
    """Build the check that reruns the comparison and compares the findings.

    It works on an in-memory copy instead of a rolled-back transaction, because a stage may
    commit by itself, which would make the rollback useless.
    """

    def check(conn: sqlite3.Connection) -> Tally:
        stored = {row["finding_id"]: tuple(row) for row in conn.execute(_FINDING_ROWS)}
        copy = sqlite3.connect(":memory:")
        try:
            conn.backup(copy)
            copy.row_factory = sqlite3.Row
            copy.execute("DELETE FROM finding")
            copy.commit()
            # Findings come from two stages, in pipeline order: revisions, then the comparison.
            # Rerunning only the comparison reported every revision finding as not reproducible
            # (found by the revisions team; fixed by the lead at integration).
            _rebuild_revisions(copy)
            compare_run(copy)
            again = {row["finding_id"]: tuple(row) for row in copy.execute(_FINDING_ROWS)}
        finally:
            copy.close()
        tally = Tally(checked=len(stored.keys() | again.keys()))
        for finding_id in sorted(stored.keys() | again.keys()):
            if finding_id not in again:
                tally.bad("stored, but not produced again", finding_id=finding_id)
            elif finding_id not in stored:
                tally.bad("produced again, but not stored", finding_id=finding_id)
            elif stored[finding_id] != again[finding_id]:
                tally.bad("produced again with different content", finding_id=finding_id)
        return tally

    return check


def check_readings(conn: sqlite3.Connection) -> Tally:
    """Accepted readings still stand in the stored text, and each import has its event."""
    from kblayer import readings

    tally = Tally()
    for role in readings.ROLES.values():
        current = readings.current(conn, role)
        tally.checked += len(current) + current.no_longer_there
        if current.no_longer_there:
            tally.bad("readings whose text is no longer at its line", role=role, count=current.no_longer_there)
    events = {}
    for row in conn.execute("SELECT seq, payload FROM event WHERE kind = 'readings_import' ORDER BY seq"):
        payload = json.loads(row["payload"])
        events[payload["import_id"]] = payload
    for row in conn.execute("SELECT * FROM readings_import ORDER BY rowid").fetchall():
        tally.checked += 1
        event = events.pop(row["import_id"], None)
        if event is None:
            tally.bad("an import has no event in the chain", import_id=row["import_id"])
            continue
        accepted = conn.execute("SELECT COUNT(*) FROM readings_fact WHERE import_id = ?", (row["import_id"],)).fetchone()[0]
        if (event["reader"], event["file_digest"], event["accepted"]) != (row["reader"], row["file_digest"], accepted):
            tally.bad("an import differs from its event", import_id=row["import_id"])
    for import_id in events:
        tally.bad("an event names an import that is not stored", import_id=import_id)
    return tally


def _has_readings(conn: sqlite3.Connection) -> bool:
    """Whether readings were ever imported; without them the check is left out of the result."""
    from kblayer import readings

    return readings.any_imported(conn) or conn.execute(
        "SELECT 1 FROM event WHERE kind = 'readings_import' LIMIT 1").fetchone() is not None


# --------------------------------------------------------------------------- running the checks

CHECKS: tuple[tuple[str, Callable[[sqlite3.Connection], Tally]], ...] = (
    ("item_states", check_item_states),
    ("ledger_matches_scan_events", check_ledger_events),
    ("captured_bytes", check_blobs),
    ("secrets_withheld", check_secrets_withheld),
    ("decoded_text", check_texts),
    ("passages_tile_text", check_tiling),
    ("passage_text", check_passage_text),
    ("atom_text", check_atom_text),
    ("atom_runs", check_atom_runs),
    ("references_exist", check_references),
    ("declared_basis", check_declared_basis),
    ("declared_derivation_acyclic", check_no_cycle),
    ("event_chain", check_event_chain),
    ("trace_chain", check_trace_chain),
    ("alerts_resolve", check_alerts),
)


def _run_check(conn: sqlite3.Connection, name: str, check: Callable[[sqlite3.Connection], Tally]) -> dict:
    """Run one check. A check that cannot run counts as failed, with the reason."""
    try:
        tally = check(conn)
    except Exception as error:  # noqa: BLE001 - verify never raises
        tally = Tally()
        tally.bad(f"the check could not run: {type(error).__name__}: {error}")
    if tally.offending_total:
        result = FAIL
    else:
        result = PASS if tally.checked else NOTHING
    return {
        "name": name,
        "about": " ".join((check.__doc__ or "Stored findings are produced again.").split("\n")[0].split()),
        "result": result,
        "checked": tally.checked,
        "offending_total": tally.offending_total,
        "offending": tally.offending,
        "note": tally.note,
    }


def run(
    conn: sqlite3.Connection,
    *,
    recompute: bool = False,
    compare_run: Callable[[sqlite3.Connection], Any] | None = None,
) -> dict:
    """Run every check and return the results; never raises on a failed check.

    ``compare_run`` replaces ``compare.run`` in tests.
    """
    checks = list(CHECKS)
    if _has_readings(conn):
        checks.append(("readings", check_readings))
    if recompute:
        checks.append(("findings_reproducible", _recompute_check(compare_run or _default_compare)))
    results = [_run_check(conn, name, check) for name, check in checks]
    counts = {kind: sum(r["result"] == kind for r in results) for kind in (PASS, FAIL, NOTHING)}
    return {
        "ok": counts[FAIL] == 0,
        "summary": f"{counts[PASS]} passed, {counts[FAIL]} failed, {counts[NOTHING]} had nothing to check",
        "limits": "These checks show that stored records agree with each other, "
                  "not that a source is true or that every conflict was found.",
        "recomputed": recompute,
        "checks": results,
    }
