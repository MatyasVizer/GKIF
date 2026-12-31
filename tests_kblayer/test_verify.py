"""Tests for kblayer.verify: one consistent index, then one deliberate break at a time."""

from __future__ import annotations

import json
import sqlite3
import unittest
import zlib

from kblayer import pipeline, redact, scan, store, trace, verify
from tests_kblayer.helpers import TempCase

VERSION = "atoms-test-1"
PARTS = {"a.md": ["timeout 30s\n", "\n\n", "retry\n"], "b.md": ["timeout 60s\n"]}
#: The finding says that b.md differs from a.md; both sides state where they are.
DETAIL = json.dumps({side: {"root_id": 1, "root": "app", "path": path, "line": 1}
                     for side, path in (("left_at", "b.md"), ("right_at", "a.md"))})


class VerifyTest(TempCase):
    def build(self) -> sqlite3.Connection:
        """Write a small consistent index directly through the schema."""
        conn = self.index()
        conn.execute("INSERT INTO root(root_id, path, label) VALUES (1, 'C:/app', 'app')")
        conn.execute("INSERT INTO scan VALUES (1, 't', '2026-12-22T00:00:00Z', 'manifest', '0')")
        self.sha, self.body = {}, {}
        scan.ensure_schema(conn)
        for name, parts in PARTS.items():
            text = "".join(parts)
            sha = self.sha[name] = store.put_blob(conn, text.encode())
            conn.execute(
                "INSERT INTO item VALUES (1, 1, ?, 'captured', '', 'doc', ?, ?, 0)", (name, sha, len(text))
            )
            conn.execute("INSERT INTO scan_redaction VALUES (?, ?, 0, ?, '[]')",
                         (sha, redact.RULES_VERSION, sha))
            doc = conn.execute(
                "INSERT INTO doc_text(sha256, canon_version, text) VALUES (?, 'c1', ?)", (sha, text)
            ).lastrowid
            position = 0
            for order, part in enumerate(parts):
                body = store.put_body(conn, part)
                self.body.setdefault(name, body)
                conn.execute(
                    "INSERT INTO passage(doc_text_id, ord, start_char, end_char, start_line, end_line, "
                    "kind, body_hash) VALUES (?, ?, ?, ?, ?, ?, 'para', ?)",
                    (doc, order, position, position + len(part), order + 1, order + 1, body),
                )
                position += len(part)
        conn.execute("INSERT INTO item VALUES (1, 1, 'c.bin', 'unsupported_type', '.bin', 'other', NULL, 3, 0)")
        for row in conn.execute("SELECT body_hash, text FROM body").fetchall():
            count = int(row["text"].startswith("timeout"))
            if count:
                conn.execute(
                    "INSERT INTO atom(body_hash, type, raw, norm, start, end, extractor_version) "
                    "VALUES (?, 'duration', ?, ?, 8, 11, ?)",
                    (row["body_hash"], row["text"][8:11], row["text"][8:11], VERSION),
                )
            conn.execute("INSERT INTO atom_run VALUES (?, ?, ?)", (row["body_hash"], VERSION, count))
        self.add_link(conn, self.sha["b.md"], self.sha["a.md"], {"declared_by": "front_matter"})
        conn.execute(
            "INSERT INTO finding VALUES ('f1f1f1f1f1f1f1f1', 'value_differs', ?, ?, ?, 'd', 1, 1)",
            (self.body["b.md"], self.body["a.md"], DETAIL),
        )
        conn.commit()
        self.trace_conn = self.trace()
        if not self.trace_conn.execute("SELECT 1 FROM trace").fetchone():
            for path in ("a.md", "b.md"):
                trace.record(self.trace_conn, session_id="s", agent="cli", surface="cli",
                             tool="find", paths=[path], coverage_level="cli_only")
        pipeline._append_scan_event(conn, 1, [])
        return conn

    def add_link(self, conn, a, b, evidence, basis="declared", direction="a_from_b"):
        conn.execute(
            "INSERT INTO link(level, a_id, b_id, relation, direction, basis, detector, evidence_json) "
            "VALUES ('doc', ?, ?, 'declared_source', ?, ?, 'test', ?)",
            (a, b, direction, basis, json.dumps(evidence)),
        )

    def results(self, conn, **options):
        return {check["name"]: check for check in verify.run(conn, **options)["checks"]}

    def assert_fails(self, conn, *names):
        """Exactly these checks fail."""
        failed = {name for name, check in self.results(conn).items() if check["result"] == "fail"}
        self.assertEqual(failed, set(names))

    # ---- the consistent and the empty index

    def test_consistent_index_passes_every_check(self):
        result = verify.run(self.build())
        self.assertEqual({c["name"]: c["result"] for c in result["checks"]},
                         {name: "pass" for name, _ in verify.CHECKS})
        self.assertTrue(result["ok"])

    def test_empty_index_has_nothing_to_check(self):
        result = verify.run(self.index())
        self.assertEqual({c["result"] for c in result["checks"]}, {"nothing to check"})
        self.assertIn(f"{len(verify.CHECKS)} had nothing to check", result["summary"])

    # ---- one break at a time

    def test_invalid_state(self):
        conn = self.build()
        conn.execute("PRAGMA ignore_check_constraints = ON")
        conn.execute("UPDATE item SET state = 'fine' WHERE path = 'c.bin'")
        self.assert_fails(conn, "item_states", "ledger_matches_scan_events")

    def test_state_changed_without_an_event(self):
        conn = self.build()
        conn.execute("UPDATE item SET state = 'hidden' WHERE path = 'c.bin'")
        self.assert_fails(conn, "ledger_matches_scan_events")

    def test_ledger_row_deleted(self):
        conn = self.build()
        conn.execute("DELETE FROM item WHERE path = 'c.bin'")
        self.assert_fails(conn, "ledger_matches_scan_events")
        row = self.results(conn)["ledger_matches_scan_events"]["offending"][0]
        self.assertEqual((row["entries_then"], row["entries_now"]), (3, 2))

    def test_blob_replaced(self):
        conn = self.build()
        conn.execute("UPDATE blob SET raw = ? WHERE sha256 = ?", (zlib.compress(b"forged"), self.sha["a.md"]))
        self.assert_fails(conn, "captured_bytes", "decoded_text")

    def test_blob_unreadable(self):
        conn = self.build()
        conn.execute("UPDATE blob SET raw = x'00' WHERE sha256 = ?", (self.sha["a.md"],))
        self.assert_fails(conn, "captured_bytes", "decoded_text")

    def test_blob_missing(self):
        conn = self.build()
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.execute("DELETE FROM blob WHERE sha256 = ?", (self.sha["a.md"],))
        self.assert_fails(conn, "captured_bytes", "decoded_text", "references_exist")

    def test_gap_and_overlap(self):
        for change, word in (("start_char + 1", "gap"), ("start_char - 1", "overlap")):
            with self.subTest(word):
                conn = self.build() if word == "gap" else conn
                conn.execute(f"UPDATE passage SET start_char = {change} WHERE ord = 1")
                self.assert_fails(conn, "passages_tile_text", "passage_text")
                found = self.results(conn)["passages_tile_text"]["offending"][0]["problem"]
                self.assertTrue(found.startswith(word))
                conn.rollback()

    def test_last_passage_deleted(self):
        conn = self.build()
        conn.execute("DELETE FROM passage WHERE ord = 2")
        self.assert_fails(conn, "passages_tile_text")

    def test_document_text_changed(self):
        conn = self.build()
        conn.execute("UPDATE doc_text SET text = replace(text, '30s', '99s')")
        self.assert_fails(conn, "decoded_text", "passage_text")

    def test_body_text_changed(self):
        conn = self.build()
        conn.execute("UPDATE body SET text = 'timeout 99s\n' WHERE body_hash = ?", (self.body["a.md"],))
        self.assert_fails(conn, "passage_text", "atom_text")

    def test_atom_changed(self):
        conn = self.build()
        conn.execute("UPDATE atom SET raw = '99s' WHERE body_hash = ?", (self.body["a.md"],))
        self.assert_fails(conn, "atom_text")

    def test_atom_deleted(self):
        conn = self.build()
        conn.execute("DELETE FROM atom WHERE body_hash = ?", (self.body["a.md"],))
        self.assert_fails(conn, "atom_runs")

    def test_extractor_result_missing(self):
        conn = self.build()
        conn.execute("DELETE FROM atom_run WHERE count = 0")
        self.assert_fails(conn, "atom_runs")

    def test_older_extractor_version_does_not_need_every_body(self):
        conn = self.build()
        conn.execute("DELETE FROM atom_run")
        conn.execute("DELETE FROM atom")
        conn.execute("INSERT INTO atom_run VALUES (?, 'old', 0)", (self.body["a.md"],))
        conn.execute("INSERT INTO atom_run SELECT body_hash, 'new', 0 FROM body")
        self.assertEqual(self.results(conn)["atom_runs"]["result"], "pass")

    def test_link_endpoint_and_finding_side_missing(self):
        conn = self.build()
        self.add_link(conn, "0" * 64, self.sha["a.md"], {"declared_by": "front_matter"})
        conn.execute("INSERT INTO finding VALUES ('f2', 'unverifiable', 'gone', '', '{}', 'd', 1, 1)")
        self.assert_fails(conn, "references_exist", "alerts_resolve")
        self.assertEqual(self.results(conn)["references_exist"]["offending_total"], 2)

    def test_declared_link_needs_a_declaration(self):
        conn = self.build()
        conn.execute("INSERT INTO declaration VALUES (7, 1, '*', 'declared_derived', '*', 'command', 't')")
        self.add_link(conn, self.sha["b.md"], self.sha["b.md"], {"decl_id": 7}, direction="unknown")
        self.assert_fails(conn)
        conn.execute("UPDATE link SET evidence_json = '{\"decl_id\": 8}' WHERE direction = 'unknown'")
        self.assert_fails(conn, "declared_basis")

    def test_inferred_link_relabelled_as_declared(self):
        conn = self.build()
        conn.execute("UPDATE link SET evidence_json = '{\"shared\": 4}'")
        self.assert_fails(conn, "declared_basis")

    def test_cycle(self):
        conn = self.build()
        conn.execute("DELETE FROM link")
        evidence = {"declared_by": "front_matter"}
        self.add_link(conn, self.sha["a.md"], self.sha["b.md"], evidence)
        self.add_link(conn, self.sha["b.md"], self.sha["a.md"], evidence)
        self.assert_fails(conn, "declared_derivation_acyclic")
        conn.execute("UPDATE link SET direction = 'b_from_a' WHERE a_id = ?", (self.sha["b.md"],))
        self.assert_fails(conn)

    def test_self_reference_is_a_cycle(self):
        conn = self.build()
        self.add_link(conn, self.sha["a.md"], self.sha["a.md"], {"declared_by": "front_matter"})
        self.assert_fails(conn, "declared_derivation_acyclic")

    def test_last_event_replaced_with_another_payload(self):
        conn = self.build()
        conn.execute(
            "INSERT OR REPLACE INTO event SELECT seq, kind, replace(payload, 'manifest\"', 'forged\"'), "
            "prev_hash, hash, recorded_at FROM event"
        )
        self.assert_fails(conn, "event_chain", "ledger_matches_scan_events")

    def test_middle_event_deleted(self):
        conn = self.build()
        store.append_event(conn, "note", {"n": 1})
        store.append_event(conn, "note", {"n": 2})
        conn.execute("DELETE FROM event WHERE seq = 2")
        self.assert_fails(conn, "event_chain")

    # ---- the trace and the alerts

    def test_trace_row_changed(self):
        conn = self.build()
        self.trace_conn.execute("UPDATE trace SET paths_json = '[]' WHERE seq = 1")
        self.trace_conn.commit()
        self.assert_fails(conn, "trace_chain")
        self.assertEqual(self.results(conn)["trace_chain"]["offending"][0]["seq"], 1)

    def test_no_trace_is_nothing_to_check(self):
        check = self.results(self.index())["trace_chain"]
        self.assertEqual(check["result"], "nothing to check")
        self.assertFalse((self.state / "trace.sqlite").exists())

    def test_alert_place_that_does_not_hold_its_passage(self):
        for change in (("\"b.md\"", "\"c.bin\""), ("\"line\": 1", "\"line\": 9")):
            with self.subTest(change):
                conn = self.build() if change[0] == "\"b.md\"" else conn
                conn.execute("UPDATE finding SET detail_json = ?", (DETAIL.replace(*change),))
                self.assert_fails(conn, "alerts_resolve")

    # ---- reporting

    def test_only_ten_rows_are_shown_but_all_are_counted(self):
        conn = self.build()
        for number in range(15):
            conn.execute("INSERT INTO finding VALUES (?, 'stale', 'gone', '', '{}', 'd', 1, 1)", (f"x{number}",))
        check = self.results(conn)["references_exist"]
        self.assertEqual((len(check["offending"]), check["offending_total"]), (10, 15))

    def test_a_check_that_cannot_run_fails_without_raising(self):
        conn = self.build()
        conn.execute("DROP TABLE finding")
        check = self.results(conn)["references_exist"]
        self.assertEqual(check["result"], "fail")
        self.assertIn("could not run", check["offending"][0]["problem"])

    def test_recompute_reports_differences_and_changes_nothing(self):
        conn = self.build()

        def same(copy):
            copy.execute("INSERT INTO finding VALUES ('f1f1f1f1f1f1f1f1', 'value_differs', ?, ?, ?, 'd', 1, 1)",
                         (self.body["b.md"], self.body["a.md"], DETAIL))
            copy.commit()

        name = "findings_reproducible"
        self.assertEqual(self.results(conn, recompute=True, compare_run=same)[name]["result"], "pass")
        conn.execute("UPDATE finding SET detail_json = '{\"forged\": 1}'")
        conn.commit()
        self.assertEqual(self.results(conn, recompute=True, compare_run=same)[name]["result"], "fail")
        nothing_found = self.results(conn, recompute=True, compare_run=lambda copy: copy.commit())[name]
        self.assertEqual(nothing_found["offending"][0]["problem"], "stored, but not produced again")
        self.assertEqual(conn.execute("SELECT count(*) FROM finding").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
