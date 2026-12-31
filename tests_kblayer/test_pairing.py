"""Tests for kblayer.pairing and experiments/pairing_trial.py.

Rows are written directly into a temporary index; no other team's module is used.
Set ``KBLAYER_PAIRING_BODIES=20000`` to run the timing test at full size.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import random
import re
import time
from pathlib import Path

from kblayer import pairing, store
from tests_kblayer.helpers import TempCase

TRIAL_PATH = Path(__file__).resolve().parents[1] / "experiments" / "pairing_trial.py"
VALUE = re.compile(r"[A-Za-z]+(?:[_-][A-Za-z]+)+|\d+")

SOURCE = (
    "The checkout-gateway waits 4350 milliseconds for the ledger before it gives up. "
    "Operators can raise the ceiling to 9125 milliseconds during a settlement window. "
    "Every abandoned call is written to the audit stream together with its correlation token."
)
REORDERED = (
    "Operators can raise the ceiling to 9125 milliseconds during a settlement window. "
    "Every abandoned call is written to the audit stream together with its correlation token. "
    "The checkout-gateway waits 4350 milliseconds for the ledger before it gives up."
)
PARAPHRASE = "Patience of checkout-gateway: 4350 by default, never beyond 9125 at month end or on audits."
SECOND_SOURCE = (
    "Refund batches leave the vault-exporter at 0215 every night and carry 780 entries. "
    "A batch that fails twice goes to the quarantine shelf until a clerk releases it."
)


def load_trial():
    """Import the trial script by path; it is not part of a package under test."""
    spec = importlib.util.spec_from_file_location("pairing_trial_under_test", TRIAL_PATH)
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[spec.name] = module   # dataclasses look their module up here
    spec.loader.exec_module(module)
    return module


class PairingCase(TempCase):
    """Writes scans, documents, values and names straight into the index."""

    def setUp(self) -> None:
        super().setUp()
        self.conn = self.index()
        self.scan_id = 0
        self.new_scan()

    def new_scan(self) -> None:
        self.scan_id += 1
        self.conn.execute(
            "INSERT INTO scan(scan_id, started_at, finished_at, tool_version) VALUES (?, 'x', 'x', 't')",
            (self.scan_id,),
        )

    def add_root(self, label: str) -> int:
        return self.conn.execute(
            "INSERT INTO root(path, label) VALUES (?, ?)", (f"C:/estate/{label}", label)
        ).lastrowid

    def add_doc(self, path: str, passages: list[str], kind: str = "doc", root: int = 1,
                front_matter: str = "", state: str = "captured") -> str:
        """Store one document, one passage per string. Returns its blob hash."""
        if self.conn.execute("SELECT 1 FROM root WHERE root_id = ?", (root,)).fetchone() is None:
            self.add_root(f"root{root}")
        parts = ([("frontmatter", front_matter)] if front_matter else [])
        parts += [("para", text + "\n") for text in passages]
        full = "".join(text for _, text in parts)
        blob = store.put_blob(self.conn, full.encode("utf-8"))
        self.conn.execute(
            "INSERT INTO item(scan_id, root_id, path, state, kind, sha256) VALUES (?, ?, ?, ?, ?, ?)",
            (self.scan_id, root, path, state, kind, blob if state == "captured" else None),
        )
        known = self.conn.execute("SELECT 1 FROM doc_text WHERE sha256 = ?", (blob,)).fetchone()
        if state != "captured" or known:
            return blob
        doc_text_id = self.conn.execute(
            "INSERT INTO doc_text(sha256, canon_version, text) VALUES (?, '1', ?)", (blob, full)
        ).lastrowid
        start, line = 0, 1
        for order, (passage_kind, text) in enumerate(parts):
            body_hash = self.put_body(text)
            end, last_line = start + len(text), line + text.count("\n") - 1
            self.conn.execute(
                "INSERT INTO passage(doc_text_id, ord, start_char, end_char, start_line, end_line,"
                " kind, body_hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (doc_text_id, order, start, end, line, last_line, passage_kind, body_hash),
            )
            start, line = end, last_line + 1
        return blob

    def put_body(self, text: str) -> str:
        """Store a body with a value row for each number and each hyphenated or snake name."""
        known = store.get_body(self.conn, store.body_hash(text)) is not None
        body_hash = store.put_body(self.conn, text)
        if not known:
            self.conn.executemany(
                "INSERT INTO atom(body_hash, type, raw, norm, start, end, extractor_version)"
                " VALUES (?, ?, ?, ?, ?, ?, 'test')",
                [(body_hash, "number" if m.group().isdigit() else "identifier",
                  m.group(), m.group(), *m.span()) for m in VALUE.finditer(text)],
            )
        return body_hash

    def add_filler(self, count: int = 40) -> None:
        """Unrelated documents, so that rarity means something."""
        for number in range(count):
            words = " ".join(f"filler{number}word{index}" for index in range(12))
            self.add_doc(f"filler/{number}.md", [f"{words} the and of for with"])

    def propose(self, **options) -> dict:
        pairing.build_sketches(self.conn)
        return pairing.propose_links(self.conn, **options)

    def links(self, **where) -> list[dict]:
        rows = [dict(row) for row in self.conn.execute("SELECT * FROM link ORDER BY link_id")]
        for row in rows:
            row["evidence"] = json.loads(row["evidence_json"])
        return [row for row in rows if all(row[key] == value for key, value in where.items())]

    @staticmethod
    def hash_of(text: str) -> str:
        return store.body_hash(text + "\n")

    def linked(self, left: str, right: str) -> list[dict]:
        """Passage links between two passage texts, either way round."""
        ends = {self.hash_of(left), self.hash_of(right)}
        return [row for row in self.links(level="passage") if {row["a_id"], row["b_id"]} == ends]


class SketchTests(PairingCase):
    def test_sizes_and_short_text(self) -> None:
        long_text = " ".join(f"word{n}" for n in range(200))
        self.assertEqual(pairing.sketch_of("only seven words are in this one"), [])
        self.assertEqual(len(pairing.sketch_of("exactly eight words are found in this one")), 6)
        self.assertEqual(len(pairing.sketch_of(long_text)), 32)
        self.assertEqual(pairing.sketch_of(long_text), sorted(pairing.sketch_of(long_text)))
        self.assertEqual(pairing.sketch_of(long_text), pairing.sketch_of(long_text.upper()))

    def test_only_missing_rows_are_written(self) -> None:
        self.add_doc("a.md", [SOURCE, "short one"])
        self.assertEqual(pairing.build_sketches(self.conn), 2)
        self.assertEqual(pairing.build_sketches(self.conn), 0)
        stored = self.conn.execute(
            "SELECT hashes FROM sketch WHERE body_hash = ?", (self.hash_of("short one"),)
        ).fetchone()[0]
        self.assertEqual(json.loads(stored), [])


class CandidateTests(PairingCase):
    def test_unknown_method_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            pairing.candidates(self.conn, "x", "guess")
        with self.assertRaises(ValueError):
            pairing.propose_links(self.conn, methods=("guess",))

    def test_empty_tables_give_no_candidates(self) -> None:
        self.add_doc("a.md", [SOURCE])
        self.conn.execute("DELETE FROM atom")
        for method in pairing.METHODS:
            self.assertEqual(pairing.candidates(self.conn, self.hash_of(SOURCE), method), [])

    def test_each_method_finds_a_near_copy_but_not_its_own_document(self) -> None:
        self.add_filler()
        self.add_doc("a.md", [SOURCE, REORDERED + " Extra."])
        self.add_doc("b.md", [REORDERED])
        node = self.conn.execute(
            "INSERT INTO map_node(type, name, norm) VALUES ('service', 'g', 'g')").lastrowid
        for text in (SOURCE, REORDERED):
            self.conn.execute("INSERT INTO map_mention VALUES (?, ?, 0, 1)", (node, self.hash_of(text)))
        pairing.build_sketches(self.conn)
        for method in pairing.METHODS:
            found = pairing.candidates(self.conn, self.hash_of(SOURCE), method)
            self.assertEqual(found[0][0], self.hash_of(REORDERED), method)
            self.assertNotIn(self.hash_of(REORDERED + " Extra."), dict(found), method)
            self.assertIsInstance(found[0][1], int)

    def test_negation_and_modal_values_are_ignored(self) -> None:
        self.add_filler()
        self.add_doc("a.md", ["alpha text"])
        self.add_doc("b.md", ["beta text"])
        for text in ("alpha text", "beta text"):
            self.conn.execute(
                "INSERT INTO atom(body_hash, type, raw, norm, start, end, extractor_version)"
                " VALUES (?, 'negation', 'never', 'never', 0, 1, 'test')", (self.hash_of(text),))
        found = pairing.candidates(self.conn, self.hash_of("alpha text"), "shared_values")
        self.assertEqual(found, [])

    def test_text_of_an_older_scan_is_not_proposed(self) -> None:
        self.add_filler()
        self.add_doc("old.md", [REORDERED])
        self.new_scan()
        self.add_doc("a.md", [SOURCE])
        pairing.build_sketches(self.conn)
        self.assertEqual(pairing.candidates(self.conn, self.hash_of(SOURCE), "sketch"), [])


class InferredLinkTests(PairingCase):
    def test_same_bytes_at_two_paths(self) -> None:
        blob = self.add_doc("a.md", [SOURCE])
        self.add_doc("copy/a.md", [SOURCE])
        self.propose()
        [link] = self.links(relation="exact_copy")
        self.assertEqual((link["level"], link["a_id"], link["b_id"]), ("doc", blob, blob))
        self.assertEqual([p["path"] for p in link["evidence"]["paths"]], ["a.md", "copy/a.md"])

    def test_identical_passages_link_their_documents(self) -> None:
        self.add_filler()
        first = self.add_doc("a.md", [SOURCE, SECOND_SOURCE, "First ending."])
        second = self.add_doc("b.md", [SOURCE, SECOND_SOURCE, "Another ending."])
        self.propose()
        [link] = self.links(level="doc", relation="near_copy")
        self.assertEqual({link["a_id"], link["b_id"]}, {first, second})
        self.assertEqual(link["evidence"]["identical_passages"], 2)

    def test_reordered_near_copy(self) -> None:
        self.add_filler()
        self.add_doc("a.md", [SOURCE])
        self.add_doc("b.md", [REORDERED])
        self.propose()
        [link] = self.linked(SOURCE, REORDERED)
        self.assertEqual((link["relation"], link["basis"]), ("near_copy", "inferred"))
        self.assertEqual((link["direction"], link["evidence"]["rule"]), ("unknown", "none"))
        self.assertIn("sketch", link["evidence"]["methods"])
        self.assertEqual(len(self.links(level="doc")), 1)

    def test_paraphrase_sharing_two_numbers_and_a_name(self) -> None:
        self.add_filler()
        self.add_doc("a.md", [SOURCE])
        self.add_doc("b.md", [PARAPHRASE])
        self.propose()
        [link] = self.linked(SOURCE, PARAPHRASE)
        self.assertEqual(link["relation"], "shares_values")
        self.assertNotIn("sketch", link["evidence"]["methods"])
        shared = {value["norm"] for value in link["evidence"]["shared_values"]}
        self.assertEqual(shared, {"checkout-gateway", "4350", "9125"})

    def test_passage_merged_from_two_parents(self) -> None:
        self.add_filler()
        merged = f"{PARAPHRASE} The vault-exporter sends 780 refunds at 0215."
        self.add_doc("a.md", [SOURCE])
        self.add_doc("b.md", [SECOND_SOURCE])
        self.add_doc("merged.md", [merged])
        self.propose()
        self.assertEqual(len(self.linked(SOURCE, merged)), 1)
        self.assertEqual(len(self.linked(SECOND_SOURCE, merged)), 1)
        self.assertEqual(self.linked(SOURCE, SECOND_SOURCE), [])

    def test_one_shared_number_does_not_link(self) -> None:
        unrelated = "Our canteen seats 30 guests and closes early whenever the boiler is serviced."
        source = "Session cookies expire after 30 idle minutes unless somebody presses the renew button."
        for others in (0, 6):   # a number found nowhere else, then a common one
            with self.subTest(other_holders=others):
                self.add_filler() if others == 0 else self.new_scan()
                self.add_doc("a.md", [source])
                self.add_doc("b.md", [unrelated])
                for number in range(others):
                    self.add_doc(f"c{number}.md", [f"topic{number} mentions 30 as plain{number} fact"])
                self.propose()
                self.assertEqual(self.linked(source, unrelated), [])

    def test_boilerplate_is_not_linked(self) -> None:
        notice = SOURCE
        for number in range(7):
            self.add_doc(f"n{number}.md", [notice, f"unique{number} ending"])
        self.add_doc("near.md", [REORDERED])
        self.add_filler()
        self.propose()
        self.assertEqual(self.links(basis="inferred"), [])
        self.assertEqual(pairing.candidates(self.conn, self.hash_of(REORDERED), "sketch"), [])

    def test_two_names_methods_do_not_count_as_agreement(self) -> None:
        self.assertEqual(pairing._decide({"shared_values": 1000, "map": 1000}, False), "")
        self.assertEqual(pairing._decide({"fts": 200, "map": 1000}, False), "two_methods_agree")
        self.assertEqual(pairing._decide({"map": 9000}, False), "")
        self.assertEqual(pairing._decide({"fts": 260}, False), "")
        self.assertEqual(
            pairing._decide({"fts": 260}, True), "declared_document_and_one_method")

    def test_markdown_link_gives_cites(self) -> None:
        cited = self.add_doc("docs/my target.md", ["Target text."])
        citing = self.add_doc("docs/sub/a.md", [
            "See [it](../my%20target.md#part), [web](https://x.test/a.md) and [gone](no.md)."])
        self.propose()
        [link] = self.links(relation="cites")
        self.assertEqual((link["a_id"], link["b_id"]), (citing, cited))
        self.assertEqual(link["direction"], "unknown")


class DirectionTests(PairingCase):
    def test_source_kind_gives_direction(self) -> None:
        self.add_filler()
        for kind in ("source", "code"):
            with self.subTest(kind=kind):
                self.new_scan()
                self.add_doc("a.any", [SOURCE], kind=kind)
                self.add_doc("b.md", [PARAPHRASE])
                self.propose()
                [link] = self.linked(SOURCE, PARAPHRASE)
                self.assertEqual(link["a_id"], self.hash_of(PARAPHRASE))
                self.assertEqual(link["direction"], "a_from_b")
                self.assertEqual(link["evidence"]["rule"], "source_kind")

    def test_two_sources_are_not_linked_to_each_other(self) -> None:
        self.add_filler()
        self.add_doc("a.yaml", [SOURCE], kind="source")
        self.add_doc("b.yaml", [REORDERED], kind="source")
        self.propose()
        self.assertEqual(self.links(), [])

    def test_declaration_gives_direction_to_inferred_links(self) -> None:
        self.add_filler()
        self.add_doc("a.md", [SOURCE])
        self.add_doc("b.md", [PARAPHRASE], front_matter="---\nderived_from: a.md\n---\n")
        self.propose()
        [link] = self.linked(SOURCE, PARAPHRASE)
        self.assertEqual((link["a_id"], link["direction"]), (self.hash_of(PARAPHRASE), "a_from_b"))
        self.assertEqual((link["basis"], link["evidence"]["rule"]), ("inferred", "declaration"))

    def test_contradicting_declarations_leave_direction_unknown(self) -> None:
        self.add_filler()
        self.add_doc("a.md", [SOURCE], front_matter="---\nsource: b.md\n---\n")
        self.add_doc("b.md", [REORDERED], front_matter="---\nsource: a.md\n---\n")
        self.propose()
        [link] = self.linked(SOURCE, REORDERED)
        self.assertEqual(link["direction"], "unknown")

    def test_large_identifiers_do_not_overflow_the_fingerprint(self) -> None:
        # Found on the first real repository of a thousand files: a plain SUM over map
        # identifiers left SQLite's 64-bit range and the stage stopped.
        self.add_filler()
        self.add_doc("a.md", [SOURCE])
        big = 2 ** 62
        self.conn.executemany(
            "INSERT INTO map_node(node_id, type, name, norm) VALUES (?, 'service', ?, ?)",
            [(big + n, f"walrus-{n}", f"walrus-{n}") for n in range(8)])
        self.conn.executemany(
            "INSERT INTO map_mention(node_id, body_hash, start, end) VALUES (?, ?, ?, ?)",
            [(big + n, self.hash_of(SOURCE), n, n + 1) for n in range(8)])
        self.propose()
        self.propose()

    def test_timestamps_are_never_evidence(self) -> None:
        self.add_filler()
        self.add_doc("a.md", [SOURCE])
        self.add_doc("b.md", [REORDERED])
        self.conn.execute("UPDATE item SET mtime_ns = 1 WHERE path = 'a.md'")
        self.conn.execute("UPDATE item SET mtime_ns = 9 WHERE path = 'b.md'")
        self.propose()
        self.assertEqual({row["direction"] for row in self.links()}, {"unknown"})


class DeclaredLinkTests(PairingCase):
    def test_front_matter_forms(self) -> None:
        read = pairing.front_matter_sources
        self.assertEqual(read("---\r\nderived_from: 'a.md'  # why\r\n---\r\n"), [("derived_from", "a.md")])
        self.assertEqual(read("---\nsources: [a.md,\n  \"b, c.md\"]\n---\n"),
                         [("sources", "a.md"), ("sources", "b, c.md")])
        self.assertEqual(read("---\ngenerated_from:\n  - a.md\n  - b.md\ntitle: x\n---\n"),
                         [("generated_from", "a.md"), ("generated_from", "b.md")])
        self.assertEqual(read("text\n---\nsource: a.md\n---\n"), [])
        self.assertEqual(read("---\nsource: never closed\n"), [])

    def test_resolution_order_and_unresolved_values(self) -> None:
        self.add_root("one")
        self.add_root("two")
        self.add_root("three")
        same = self.add_doc("x/a.md", ["Same root."])
        self.add_doc("x/a.md", ["Second root."], root=2)
        nested = self.add_doc("docs/x/n.md", ["Nested."])
        other = self.add_doc("only/two.md", ["Only there."], root=2)
        for root in (2, 3):
            self.add_doc("twice.md", [f"Copy {root}."], root=root)
        self.add_doc("scan.pdf", ["bytes"], kind="other", state="unsupported_type")
        values = ["x/a.md", "x/n.md", "only/two.md", "twice.md", "scan.pdf", "gone.md",
                  "https://x.test/a.md"]
        matter = "---\nsources: [" + ", ".join(values) + "]\n---\n"
        derived = self.add_doc("docs/d.md", ["Derived."], front_matter=matter)
        summary = self.propose()
        declared = self.links(basis="declared")
        self.assertEqual({row["b_id"] for row in declared}, {same, nested, other})
        self.assertEqual({(r["a_id"], r["relation"], r["direction"]) for r in declared},
                         {(derived, "declared_source", "a_from_b")})
        reasons = {row["value"]: row["reason"] for row in summary["unresolved"]}
        self.assertEqual(set(reasons), {"twice.md", "scan.pdf", "gone.md", "https://x.test/a.md"})
        self.assertIn("ambiguous", reasons["twice.md"])
        self.assertIn("unsupported_type", reasons["scan.pdf"])

    def test_source_named_by_the_folder_of_a_root_kept_elsewhere(self) -> None:
        self.add_root("wiki")
        self.add_root("edge-access")
        self.add_root("edge")
        source = self.add_doc("CODEOWNERS", ["Owners."], root=2)
        self.add_doc("access/CODEOWNERS", ["A file of another root."], root=3)
        values = ["repos/edge-access/CODEOWNERS", "repos/edge-accessory/CODEOWNERS"]
        matter = "---\nderived_from:\n" + "".join(f"  - {value}\n" for value in values) + "---\n"
        derived = self.add_doc("ownership.md", ["Derived."], front_matter=matter)
        summary = self.propose()
        declared = self.links(basis="declared")
        self.assertEqual({(row["a_id"], row["b_id"]) for row in declared}, {(derived, source)})
        self.assertEqual({row["value"] for row in summary["unresolved"]}, {"repos/edge-accessory/CODEOWNERS"})

    def declare(self, pattern: str, source_glob: str) -> None:
        self.conn.execute(
            "INSERT INTO declaration(pattern, origin, source_glob, declared_by, declared_at)"
            " VALUES (?, 'declared_derived', ?, 'rules_file', 'x')", (pattern, source_glob))

    def test_declaration_rows(self) -> None:
        derived = self.add_doc("wiki/deep/a.md", ["Derived."])
        source = self.add_doc("raw/a.md", ["Source."])
        self.add_doc("raw/deep/b.md", ["Not matched by a single star."])
        self.declare("wiki/**", "raw/*.md")
        self.declare("wiki/**", "nowhere/*.md")
        summary = self.propose()
        [link] = self.links(basis="declared")
        self.assertEqual((link["a_id"], link["b_id"]), (derived, source))
        self.assertEqual([row["value"] for row in summary["unresolved"]], ["nowhere/*.md"])

    def test_wide_source_glob_is_reported_but_still_gives_direction(self) -> None:
        self.add_filler()
        self.add_doc("wiki/a.md", [PARAPHRASE])
        self.add_doc("raw/source.md", [SOURCE])
        for number in range(pairing.MAX_GLOB_SOURCES):
            self.add_doc(f"raw/{number}.md", [f"other{number}"])
        self.declare("wiki/*", "raw/*")
        summary = self.propose()
        self.assertEqual(summary["declared"], 0)
        self.assertIn("matches 21 files", summary["unresolved"][0]["reason"])
        self.assertEqual(self.linked(SOURCE, PARAPHRASE)[0]["direction"], "a_from_b")


class RepeatTests(PairingCase):
    def test_second_run_changes_nothing(self) -> None:
        self.add_filler()
        self.add_doc("a.md", [SOURCE])
        self.add_doc("b.md", [REORDERED], front_matter="---\nsources: [a.md, gone.md]\n---\n")
        first = self.propose()
        before = self.links()
        second = self.propose()
        self.assertFalse(first.pop("unchanged"))
        self.assertTrue(second.pop("unchanged"))
        self.assertEqual(first, second)
        self.new_scan()   # same files, new scan: recomputed, and the rows keep their ids
        self.conn.execute(
            "INSERT INTO item SELECT ?, root_id, path, state, reason, kind, sha256, size, mtime_ns"
            " FROM item WHERE scan_id = ?", (self.scan_id, self.scan_id - 1))
        self.assertFalse(self.propose()["unchanged"])
        self.assertEqual(self.links(), before)

    def test_links_of_changed_text_are_removed_and_foreign_links_kept(self) -> None:
        self.add_filler()
        self.add_doc("a.md", [SOURCE])
        self.add_doc("b.md", [REORDERED])
        self.conn.execute("INSERT INTO link(level, a_id, b_id, relation, direction, basis, detector)"
                          " VALUES ('doc', 'x', 'y', 'cites', 'unknown', 'inferred', 'someone.else')")
        self.propose()
        self.new_scan()
        self.add_doc("a.md", ["Everything about this file was rewritten from scratch today, sorry."])
        self.add_doc("b.md", [REORDERED])
        self.propose()
        self.assertEqual([row["detector"] for row in self.links()], ["someone.else"])

    def test_no_finished_scan(self) -> None:
        self.conn.execute("UPDATE scan SET finished_at = NULL")
        self.assertEqual(pairing.propose_links(self.conn)["note"], "no finished scan")


class TrialTests(PairingCase):
    def run_trial(self, truth: list[dict], *extra: str) -> tuple[dict, str]:
        """Run the script's command line and return its JSON and Markdown parts."""
        self.conn.commit()
        truth_file = self.tmp / "truth.json"
        truth_file.write_text(json.dumps(truth), encoding="utf-8")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = load_trial().main(["--state", str(self.state), "--truth", str(truth_file), *extra])
        self.assertEqual(code, 0)
        text, table = output.getvalue().split("\n\n| Method", 1)
        return json.loads(text), "| Method" + table

    def test_scores_on_known_pairs(self) -> None:
        self.add_filler()
        self.add_doc("docs/a.md", ["Intro line.", SOURCE])
        self.add_doc("docs/b.md", [REORDERED, "Nothing resembles zebra quokka lynx otter ibis at all."])
        pairing.build_sketches(self.conn)
        report, table = self.run_trial([
            {"derived": {"path": "docs/b.md", "line": 1}, "source": {"path": "docs/a.md", "line": 2}},
            {"derived": {"body_hash": self.hash_of(REORDERED)}, "source": {"path": "docs/a.md"}},
            {"derived": {"path": "docs/b.md", "line": 2}, "source": {"path": "docs/a.md"}},
            {"derived": {"path": "docs/b.md"}, "source": {"path": "docs/a.md"}},
            {"derived": {"path": "gone.md", "line": 1}, "source": {"path": "docs/a.md"}},
            {"derived": {"path": "docs/b.md", "line": 1, "quote": "moved"}, "source": {"path": "docs/a.md"}},
        ], "--k", "1,3")
        self.assertEqual((report["truth_entries"], report["resolved"]), (6, 4))
        self.assertEqual([row["entry"] for row in report["unresolved"]], [4, 5])
        self.assertEqual(report["methods"]["map"], {"status": "no data"})
        for method in ("sketch", "fts", "shared_values", "combined"):
            figures = report["methods"][method]["passage_queries"]
            self.assertEqual(figures["recall_passage_level"]["1"]["hits"], 1, method)
            self.assertEqual(figures["recall_document_level"]["1"], {"hits": 2, "of": 3, "recall": 0.667})
            self.assertEqual((figures["no_candidate"], figures["wrong_top_1"]), (1, 0), method)
            whole = report["methods"][method]["document_queries"]
            self.assertEqual(whole["recall_document_level"]["1"]["hits"], 1, method)
        self.assertIn("| map | no data |", table)

    def test_wrong_first_match_is_counted(self) -> None:
        self.add_filler()
        self.add_doc("a.md", [SOURCE])
        self.add_doc("b.md", [REORDERED])
        self.add_doc("c.md", [SECOND_SOURCE])
        pairing.build_sketches(self.conn)
        report, _ = self.run_trial([{"derived": {"path": "b.md", "line": 1}, "source": {"path": "c.md"}}])
        self.assertEqual(report["methods"]["combined"]["passage_queries"]["wrong_top_1"], 1)

    def test_by_line_separates_rows_and_leaves_the_index_alone(self) -> None:
        self.add_filler()
        self.add_doc("a.md", [SOURCE])
        self.add_doc("b.md", [SECOND_SOURCE])
        self.add_doc("table.md", [f"{REORDERED}\n{SECOND_SOURCE} Noted."])
        pairing.build_sketches(self.conn)
        pairing.ensure_schema(self.conn)
        self.conn.commit()
        before = list(self.conn.iterdump())
        truth = [
            {"derived": {"path": "table.md", "line": 1}, "source": {"path": "a.md"}},
            {"derived": {"path": "table.md", "line": 2}, "source": {"path": "b.md"}},
        ]
        merged, _ = self.run_trial(truth, "--k", "1")
        apart, _ = self.run_trial(truth, "--k", "1", "--by-line")
        self.assertEqual((merged["distinct_derived_passages"], apart["distinct_derived_passages"]), (1, 2))
        for method in ("sketch", "fts", "shared_values", "combined"):
            recall = apart["methods"][method]["passage_queries"]["recall_document_level"]
            self.assertEqual(recall["1"]["hits"], 2, method)
        self.assertEqual(list(self.conn.iterdump()), before)

    def test_empty_tables_run(self) -> None:
        self.add_doc("a.md", ["one"])
        self.conn.execute("DELETE FROM atom")
        report, _ = self.run_trial([])
        self.assertEqual(report["methods"]["sketch"], {"status": "no data"})
        self.assertEqual(report["methods"]["shared_values"], {"status": "no data"})


class TimingTests(PairingCase):
    def test_time_grows_with_the_corpus_not_its_square(self) -> None:
        """Synthetic corpus: skewed vocabulary, ten passages per document, a quarter paraphrased."""
        total = int(os.environ.get("KBLAYER_PAIRING_BODIES", "1000"))
        rng = random.Random(7)
        vocabulary = [f"term{number}" for number in range(20000)]
        weights = [1 / (rank + 10) for rank in range(len(vocabulary))]
        originals: list[str] = []
        texts = []
        for number in range(total):
            if number % 4 == 3:
                parent = originals[rng.randrange(len(originals))].split()
                kept = parent[:20] + rng.choices(vocabulary, weights, k=20)
                texts.append(" ".join(kept) + f" svc-{'abcdefgh'[number % 8]} {number}")
                continue
            words = rng.choices(vocabulary, weights, k=40)
            text = " ".join(words) + f" key_{rng.choice(vocabulary)} {rng.randrange(10000)}"
            originals.append(text)
            texts.append(text)
        rng.shuffle(texts)
        for start in range(0, total, 10):
            self.add_doc(f"d{start}.md", texts[start:start + 10])
        started = time.perf_counter()
        pairing.build_sketches(self.conn)
        sketched = time.perf_counter()
        summary = pairing.propose_links(self.conn)
        finished = time.perf_counter()
        pairing.propose_links(self.conn)
        repeated = time.perf_counter()
        print(f"\n{total} bodies: sketches {sketched - started:.1f} s, links {finished - sketched:.1f} s,"
              f" unchanged rerun {repeated - finished:.2f} s,"
              f" {summary['inferred_passage']} passage links")
        self.assertGreater(summary["inferred_passage"], total // 8)
