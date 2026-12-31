"""Declared places of facts. The names are invented and occur in no test estate."""

from __future__ import annotations

import json
import unittest

from kblayer import conformance, pipeline
from tests_kblayer.helpers import TempCase

PLAIN = {f"services/{name}/main.py": "x = 1\n" for name in ("quillfin", "marblewick", "thornby")}
BOOK = ("[[station]]\ncalled = \"quillfin\"\nlooked_after = \"ash\"\nasks = [\"thornby\"]\n[station.numbers]\nwait = 12\n"
        "[[station]]\ncalled = \"marblewick\"\nlooked_after = \"birch\"\nasks = []\n[station.numbers]\nwait = 30\n")


def entry(**keys: str) -> str:
    return "[[fact]]\n" + "".join(f'{key} = "{value}"\n' for key, value in keys.items())


class DeclaredTest(TempCase):
    def scan(self, declaration: str, files: dict[str, str], page: str = "# x\n") -> dict:
        roots = [self.make_root("harbour", {**PLAIN, **files, "docs/kblayer-sources.toml": declaration}),
                 self.make_root("handbook", {"page.md": page})]
        self.summary = pipeline.run(self.state, roots)
        self.assertTrue(self.summary["ok"], self.summary)
        self.conn = self.index()
        return self.summary

    def facts(self) -> list[tuple]:
        return sorted(tuple(row) for row in self.conn.execute(
            "SELECT n.name, f.kind, f.value, f.environment FROM sysmap_fact f JOIN map_node n"
            " ON n.node_id = f.service_id WHERE f.origin = 'declared'"))

    def details(self, display: int = 1) -> list[dict]:
        return [json.loads(row[0]) for row in self.conn.execute(
            "SELECT detail_json FROM finding WHERE display = ? AND detector LIKE 'conformance.%'", (display,))]

    def refusals(self) -> list[str]:
        facts = [row for row in self.unparsed() if row["path"].endswith("kblayer-sources.toml")]
        return [row["reason"] for row in facts]

    def unparsed(self) -> list[dict]:
        from kblayer import sysmap

        result = sysmap.build(self.conn)
        self.conn.rollback()
        return result["unparsed"]

    def test_words_that_no_vocabulary_knows(self):
        self.scan(entry(kind="owner", files="book.toml", service="called", value="looked_after")
                  + entry(kind="dependencies", files="book.toml", service="called", value="asks")
                  + entry(kind="timeout", files="book.toml", service="called", value="numbers.wait", unit="s"),
                  {"book.toml": BOOK}, "# quillfin\n\n- Owner: birch\n- Calls: marblewick\n- Timeout: 9 s\n")
        self.assertEqual(self.facts(), [
            ("marblewick", "dependency", "", ""), ("marblewick", "owner", "birch", ""), ("marblewick", "timeout", "30 s", ""),
            ("quillfin", "dependency", "thornby", ""), ("quillfin", "owner", "ash", ""), ("quillfin", "timeout", "12 s", "")])
        found = self.details()
        self.assertEqual({(d["left"]["raw"], d["right"]["raw"]) for d in found}, {
            ("birch", "ash"), ("marblewick", "no marblewick"), ("no thornby", "thornby"), ("9 s", "12 s")})
        self.assertEqual({(d["basis"], d["found_by"]) for d in found}, {("declared", "declared source")})

    def test_a_declared_place_outranks_the_others(self):
        self.scan(entry(kind="owner", files="who/*.yaml", service="@key", value="team"),
                  {"who/all.yaml": "quillfin: ash\nthornby: {team: birch}\n",
                   "CODEOWNERS": "/services/quillfin/ @harbour/cedar\n"}, "# quillfin\n\n- Owner: cedar\n")
        self.assertEqual([(d["left"]["raw"], d["right"]["raw"]) for d in self.details()], [("cedar", "ash")])

    def test_file_folder_and_environment(self):
        self.scan(entry(kind="port", files="harbour:ports/*.yaml", service="@file", value="n", environment="live")
                  + entry(kind="rate", files="*/*/edge.yaml", service="@folder", value="cap", unit="per minute"),
                  {"ports/thornby.yaml": "n: 7030\n", "services/marblewick/edge.yaml": "cap: 80\n"})
        self.assertEqual(self.facts(), [("marblewick", "requests_per_minute", "80", ""), ("thornby", "port", "7030", "prod")])

    def test_services_that_only_the_declared_register_lists(self):
        self.scan(entry(kind="owner", files="book.toml", service="called", value="looked_after"),
                  {"book.toml": BOOK.replace("quillfin", "vexley")})
        self.assertIn(("vexley", "owner", "ash", ""), self.facts())

    def test_entries_that_cannot_be_used_are_reported(self):
        self.scan(entry(kind="colour", files="a", service="b", value="c") + entry(kind="owner", files="a")
                  + entry(kind="owner", files="missing.yaml", service="b", value="c"), {})
        reasons = " | ".join(self.refusals())
        for part in ("fact 1: unknown kind", "fact 2: missing: service, value", "fact 3: no value of a known service"):
            self.assertIn(part, reasons)


if __name__ == "__main__":
    unittest.main()
