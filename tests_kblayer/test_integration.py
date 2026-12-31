"""End-to-end checks written by the lead for seams found during integration.

Each test runs the real pipeline (no stand-ins) on a tiny estate.
"""

from __future__ import annotations

import unittest

from kblayer import api, pipeline, store
from tests_kblayer.helpers import TempCase

SPEC = (
    "---\norigin: original\n---\n# Payment API\n\n## Timeouts\n\n"
    "The request timeout is 30 seconds. Clients retry at most 3 times.\n"
)
DERIVED = (
    "---\norigin: derived\nderived_from: {source}\n---\n# Payments overview\n\n## Timeouts\n\n"
    "Requests time out after 60 seconds, and clients retry up to 3 times.\n"
)


class DerivedPageDiffersFromItsSource(TempCase):
    """The product's core case: a derived page states a different value than its source."""

    def _check(self, path: str) -> dict:
        conn = self.index()
        result = api.check(conn, [{"path": path}])
        return result["items"][0]

    def test_same_root(self) -> None:
        root = self.make_root("kb", {
            "specs/pay.md": SPEC,
            "docs/pay.md": DERIVED.format(source="specs/pay.md"),
        })
        summary = pipeline.run(self.state, [root])
        self.assertTrue(summary["ok"], summary)
        item = self._check(str(root / "docs" / "pay.md"))
        self.assertEqual(item["verdict"], "DIFFERS_FROM_SOURCE")
        self.assertEqual(item["origin"], "declared_derived")
        self.assertIn("probable source", " ".join(r["text"] for r in item["reasons"]))

    def test_wiki_beside_the_repository_it_describes(self) -> None:
        """Sources named as ``repos/<repository>/...`` resolve across roots."""
        repo = self.make_root("repos/payments", {"specs/pay.md": SPEC})
        wiki = self.make_root("wiki", {
            "pay.md": DERIVED.format(source="repos/payments/specs/pay.md"),
        })
        summary = pipeline.run(self.state, [repo, wiki])
        self.assertTrue(summary["ok"], summary)
        links = summary["stages"]["links"]["summary"]
        self.assertEqual(links["unresolved"], [])
        self.assertGreaterEqual(links["declared"], 1)
        item = self._check(str(wiki / "pay.md"))
        self.assertEqual(item["verdict"], "DIFFERS_FROM_SOURCE")

    def test_matching_page_is_not_flagged(self) -> None:
        root = self.make_root("kb", {
            "specs/pay.md": SPEC,
            "docs/pay.md": DERIVED.format(source="specs/pay.md").replace("60 seconds", "30 seconds"),
        })
        pipeline.run(self.state, [root])
        item = self._check(str(root / "docs" / "pay.md"))
        self.assertNotIn(item["verdict"], ("DIFFERS_FROM_SOURCE", "CONTESTED", "STALE"))


class EveryEntryIsAccountedFor(TempCase):
    """The defect of the frozen prototype: files it could not read vanished without a trace."""

    def test_unreadable_and_hidden_files_get_a_state(self) -> None:
        root = self.make_root("kb", {
            "a.md": "# A\n\nService A depends on service B.\n",
            "b.txt": "plain text note\n",
            "c.pdf": b"%PDF-1.4 fake\x00\x01",
            ".hidden.md": "# hidden\n",
        })
        summary = pipeline.run(self.state, [root])
        scan = summary["stages"]["scan"]["summary"]
        self.assertEqual(scan["entries"], 4)
        self.assertEqual(sum(scan["by_state"].values()), 4)
        conn = self.index()
        states = {
            row["path"]: row["state"]
            for row in conn.execute("SELECT path, state FROM item WHERE scan_id = ?", (scan["scan_id"],))
        }
        self.assertEqual(states["a.md"], "captured")
        self.assertEqual(states["b.txt"], "captured")
        self.assertNotEqual(states["c.pdf"], "captured")
        self.assertEqual(states[".hidden.md"], "hidden")
        self.assertIsNotNone(store.latest_scan_id(conn))


if __name__ == "__main__":
    unittest.main()
