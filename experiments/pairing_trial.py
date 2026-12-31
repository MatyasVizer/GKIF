"""Pairing trial: how often does each candidate method find the true source?

    py -3.12 experiments/pairing_trial.py --state DIR --truth FILE [--k 1,3,5] [--by-line]
    py -3.12 experiments/pairing_trial.py --build-truth REPO --truth FILE

The first form prints JSON, then a Markdown table. The state directory must already hold a
finished scan. The second form rebuilds the truth file from this repository's own notes.

A truth entry is ``{"derived": {"path", "line"} or {"path"} or {"body_hash"},
"source": {"path"} or {"path", "line"} or {"body_hash"}}``. Optional extra keys:

* ``also_sources``: more sources of the same row. Finding any one of them is a hit.
* ``derived.quote``: text the line must contain. If it does not, the file has moved on since the
  truth was written, and the entry is reported as unresolved instead of being mis-scored.

Entries fall into two groups that are scored apart:

* *passage queries* (derived side has a line or body hash). Passage recall needs a source line
  or body hash; document recall asks whether a passage of the source document was proposed.
* *document queries* (derived side is a whole file). Its passages vote for documents with the
  scores of their candidates.

A whole table is usually one passage, so many truth rows may share one query (the report counts
``distinct_derived_passages``). With ``--by-line`` each derived line is tried as a passage of its
own. The index is changed for this inside a transaction that is always rolled back.

Declarations and front matter are not consulted, because the truth partly comes from them.
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kblayer import pairing, store  # noqa: E402  (the path must be set first)

COMBINED = "combined"
NOTES_DATE = "2026-12-22"

#: Which table must have rows before a method can be measured.
METHOD_DATA = {
    "sketch": "SELECT 1 FROM sketch WHERE hashes <> '[]' LIMIT 1",
    "fts": "SELECT 1 FROM body LIMIT 1",
    "shared_values": "SELECT 1 FROM atom LIMIT 1",
    "map": "SELECT 1 FROM map_mention LIMIT 1",
}


class Unresolved(Exception):
    """A truth entry that does not match the index; the message says why."""


@dataclass
class Query:
    """One truth entry, resolved against the index."""

    bodies: list[str]                                   # derived passages
    whole_document: bool
    source_docs: set[str] = field(default_factory=set)  # blob hashes
    source_bodies: set[str] = field(default_factory=set)


# --------------------------------------------------------------------------- resolving truth

def find_item(conn: sqlite3.Connection, path: str) -> sqlite3.Row:
    """The captured item a truth path names: exact first, then the only path sharing its end."""
    rows = conn.execute(
        "SELECT path, sha256 FROM item WHERE scan_id = ? AND state = 'captured'",
        (store.latest_scan_id(conn),),
    ).fetchall()
    wanted = path.replace("\\", "/")
    exact = [row for row in rows if row["path"] == wanted]
    # A root may be a subfolder of the repository (path is longer) or a parent of it (shorter).
    similar = [
        row for row in rows
        if wanted.endswith("/" + row["path"]) or row["path"].endswith("/" + wanted)
    ]
    matches = exact or similar
    if len({row["sha256"] for row in matches}) != 1:
        raise Unresolved(f"{path}: {len(matches)} captured files match")
    return matches[0]


def check_quote(conn: sqlite3.Connection, blob: str, line: int, quote: str | None) -> None:
    """Refuse a line that does not exist or no longer holds the recorded quote."""
    row = conn.execute(
        "SELECT text FROM doc_text WHERE sha256 = ? ORDER BY doc_text_id DESC LIMIT 1", (blob,)
    ).fetchone()
    lines = row["text"].split("\n")
    if not 1 <= line <= len(lines) or (quote or "") not in lines[line - 1]:
        raise Unresolved(f"line {line} is missing or no longer contains the recorded quote")


def passages_of(
    conn: sqlite3.Connection, blob: str, line: int | None = None, quote: str | None = None
) -> list[str]:
    """Content passages of a document, or only the one holding a line."""
    document = conn.execute(
        "SELECT doc_text_id, text FROM doc_text WHERE sha256 = ? ORDER BY doc_text_id DESC LIMIT 1",
        (blob,),
    ).fetchone()
    if document is None:
        raise Unresolved(f"no text stored for {blob}")
    if line is not None:
        check_quote(conn, blob, line, quote)
    rows = conn.execute(
        "SELECT DISTINCT body_hash FROM passage WHERE doc_text_id = ?"
        " AND kind NOT IN ('blank', 'heading', 'frontmatter')"
        " AND (? IS NULL OR ? BETWEEN start_line AND end_line)",
        (document["doc_text_id"], line, line),
    ).fetchall()
    if not rows:
        raise Unresolved(f"no content passage at line {line}" if line else "no content passages")
    return [row["body_hash"] for row in rows]


def line_as_passage(conn: sqlite3.Connection, blob: str, line: int) -> str:
    """Give one line its own temporary passage and hide the passage it belongs to.

    Values and names are copied from the enclosing passage by position. The caller rolls back.
    """
    parent = conn.execute(
        "SELECT p.*, d.text, b.body_id FROM passage p"
        " JOIN doc_text d ON d.doc_text_id = p.doc_text_id JOIN body b ON b.body_hash = p.body_hash"
        " WHERE d.sha256 = ? AND p.start_char >= 0 AND ? BETWEEN p.start_line AND p.end_line",
        (blob, line),
    ).fetchone()
    lines = parent["text"].split("\n")
    text = lines[line - 1]
    offset = sum(len(earlier) + 1 for earlier in lines[:line - 1]) - parent["start_char"]
    body_hash = store.put_body(conn, text)
    conn.execute(
        "INSERT INTO passage(doc_text_id, ord, start_char, end_char, start_line, end_line, kind,"
        " body_hash) VALUES (?, ?, ?, ?, ?, ?, 'table', ?)",
        (parent["doc_text_id"], -line, -line, -line, line, line, body_hash),
    )
    inside = (body_hash, offset, offset, parent["body_hash"], offset, offset + len(text))
    conn.execute(
        "INSERT INTO atom(body_hash, type, raw, norm, unit, start, end, extractor_version)"
        " SELECT ?, type, raw, norm, unit, start - ?, end - ?, extractor_version FROM atom"
        " WHERE body_hash = ? AND start >= ? AND end <= ?", inside
    )
    conn.execute(
        "INSERT OR IGNORE INTO map_mention(body_hash, start, end, node_id)"
        " SELECT ?, start - ?, end - ?, node_id FROM map_mention"
        " WHERE body_hash = ? AND start >= ? AND end <= ?", inside
    )
    conn.execute("UPDATE passage SET kind = 'heading' WHERE passage_id = ?", (parent["passage_id"],))
    conn.execute("DELETE FROM passage_fts WHERE rowid = ?", (parent["body_id"],))
    return body_hash


def docs_of(conn: sqlite3.Connection, body_hash: str) -> list[str]:
    """Current documents that contain a passage."""
    rows = conn.execute(
        "SELECT DISTINCT d.sha256 FROM passage p JOIN doc_text d ON d.doc_text_id = p.doc_text_id"
        " JOIN item i ON i.sha256 = d.sha256 AND i.scan_id = ? AND i.state = 'captured'"
        " WHERE p.body_hash = ? ORDER BY d.sha256", (store.latest_scan_id(conn), body_hash)
    )
    return [row["sha256"] for row in rows]


def resolve(conn: sqlite3.Connection, entry: dict, by_line: bool = False) -> Query:
    """Turn one truth entry into passage and document identifiers."""
    derived = entry["derived"]
    if "body_hash" in derived:
        if not docs_of(conn, derived["body_hash"]):
            raise Unresolved("derived body_hash is not in the latest scan")
        query = Query([derived["body_hash"]], whole_document=False)
    else:
        blob = find_item(conn, derived["path"])["sha256"]
        line = derived.get("line")
        if by_line and line is not None:
            check_quote(conn, blob, line, derived.get("quote"))
            bodies = [line_as_passage(conn, blob, line)]
        else:
            bodies = passages_of(conn, blob, line, derived.get("quote"))
        query = Query(bodies, whole_document=line is None)
    for source in [entry["source"], *entry.get("also_sources", [])]:
        if "body_hash" in source:
            query.source_bodies.add(source["body_hash"])
            query.source_docs.update(docs_of(conn, source["body_hash"]))
            continue
        blob = find_item(conn, source["path"])["sha256"]
        query.source_docs.add(blob)
        if source.get("line") is not None:
            query.source_bodies.update(passages_of(conn, blob, source["line"]))
    return query


# --------------------------------------------------------------------------- scoring

def ranked_passages(
    conn: sqlite3.Connection, body_hash: str, method: str, methods: tuple[str, ...], limit: int
) -> list[tuple[str, int]]:
    """Candidates of one method, or of the combination rule over the methods that have data."""
    if method == COMBINED:
        return pairing.combined_candidates(conn, body_hash, methods, limit)
    return pairing.candidates(conn, body_hash, method, limit)


def ranked_docs(conn: sqlite3.Connection, passages: list[tuple[str, int]]) -> list[str]:
    """Documents of ranked passages, in order of first appearance."""
    ordered: dict[str, None] = {}
    for body_hash, _score in passages:
        for blob in docs_of(conn, body_hash):
            ordered.setdefault(blob)
    return list(ordered)


def voted_docs(conn: sqlite3.Connection, per_passage: list[list[tuple[str, int]]]) -> list[str]:
    """Documents ranked by the sum of their best candidate score for each derived passage."""
    votes: dict[str, int] = defaultdict(int)
    for passages in per_passage:
        best: dict[str, int] = {}
        for body_hash, score in passages:
            for blob in docs_of(conn, body_hash):
                best[blob] = max(score, best.get(blob, 0))
        for blob, score in best.items():
            votes[blob] += score
    return sorted(votes, key=lambda blob: (-votes[blob], blob))


def recall(ranks: list[int | None], cutoffs: list[int]) -> dict | None:
    """Hits within each cutoff. A rank is 1-based, or None when the source was not proposed."""
    if not ranks:
        return None
    result = {}
    for cutoff in cutoffs:
        hits = sum(rank is not None and rank <= cutoff for rank in ranks)
        result[str(cutoff)] = {"hits": hits, "of": len(ranks), "recall": round(hits / len(ranks), 3)}
    return result


def first_rank(ranked: list[str], wanted: set[str]) -> int | None:
    """1-based position of the first wanted entry."""
    return next((place for place, name in enumerate(ranked, 1) if name in wanted), None)


def score_method(
    conn: sqlite3.Connection, queries: list[Query], method: str,
    methods: tuple[str, ...], cutoffs: list[int],
) -> dict:
    """All figures for one method."""
    limit = max(10, 3 * max(cutoffs))   # several passages may belong to one document
    passage_ranks: list[int | None] = []
    doc_ranks: dict[bool, list[int | None]] = {False: [], True: []}
    without_candidate = {False: 0, True: 0}
    wrong_first = {False: 0, True: 0}
    for query in queries:
        per_passage = [ranked_passages(conn, b, method, methods, limit) for b in query.bodies]
        merged = sorted(
            (pair for passages in per_passage for pair in passages), key=lambda p: (-p[1], p[0])
        )
        if query.whole_document:
            documents = voted_docs(conn, per_passage)
        else:
            documents = ranked_docs(conn, merged)
            if query.source_bodies:
                passage_ranks.append(first_rank([b for b, _ in merged], query.source_bodies))
        rank = first_rank(documents, query.source_docs)
        doc_ranks[query.whole_document].append(rank)
        if not documents:
            without_candidate[query.whole_document] += 1
            continue
        top_docs = documents[:1] if query.whole_document else docs_of(conn, merged[0][0])
        if not query.source_docs & set(top_docs):
            wrong_first[query.whole_document] += 1
    return {
        "status": "measured",
        "passage_queries": {
            "count": len(doc_ranks[False]),
            "recall_passage_level": recall(passage_ranks, cutoffs),
            "recall_document_level": recall(doc_ranks[False], cutoffs),
            "no_candidate": without_candidate[False],
            "wrong_top_1": wrong_first[False],
        },
        "document_queries": {
            "count": len(doc_ranks[True]),
            "recall_document_level": recall(doc_ranks[True], cutoffs),
            "no_candidate": without_candidate[True],
            "wrong_top_1": wrong_first[True],
        },
    }


def run_trial(
    conn: sqlite3.Connection, truth: list[dict], cutoffs: list[int], by_line: bool = False
) -> dict:
    """Resolve the truth and score every method and the combined rule.

    With ``by_line`` the connection is left with uncommitted changes to roll back.
    """
    queries, unresolved = [], []
    for number, entry in enumerate(truth):
        try:
            queries.append(resolve(conn, entry, by_line))
        except Unresolved as problem:
            unresolved.append({"entry": number, "id": entry.get("id", ""), "reason": str(problem)})
    if by_line:
        pairing.build_sketches(conn)
    with_data = tuple(m for m in pairing.METHODS if conn.execute(METHOD_DATA[m]).fetchone())
    results = {}
    for method in (*pairing.METHODS, COMBINED):
        if method in with_data or (method == COMBINED and with_data):
            results[method] = score_method(conn, queries, method, with_data, cutoffs)
        else:
            results[method] = {"status": "no data"}
    passages = {q.bodies[0] for q in queries if not q.whole_document}
    return {
        "by_line": by_line,
        "truth_entries": len(truth),
        "resolved": len(queries),
        "unresolved": unresolved,
        "distinct_derived_passages": len(passages),
        "combined_uses": list(with_data),
        "k": cutoffs,
        "methods": results,
    }


def markdown_table(report: dict) -> str:
    """The report as a small Markdown table."""
    cutoffs = [str(k) for k in report["k"]]
    header = ["Method", "Queries", "n"]
    header += [f"passage@{k}" for k in cutoffs] + [f"document@{k}" for k in cutoffs]
    header += ["no candidate", "wrong top 1"]
    lines = ["| " + " | ".join(header) + " |", "|---" * len(header) + "|"]
    for method, result in report["methods"].items():
        if result["status"] != "measured":
            cells = [method, result["status"]] + ["-"] * (len(header) - 2)
            lines.append("| " + " | ".join(cells) + " |")
            continue
        for group in ("passage_queries", "document_queries"):
            figures = result[group]
            if not figures["count"]:
                continue
            cells = [method, group.split("_")[0], str(figures["count"])]
            for level in ("recall_passage_level", "recall_document_level"):
                values = figures.get(level)
                cells += [f"{values[k]['hits']}/{values[k]['of']}" if values else "-" for k in cutoffs]
            cells += [str(figures["no_candidate"]), str(figures["wrong_top_1"])]
            lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


# --------------------------------------------------------------------------- truth from our own notes

def _table_rows(lines: list[str], heading: str) -> list[tuple[int, list[str]]]:
    """Data rows of the first table under a heading, as ``(line number, cells)``."""
    start = lines.index(heading)
    rows = []
    for number, line in enumerate(lines[start + 1:], start + 2):
        if line.startswith("## "):
            break
        if line.startswith("|"):
            rows.append((number, [cell.strip() for cell in line.strip("|").split("|")]))
    return rows[2:]   # without the header and the separator


def build_repo_truth(repo: Path) -> list[dict]:
    """Truth entries from the research index tables and the plans' front matter (read-only)."""
    research = f"docs/research/{NOTES_DATE}"
    planning = f"docs/planning/{NOTES_DATE}"
    reports = {
        path.name[:2]: path.relative_to(repo).as_posix()
        for folder in (research, planning) for path in sorted((repo / folder).glob("[0-9][0-9]-*.md"))
    }
    index = f"{research}/README.md"
    lines = (repo / index).read_text(encoding="utf-8").splitlines()
    entries = []

    def add_row(kind: str, line: int, quote: str, sources: list[str]) -> None:
        entry = {
            "id": f"{kind}-{line}",
            "derived": {"path": index, "line": line, "quote": quote},
            "source": {"path": sources[0]},
        }
        if len(sources) > 1:
            entry["also_sources"] = [{"path": source} for source in sources[1:]]
        entries.append(entry)

    for line, cells in _table_rows(lines, "## Reports"):
        target = re.search(r"\]\(([^)]+)\)", cells[0]).group(1)
        add_row("reports-row", line, cells[0], [f"{research}/{target}"])
    for line, cells in _table_rows(lines, "## Cross-check log"):
        sources = [reports[number] for number in re.findall(r"\d\d", cells[1])]
        add_row("cross-check-row", line, cells[0], sources)
    for path in sorted((repo / planning).glob("*.md")):
        for _key, value in pairing.front_matter_sources(path.read_text(encoding="utf-8")):
            entries.append({
                "id": f"front-matter-{path.stem}",
                "derived": {"path": path.relative_to(repo).as_posix()},
                "source": {"path": f"docs/{value}"},
            })
    return entries


# --------------------------------------------------------------------------- command line

def main(arguments: list[str] | None = None) -> int:
    """Entry point. Returns the process exit code."""
    parser = argparse.ArgumentParser(description="Measure pairing against known sources.")
    parser.add_argument("--state", type=Path, help="state directory holding index.sqlite")
    parser.add_argument("--truth", type=Path, required=True, help="JSON file with true pairs")
    parser.add_argument("--k", default="1,3,5", help="cutoffs, for example 1,3,5")
    parser.add_argument("--out", type=Path, help="also write the JSON report to this file")
    parser.add_argument("--by-line", action="store_true",
                        help="try each derived line as its own passage (nothing is kept)")
    parser.add_argument("--build-truth", type=Path, metavar="REPO",
                        help="write the truth file from the notes of this repository and stop")
    options = parser.parse_args(arguments)

    if options.build_truth:
        entries = build_repo_truth(options.build_truth.resolve())
        options.truth.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(entries, indent=2, ensure_ascii=False) + "\n"
        options.truth.write_text(text, encoding="utf-8", newline="\n")
        print(f"{len(entries)} entries written to {options.truth}")
        return 0

    if options.state is None or not (options.state / "index.sqlite").is_file():
        parser.error("--state must name a directory that holds index.sqlite")
    cutoffs = sorted({int(part) for part in options.k.split(",")})
    if cutoffs[0] < 1:
        parser.error("--k needs positive numbers")
    truth = json.loads(options.truth.read_text(encoding="utf-8"))
    conn = store.open_index(options.state)
    try:
        if store.latest_scan_id(conn) is None:
            parser.error("the index holds no finished scan")
        pairing.ensure_schema(conn)
        conn.commit()
        try:
            report = run_trial(conn, truth, cutoffs, options.by_line)
        finally:
            conn.rollback()   # a trial never changes the index beyond pairing's helper tables
    finally:
        conn.close()
    text = json.dumps(report, indent=2, ensure_ascii=False)
    if options.out:
        options.out.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)
    print()
    print(markdown_table(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
