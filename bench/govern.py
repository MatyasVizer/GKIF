"""The governed arms: status from the layer's public functions. Never reads the key.

    .venv-bench/Scripts/python.exe -m bench.govern check                       is the layer ready?
    .venv-bench/Scripts/python.exe -m bench.govern scan --track H --split dev
    .venv-bench/Scripts/python.exe -m bench.govern serve --track H --split dev

``scan`` builds the layer's state for a knowledge base folder. ``serve`` writes the passages of arms
G-notes and G-find with the layer's status, and a record of the alerts it raised.
"""

from __future__ import annotations

import argparse
import inspect
import json
import shutil
import sqlite3
import time
from pathlib import Path

from bench.common import (ALL_SPLITS, DATA, PROBLEM_VERDICTS, STATE, TOP_K, TRACKS, arms_of, hints_path, kb_dir, kb_name,
                          layer_roots, load_questions, read_json, served_path, write_json)
from bench.retrieve import read_text, split_front_matter


#: Fields of an ``api.find`` hit about its version, passed on as the layer returns them.
VERSION_FIELDS = ("version", "superseded", "latest", "version_order", "family_is_probable",
                  "same_text_in_versions")


class LayerNotReady(RuntimeError):
    """A part of the contract this harness needs is missing from the layer."""


def missing_parts() -> list[str]:
    """What the contract's second build promises and the installed layer does not have yet."""
    from kblayer import api, pipeline

    missing = []
    if "version" not in inspect.signature(api.find).parameters:
        missing.append("kblayer.api.find has no 'version' argument")
    for name in ("versions", "changes"):
        if not hasattr(api, name):
            missing.append(f"kblayer.api.{name} does not exist")
    if not any(stage.module == "revisions" for stage in pipeline.STAGES):
        missing.append("kblayer.pipeline does not run the revisions stage")
    return missing


def require_layer() -> None:
    if missing := missing_parts():
        raise LayerNotReady("The layer is not ready for the governed arms: " + "; ".join(missing))


# ---------------------------------------------------------------- scan

def state_dir(track: str, split: str) -> Path:
    return STATE / kb_name(track, split)


def scan(track: str, split: str) -> dict:
    """Build the state from nothing, so that it holds one scan by the present code."""
    from kblayer import pipeline

    target = state_dir(track, split)
    if target.exists():
        shutil.rmtree(target)
    result = pipeline.run(target, layer_roots(track, split))
    if not result["ok"]:
        raise RuntimeError(f"scan of {kb_name(track, split)}: {result['message']} "
                           + json.dumps({n: result["stages"][n] for n in result["not_completed"]}))
    return result


# ---------------------------------------------------------------- status text

def note_text(status: dict) -> str:
    """The verdict and the layer's own words: its reasons, its sentence about the revision, and the version of a hit."""
    lines = [f"Status: {status['verdict']}."]
    lines += [reason["text"].rstrip(".") + "." for reason in status.get("reasons", []) if reason.get("text")]
    if (status.get("revision") or {}).get("text"):
        lines.append(status["revision"]["text"].rstrip(".") + ".")
    versions = {name: status[name] for name in VERSION_FIELDS if status.get(name) is not None}
    if versions:
        lines.append("Version: " + json.dumps(versions, ensure_ascii=False, sort_keys=True))
    return "\n".join(lines)


def verdicts_of(status: dict) -> list[str]:
    """The headline verdict and those in the reasons, each once."""
    return list(dict.fromkeys([status["verdict"], *(r["verdict"] for r in status.get("reasons", []))]))


def with_status(passage: dict, status: dict) -> dict:
    found = verdicts_of(status)
    return {**passage, "note": note_text(status), "verdicts": found,
            "alert": any(verdict in PROBLEM_VERDICTS for verdict in found)}


def line_range(lines: str) -> tuple[int, int]:
    first, last = lines.split("-")
    return int(first), int(last)


def hit_passage(hit: dict) -> dict:
    """A hit of ``api.find`` as a passage: its text, the text that follows it, and the status of both.

    The headline stays the hit's. The note says which lines it is about, and gives the status of
    each added passage that has a problem.
    """
    passage = with_status({"path": hit["path"], "lines": hit["lines"], "text": hit["text"].strip("\n")}, hit)
    following = hit.get("following")
    if not following:
        return passage
    (first, last), (next_first, next_last) = line_range(hit["lines"]), line_range(following["lines"])
    problems = following.get("problems", [])
    notes = [passage["note"], f"This status is about lines {first}-{last}. Lines {next_first}-{next_last} follow in "
                              f"the same file and are unverified{' except as stated here' if problems else ''}."]
    notes += [f"Lines {problem['lines']}: {problem['verdict']}. {problem.get('reason', '').rstrip('.')}".rstrip(". ") + "."
              for problem in problems]
    found = list(dict.fromkeys([*passage["verdicts"], *(problem["verdict"] for problem in problems)]))
    return {**passage, "lines": f"{first}-{next_last}", "hit_lines": hit["lines"],
            "text": passage["text"] + "\n" * max(1, next_first - last) + following["text"],
            "note": "\n".join(notes), "verdicts": found,
            "alert": any(verdict in PROBLEM_VERDICTS for verdict in found)}


# ---------------------------------------------------------------- the two arms

def serve_notes(conn: sqlite3.Connection, folder: Path, retrieved: dict[str, list[dict]]) -> dict[str, list[dict]]:
    """G-notes: the passages of R-bm25, each checked on its own so that no reason is cut to fit."""
    from kblayer import api

    cache: dict[tuple[str, str], dict] = {}

    def check(passage: dict) -> dict:
        place = (passage["path"], passage["lines"])
        if place not in cache:
            item = {"path": (folder / passage["path"]).resolve().as_posix(), "lines": passage["lines"]}
            result = api.check(conn, [item])
            if len(result["items"]) != 1:
                raise RuntimeError(f"the layer returned no status for {place}")
            cache[place] = result["items"][0]
        return cache[place]

    return {qid: [with_status(p, check(p)) for p in passages] for qid, passages in retrieved.items()}


def serve_find(conn: sqlite3.Connection, folder: Path, questions: list[dict]
               ) -> tuple[dict[str, list[dict]], dict[str, dict]]:
    """G-find: the hits of the layer's own lookup with the text that follows short ones, and with the front
    matter of the file each came from.

    Also the ``version_hint`` of each result that has one, exactly as the layer returned it.
    """
    from kblayer import api

    served, hints = {}, {}
    for question in questions:
        result = api.find(conn, question["question"], limit=TOP_K, version=None)
        if result.get("version_hint"):
            hints[question["id"]] = result["version_hint"]
        served[question["id"]] = [
            {**hit_passage(hit), "front_matter": split_front_matter(read_text(folder / hit["path"]))[0]}
            for hit in result["hits"]]
    return served, hints


def alert_summary(served: dict[str, list[dict]]) -> dict:
    passages = [p for row in served.values() for p in row]
    counts: dict[str, int] = {}
    for passage in passages:
        counts[passage["verdicts"][0]] = counts.get(passage["verdicts"][0], 0) + 1
    return {"questions": len(served), "questions_with_an_alert": sum(any(p["alert"] for p in r) for r in served.values()),
            "questions_without_passages": sum(not row for row in served.values()),
            "passages": len(passages), "passages_with_an_alert": sum(p["alert"] for p in passages),
            "passages_by_headline": dict(sorted(counts.items()))}


def serve(track: str, split: str) -> dict:
    from kblayer import store

    require_layer()
    folder, questions = kb_dir(track, split), load_questions(track, split)
    if not (state_dir(track, split)).exists():
        raise SystemExit("no state yet; run 'scan' first")
    started = time.perf_counter()
    conn = store.open_index(state_dir(track, split))
    try:
        arms = {"G-notes": serve_notes(conn, folder, read_json(served_path(track, split, "R-bm25")))}
        hints: dict[str, dict] = {}
        if "G-find" in arms_of(track, split):
            arms["G-find"], hints = serve_find(conn, folder, questions)
            write_json(hints_path(track, split), hints)
    finally:
        conn.close()
    for arm, served in arms.items():
        write_json(served_path(track, split, arm), served)
    return {**{arm: alert_summary(served) for arm, served in arms.items()}, "questions_with_a_version_hint": len(hints),
            "seconds": round(time.perf_counter() - started, 1)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("check", "scan", "serve"))
    parser.add_argument("--track", choices=TRACKS)
    parser.add_argument("--split", choices=ALL_SPLITS)
    args = parser.parse_args()
    if args.action == "check":
        missing = missing_parts()
        print(json.dumps({"ready": not missing, "missing": missing}, indent=1))
        return 1 if missing else 0
    if not args.track or not args.split:
        parser.error("--track and --split are needed")
    try:
        result = (scan if args.action == "scan" else serve)(args.track, args.split)
    except LayerNotReady as error:
        parser.exit(2, f"{error}\n")
    write_json(DATA / f"govern-{args.action}-{args.track}-{args.split}.json", result)
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
