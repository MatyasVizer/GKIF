"""Tests for the exposure trace: chaining, tamper detection and summaries."""

from __future__ import annotations

import os
import threading
from unittest import mock

from kblayer import store, trace
from tests_kblayer.helpers import TempCase


class TraceCase(TempCase):
    def add(self, conn, **changes) -> int:
        values = {
            "session_id": "s1", "agent": "claude-code", "surface": "mcp", "tool": "kb_find",
            "query_text": "retry limit", "paths": ["a.md", "b.md", "a.md"],
            "passages": ["h1", "h2"], "verdicts": ["UNVERIFIED"], "scan_id": 1,
            "bytes_served": 10, "coverage_level": "mcp_only",
        }
        return trace.record(conn, **{**values, **changes})


class RecordTests(TraceCase):
    def test_sequence_and_distinct_values(self):
        conn = self.trace()
        self.assertEqual([self.add(conn), self.add(conn)], [1, 2])
        row = conn.execute("SELECT * FROM trace WHERE seq = 1").fetchone()
        self.assertEqual(row["paths_json"], '["a.md","b.md"]')
        self.assertEqual(row["prev_hash"], store.GENESIS_HASH)

    def test_row_is_committed(self):
        self.add(self.trace())
        self.assertEqual(trace.verify_chain(self.trace()), (True, 1, None))

    def test_open_transaction_is_left_to_the_caller(self):
        conn = self.trace()
        conn.execute("BEGIN IMMEDIATE")
        self.add(conn)
        conn.rollback()
        self.assertEqual(trace.verify_chain(conn), (True, 0, None))

    def test_query_text_is_stored_only_on_request(self):
        conn = self.trace()
        self.add(conn)
        self.add(conn, store_query=True)
        self.add(conn, query_text="")
        rows = conn.execute("SELECT query_text, query_hash FROM trace ORDER BY seq").fetchall()
        digest = store.sha256_hex(b"retry limit")
        self.assertEqual(
            [tuple(row) for row in rows], [("", digest), ("retry limit", digest), ("", "")]
        )

    def test_float_is_refused_and_leaves_no_lock(self):
        conn = self.trace()
        with self.assertRaises(TypeError):
            self.add(conn, bytes_served=1.5)
        self.assertFalse(conn.in_transaction)
        self.assertEqual(self.add(conn), 1)

    def test_concurrent_writers_keep_one_chain(self):
        self.trace()  # creates the file before the threads start
        errors = []

        def write():
            conn = store.open_trace(self.state)
            try:
                for _ in range(10):
                    self.add(conn)
            except Exception as error:
                errors.append(error)
            finally:
                conn.close()

        threads = [threading.Thread(target=write) for _ in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])
        self.assertEqual(trace.verify_chain(self.trace()), (True, 40, None))


class VerifyTests(TraceCase):
    def setUp(self):
        super().setUp()
        self.conn = self.trace()
        for number in range(4):
            self.add(self.conn, query_text=f"query {number}")

    def test_intact_chain(self):
        self.assertEqual(trace.verify_chain(self.conn), (True, 4, None))

    def test_every_altered_column_is_detected(self):
        columns = [row["name"] for row in self.conn.execute("PRAGMA table_info(trace)")]
        for column in columns:
            if column == "seq":
                continue
            with self.subTest(column=column):
                self.conn.execute(f"UPDATE trace SET {column} = 7 WHERE seq = 2")
                self.assertEqual(trace.verify_chain(self.conn), (False, 1, 2))
                self.conn.rollback()

    def test_unhashable_value_is_detected(self):
        self.conn.execute("UPDATE trace SET bytes_served = 1.5 WHERE seq = 3")
        self.assertEqual(trace.verify_chain(self.conn), (False, 2, 3))

    def test_deleted_row(self):
        self.conn.execute("DELETE FROM trace WHERE seq = 2")
        self.assertEqual(trace.verify_chain(self.conn), (False, 1, 3))

    def test_deleted_and_renumbered(self):
        self.conn.execute("DELETE FROM trace WHERE seq = 2")
        self.conn.execute("UPDATE trace SET seq = 2 WHERE seq = 3")
        self.assertFalse(trace.verify_chain(self.conn)[0])

    def test_row_inserted_out_of_order(self):
        columns = [row["name"] for row in self.conn.execute("PRAGMA table_info(trace)")]
        others = ", ".join(name for name in columns if name != "seq")
        self.conn.execute(f"INSERT INTO trace(seq, {others}) SELECT 0, {others} FROM trace WHERE seq = 3")
        self.assertEqual(trace.verify_chain(self.conn), (False, 0, 0))

    def test_swapped_rows(self):
        for old, new in ((2, 99), (3, 2), (99, 3)):
            self.conn.execute("UPDATE trace SET seq = ? WHERE seq = ?", (new, old))
        self.assertEqual(trace.verify_chain(self.conn), (False, 1, 2))

    def test_removing_the_newest_row_is_not_detected(self):
        """A documented limit: a shortened chain is still consistent."""
        self.conn.execute("DELETE FROM trace WHERE seq = 4")
        self.assertEqual(trace.verify_chain(self.conn), (True, 3, None))


class ConclusionTests(TraceCase):
    def test_content_is_part_of_the_chain(self):
        conn = self.trace()
        self.add(conn)
        self.add(conn, tool="kb_conclude", conclusion={"question": "q", "conclusions": []})
        self.add(conn)
        self.assertEqual(trace.verify_chain(conn), (True, 3, None))
        self.assertEqual(trace.conclusions(conn), {2: {"question": "q", "conclusions": []}})
        conn.execute("UPDATE trace_conclusion SET content_json = '{}'")
        self.assertEqual(trace.verify_chain(conn), (False, 1, 2))

    def test_opt_out_variable(self):
        for text, kept in (("0", False), ("1", True), ("", True)):
            with mock.patch.dict(os.environ, {"KBLAYER_TRACE_QUERIES": text}):
                self.assertEqual(trace.queries_kept(), kept)


class SummaryTests(TraceCase):
    def test_counts(self):
        conn = self.trace()
        self.add(conn, coverage_level="mcp_and_file_hooks")
        self.add(conn, tool="kb_check", paths=["c.md"], verdicts=["STALE", "UNVERIFIED"],
                 truncated=True)
        self.add(conn, session_id="s2", surface="hook", tool="Read", passages=["h3"],
                 coverage_level="mcp_and_file_hooks", outcome="error")

        everything = trace.summarize(conn)
        self.assertEqual((everything["sessions"], everything["rows"]), (2, 3))
        self.assertEqual(everything["by_tool"], {"Read": 1, "kb_check": 1, "kb_find": 1})
        self.assertEqual(everything["by_surface"], {"hook": 1, "mcp": 2})
        self.assertEqual(everything["by_outcome"], {"error": 1, "ok": 2})
        self.assertEqual(everything["paths"], ["a.md", "b.md", "c.md"])
        self.assertEqual(everything["passages"], ["h1", "h2", "h3"])
        self.assertEqual(everything["verdicts"], {"STALE": 1, "UNVERIFIED": 3})
        self.assertEqual((everything["bytes_served"], everything["truncated"]), (30, 1))
        self.assertEqual(everything["coverage_level"], "mcp_only")

        one = trace.summarize(conn, "s2")
        self.assertEqual((one["sessions"], one["rows"], one["passages"]), (1, 1, ["h3"]))
        self.assertEqual(one["coverage_level"], "mcp_and_file_hooks")

    def test_empty_trace(self):
        summary = trace.summarize(self.trace(), "nobody")
        self.assertEqual((summary["rows"], summary["coverage_level"]), (0, None))
