"""Tests for kblayer.pipeline, with stand-ins for every stage."""

from __future__ import annotations

import json
import unittest

from kblayer import pipeline, store, verify
from tests_kblayer.helpers import TempCase

ORDER = ["scan", "atoms", "sketches", "sysmap", "links", "revisions", "findings", "conformance"]


class PipelineTest(TempCase):
    def setUp(self) -> None:
        super().setUp()
        self.root = self.make_root("app", {"a.md": "hello"})
        self.calls: list[str] = []

    def fake_scan(self, conn, roots):
        self.calls.append("scan")
        self.assertEqual(roots, [self.root])
        conn.execute("INSERT OR IGNORE INTO root(root_id, path, label) VALUES (1, ?, 'app')",
                     (store.posix(self.root),))
        scan_id = conn.execute(
            "INSERT INTO scan(started_at, finished_at, manifest_digest, tool_version) "
            "VALUES ('t', 't', 'digest-1', '0')"
        ).lastrowid
        conn.execute(
            "INSERT INTO item(scan_id, root_id, path, state, kind) VALUES (?, 1, 'a.md', 'empty', 'doc')",
            (scan_id,),
        )
        return {"scan_id": scan_id}

    def stages(self, **replacements):
        def named(name):
            def stage(conn):
                self.calls.append(name)
                return {"stage": name}
            return stage

        stages = {name: named(name) for name in ORDER[1:]}
        return {"scan": self.fake_scan, **stages, **replacements}

    def test_stages_run_in_order_and_the_scan_is_recorded(self):
        result = pipeline.run(self.state, [self.root], stages=self.stages())
        self.assertEqual(self.calls, ORDER)
        self.assertEqual(list(result["stages"]), ORDER)
        self.assertTrue(result["ok"])
        self.assertEqual(result["not_completed"], [])
        for stage in result["stages"].values():
            self.assertIs(type(stage["ms"]), int)
        conn = self.index()
        event = conn.execute("SELECT kind, payload FROM event").fetchone()
        payload = json.loads(event["payload"])
        self.assertEqual(event["kind"], "scan")
        self.assertEqual(payload["scan_id"], result["scan_id"])
        self.assertEqual(payload["manifest_digest"], "digest-1")
        self.assertEqual(payload["entries"], 1)
        self.assertEqual(verify.check_ledger_events(conn).offending, [])

    def test_failing_stage_is_reported_and_independent_stages_still_run(self):
        def broken(conn):
            conn.execute("INSERT INTO meta(key, value) VALUES ('half', 'written')")
            raise RuntimeError("no atoms today")

        result = pipeline.run(self.state, [self.root], stages=self.stages(atoms=broken))
        self.assertEqual(self.calls, ["scan", "sketches", "sysmap"])
        self.assertFalse(result["ok"])
        self.assertEqual(result["not_completed"], ["atoms", "links", "revisions", "findings", "conformance"])
        self.assertIn("no atoms today", result["stages"]["atoms"]["error"])
        self.assertEqual(result["stages"]["links"]["status"], "skipped")
        self.assertIn("atoms", result["message"])
        conn = self.index()
        self.assertIsNone(conn.execute("SELECT 1 FROM meta WHERE key = 'half'").fetchone())
        payload = json.loads(conn.execute("SELECT payload FROM event").fetchone()["payload"])
        self.assertEqual(payload["stages_not_completed"], ["atoms", "links", "revisions", "findings", "conformance"])

    def test_failing_scan_skips_everything_and_records_no_event(self):
        def broken(conn, roots):
            raise OSError("disk gone")

        result = pipeline.run(self.state, [self.root], stages=self.stages(scan=broken))
        self.assertEqual(self.calls, [])
        self.assertEqual(result["not_completed"], ORDER)
        self.assertIsNone(result["scan_id"])
        self.assertEqual(self.index().execute("SELECT count(*) FROM event").fetchone()[0], 0)

    def test_state_directory_inside_a_root_is_refused_before_anything_is_created(self):
        state = self.root / "state"
        with self.assertRaisesRegex(ValueError, "inside scanned root"):
            pipeline.run(state, [self.root], stages=self.stages())
        self.assertFalse(state.exists())
        self.assertEqual(self.calls, [])

    def test_missing_root_and_unknown_stage_are_refused(self):
        with self.assertRaisesRegex(ValueError, "not a folder"):
            pipeline.run(self.state, [self.roots / "absent"])
        with self.assertRaisesRegex(ValueError, "no root"):
            pipeline.run(self.state, [])
        with self.assertRaisesRegex(ValueError, "unknown stages"):
            pipeline.run(self.state, [self.root], stages={"typo": None})


if __name__ == "__main__":
    unittest.main()
