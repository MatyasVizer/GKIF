"""Tests for kblayer.alerts: findings written directly, rendered and checked in every format."""

from __future__ import annotations

import html.parser
import json
import unittest

from kblayer import alerts, store, trace, verdicts
from tests_kblayer.helpers import TempCase

HOSTILE = "limit is 5 <script>alert(1)</script> ``` [x](http://evil.example) @everyone & \"q\"\n"


class AlertsCase(TempCase):
    """An index with one root; ``put`` adds a file of one passage, ``find`` a finding."""

    def setUp(self) -> None:
        super().setUp()
        self.conn = self.index()
        self.root_path = store.posix(self.make_root("kb", {}))
        self.conn.execute("INSERT INTO root VALUES (1, ?, 'kb')", (self.root_path,))
        self.scan(1)

    def scan(self, scan_id: int, compared: bool = True) -> None:
        self.scan_id = scan_id
        self.conn.execute("INSERT INTO scan VALUES (?, 't', '2026-12-23T00:00:00Z', 'm', '0')", (scan_id,))
        if compared:
            self.conn.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)",
                              (verdicts.COMPARED_SCAN_KEY, str(scan_id)))
        self.conn.commit()

    def put(self, path: str, text: str, state: str = "captured") -> str:
        sha = store.put_blob(self.conn, text.encode()) if state == "captured" else None
        self.conn.execute("INSERT INTO item VALUES (?, 1, ?, ?, '', 'doc', ?, 1, 0)",
                          (self.scan_id, path, state, sha))
        body = store.put_body(self.conn, text)
        doc = self.conn.execute("INSERT OR IGNORE INTO doc_text(sha256, canon_version, text) "
                                "VALUES (?, 'c', ?)", (sha, text)) if sha else None
        if doc and doc.rowcount:
            self.conn.execute(
                "INSERT INTO passage(doc_text_id, ord, start_char, end_char, start_line, end_line, kind, "
                "body_hash) VALUES (?, 0, 0, ?, 1, 1, 'para', ?)", (doc.lastrowid, len(text), body))
        return body

    def find(self, kind: str, here: tuple[str, str], there: tuple[str, str] | None = None, *,
             basis: str | None = "declared", display: int = 1, **extra) -> str:
        detail = {"left_at": {"root_id": 1, "root": "kb", "path": here[0], "line": 1}, **extra}
        if basis:
            detail["basis"] = basis
        if there:
            detail["right_at"] = {"root_id": 1, "root": "kb", "path": there[0], "line": 1}
        finding_id = store.digest([kind, here, there])
        self.conn.execute("INSERT OR REPLACE INTO finding VALUES (?, ?, ?, ?, ?, 'test', ?, ?)",
                          (finding_id, kind, here[1], there[1] if there else "", json.dumps(detail),
                           display, self.scan_id))
        self.conn.commit()
        return finding_id

    def differs(self, name: str = "a.md", text: str = "timeout 60 s\n", **options) -> str:
        left = (name, self.put(name, text))
        source = f"src-{name}"
        right = (source, self.put(source, f"timeout 30 s for {name}\n"))
        return self.find(options.pop("kind", "value_differs"), left, right,
                         left={"raw": "60 s", "start": 8, "end": 12, "type": "duration"},
                         right={"raw": "30 s", "start": 8, "end": 12, "type": "duration"}, **options)


class CollectTest(AlertsCase):
    def test_severity_table(self):
        cases = {
            ("stale", "declared"): ("high", False), ("value_differs", "declared"): ("high", False),
            ("stale", "inferred"): ("medium", True), ("value_differs", "inferred"): ("medium", True),
            ("contested", None): ("medium", False), ("contested", "inferred"): ("low", True),
            ("unverifiable", None): ("low", False), ("unverifiable", "inferred"): ("low", True),
        }
        for (kind, basis), expected in cases.items():
            self.differs(f"{kind}-{basis}.md", f"timeout 60 s {kind} {basis}\n", kind=kind, basis=basis)
        for alert in alerts.collect(self.conn)["alerts"]:
            kind, _, basis = alert["left"]["path"].removesuffix(".md").partition("-")
            wanted = cases[(kind, None if basis == "None" else basis)]
            with self.subTest(alert["left"]["path"]):
                self.assertEqual((alert["severity"], alert["probable"]), wanted)
                if alert["probable"] and kind != "unverifiable":
                    self.assertIn("probable", alert["title"])

    def test_an_alert_holds_both_places_values_and_the_reason_an_agent_sees(self):
        finding_id = self.differs()
        (alert,) = alerts.collect(self.conn)["alerts"]
        place = verdicts.places_of(self.conn, 1, store.body_hash("timeout 60 s\n"))[0]
        seen = verdicts.for_place(self.conn, store.body_hash("timeout 60 s\n"), place)["reasons"][0]
        self.assertEqual((alert["finding_id"], alert["reason"]), (finding_id, seen["text"]))
        self.assertEqual([(s["root"], s["path"], s["line"], s["value"])
                          for s in (alert["left"], alert["right"])],
                         [("kb", "a.md", 1, "60 s"), ("kb", "src-a.md", 1, "30 s")])

    def test_order_hidden_findings_and_coverage(self):
        self.differs("b.md", "timeout 60 s b\n", basis="inferred")
        self.differs("a.md")
        self.differs("h.md", "timeout 60 s h\n", display=0)
        self.differs("m.md", "timeout 60 s m\n", kind="value_missing")
        self.put("x.pdf", "", state="unsupported_type")
        got = alerts.collect(self.conn)
        self.assertEqual([a["left"]["path"] for a in got["alerts"]], ["a.md", "b.md"])
        self.assertEqual((got["hidden_findings"], got["values_without_match_in_source"]), (1, 1))
        self.assertEqual(got["coverage"]["by_state"], {"captured": 8, "unsupported_type": 1})
        self.assertEqual([f["path"] for f in got["coverage"]["not_captured_files"]], ["x.pdf"])
        self.assertEqual(got["notice"], "Files without an alert are unverified, not approved.")

    def test_nothing_scanned_and_comparison_not_run(self):
        self.assertEqual(alerts.collect(self.conn)["warnings"], [])
        self.scan(2, compared=False)
        self.assertEqual(len(alerts.collect(self.conn)["warnings"]), 1)
        self.conn.execute("DELETE FROM scan")
        with self.assertRaises(ValueError):
            alerts.collect(self.conn)

    # ---- new since a scan

    def test_new_since_a_recorded_scan(self):
        old = self.differs("a.md")
        self.assertEqual(alerts.remember(self.conn), 1)
        self.scan(2)
        self.differs("a.md")
        new = self.differs("b.md", "timeout 60 s b\n")
        got = alerts.collect(self.conn, since_scan=1)
        self.assertEqual({a["finding_id"]: a["is_new"] for a in got["alerts"]}, {old: False, new: True})
        self.assertEqual(got["new"], 1)
        self.assertIsNone(alerts.collect(self.conn)["new"])

    def test_recorded_scan_catches_what_text_alone_would_miss(self):
        """A source was removed: the page's text is unchanged, and the alert is new all the same."""
        for recorded in (True, False):
            with self.subTest(recorded=recorded):
                scan_id = self.scan_id + 1
                self.scan(scan_id)
                left = ("p.md", self.put("p.md", "derived page\n"))
                if recorded:
                    alerts.remember(self.conn)
                self.scan(scan_id + 1)
                self.put("p.md", "derived page\n")
                self.find("unverifiable", left, basis=None)
                got = alerts.collect(self.conn, since_scan=scan_id)
                self.assertEqual(got["new"], int(recorded))
                self.assertEqual("is missed" in got["new_means"], not recorded)

    def test_without_a_record_new_text_makes_an_alert_new(self):
        self.differs("a.md")
        self.scan(2)
        self.differs("a.md")
        self.differs("b.md", "timeout 60 s b\n")
        got = alerts.collect(self.conn, since_scan=1)
        self.assertEqual({a["left"]["path"]: a["is_new"] for a in got["alerts"]},
                         {"a.md": False, "b.md": True})

    def test_unknown_scan(self):
        with self.assertRaisesRegex(ValueError, "no finished scan 9"):
            alerts.collect(self.conn, since_scan=9)


class _Page(html.parser.HTMLParser):
    """Collects tags, links and text, to check that a page stands alone."""

    def __init__(self) -> None:
        super().__init__()
        self.tags: list[str] = []
        self.references: list[tuple] = []
        self.text = ""

    def handle_starttag(self, tag, attributes):
        self.tags.append(tag)
        self.references += [a for a in attributes if a[0] in ("src", "href", "srcset", "action")]

    def handle_data(self, data):
        self.text += data


class RenderTest(AlertsCase):
    def setUp(self) -> None:
        super().setUp()
        self.differs("evil.md", HOSTILE)
        left = ("dir name/[x](y).md", self.put("dir name/[x](y).md", "derived\n"))
        self.find("unverifiable", left, basis=None)
        self.differs("s.md", "spans here\n", kind="contested", basis="inferred",
                     spans=[{"left": "may <b>", "right": "must"}, {"left": "", "right": "not"}], spans_total=2)
        self.collected = alerts.collect(self.conn)

    def test_html_stands_alone_and_escapes_passages(self):
        self.collected["report"] = alerts.report_sections(self.conn)
        text = alerts.render(self.collected, "html")
        page = _Page()
        page.feed(text)
        self.assertFalse({"script", "link", "img", "iframe", "b"} & set(page.tags))
        self.assertEqual(page.references, [])
        self.assertNotIn("url(", text)
        self.assertIn("\u2039script\u203aalert(1)\u2039/script\u203a \'\'\' [x](http://evil.example)", page.text)
        self.assertIn("&amp; &quot;q&quot;", text)
        self.assertIn(alerts.SILENCE, page.text)
        self.assertEqual(page.tags.count("section"), 3)
        self.assertGreaterEqual(page.tags.count("pre"), 5)
        self.assertIn("not available in this build", page.text)

    def test_markdown_neutralises_scanned_text(self):
        text = alerts.render(self.collected, "markdown")
        self.assertIn(alerts.SILENCE, text)
        self.assertIn("```text\n| limit is 5 \u2039script\u203a", text)
        outside, fenced = [], None
        for line in text.splitlines():
            if fenced is None and line.startswith("```"):
                fenced = line.removesuffix("text")
            elif line == fenced:
                fenced = None
            elif fenced is None:
                outside.append(line)
        self.assertIsNone(fenced)
        for hostile in ("<script>", "@everyone", "<b>"):
            for line in outside:
                self.assertNotIn(hostile, "".join(line.split("`")[0::2]))
        self.assertIn("`kb/dir name/[x](y).md:1`", text)

    def test_markdown_is_capped_and_says_so(self):
        many = {**self.collected, "alerts": self.collected["alerts"] * 300, "total": 900}
        text = alerts.render(many, "markdown")
        self.assertLess(len(text), 65_536)
        self.assertRegex(text, r"\*\*\d+ more alerts are not shown here")

    def test_json(self):
        self.assertEqual(json.loads(alerts.render(self.collected, "json")),
                         verdicts.neutral_payload(json.loads(json.dumps(self.collected))))

    def test_sarif_fields(self):
        log = json.loads(alerts.render(self.collected, "sarif"))
        self.assertEqual((log["version"], len(log["runs"])), ("2.1.0", 1))
        run = log["runs"][0]
        rules = run["tool"]["driver"]["rules"]
        self.assertEqual(len(run["results"]), 3)
        for result in run["results"]:
            self.assertEqual(rules[result["ruleIndex"]]["id"], result["ruleId"])
            self.assertIn(result["level"], ("error", "warning", "note"))
            self.assertNotIn("](", result["message"]["text"])
            place = result["locations"][0]["physicalLocation"]
            self.assertIn(place["artifactLocation"]["uriBaseId"], run["originalUriBaseIds"])
            self.assertGreaterEqual(place["region"]["startLine"], 1)
        uris = {r["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] for r in run["results"]}
        self.assertIn("dir%20name/%5Bx%5D%28y%29.md", uris)
        for base in run["originalUriBaseIds"].values():
            self.assertRegex(base["uri"], r"^file:///.*/$")
        notes = [n["message"]["text"] for n in run["invocations"][0]["toolExecutionNotifications"]]
        self.assertIn(alerts.SILENCE, notes)

    def test_an_empty_list_never_reads_as_all_clear(self):
        self.conn.execute("DELETE FROM finding")
        empty = alerts.collect(self.conn)
        for fmt in ("markdown", "html", "json", "sarif"):
            with self.subTest(fmt):
                self.assertIn(alerts.SILENCE, alerts.render(empty, fmt))
        with self.assertRaises(ValueError):
            alerts.render(empty, "pdf")

    def test_wording(self):
        for fmt in ("markdown", "html", "sarif"):
            text = alerts.render(self.collected, fmt).lower().replace("unverified", "")
            for phrase in ("guaranteed", "verified", "proof of", "hallucination"):
                self.assertNotIn(phrase, text)

    def test_version_families_come_from_the_revision_status(self):
        def status(conn, root_id, path):
            if path not in ("evil.md", "s.md"):
                return None
            return {"family": "f", "version": path[0], "date": None, "basis": "declared_path",
                    "is_latest": path == "s.md", "latest": {}, "members": 2}

        self.collected["report"] = alerts.report_sections(self.conn, revision_status=status)
        self.assertEqual(len(self.collected["report"]["versions"]["families"][0]), 2)
        text = alerts.render(self.collected, "html")
        self.assertIn("superseded", text)
        self.assertIn("declared path", text)


class SessionSummaryTest(AlertsCase):
    def setUp(self) -> None:
        super().setUp()
        self.trace_conn = self.trace()

    def show(self, *names, verdict=None, noted=10, outcome="ok", tool="Read"):
        trace.record(self.trace_conn, session_id="s", agent="claude-code", surface="hook", tool=tool,
                     paths=[f"{self.root_path}/{name}" for name in names],
                     verdicts=[verdict] if verdict else [], scan_id=1, bytes_served=noted,
                     outcome=outcome, coverage_level="mcp_file_and_shell_hooks")

    def summary(self):
        return alerts.session_summary(self.conn, self.trace_conn, "s")

    def test_silent_when_nothing_was_served(self):
        self.assertEqual((self.summary()["files_shown"], self.summary()["text"]), (0, ""))
        self.put("a.md", "x\n")
        self.show("a.md", tool="Glob", outcome="names_only")
        self.assertEqual(self.summary()["text"], "")

    def test_problems_unverified_and_unresolved(self):
        for number in range(7):
            self.differs(f"p{number}.md", f"timeout 60 s p{number}\n")
            self.show(f"p{number}.md", verdict="DIFFERS_FROM_SOURCE")
        self.put("ok.md", "nothing\n")
        self.show("ok.md", verdict="UNVERIFIED", noted=0)
        self.show("ok.md", verdict="UNVERIFIED", noted=0)
        self.show("elsewhere.md", verdict="NOT_SCANNED")
        self.show(tool="Bash", outcome="unresolved_shell_read")
        got = self.summary()
        self.assertEqual((got["files_shown"], got["files_with_problem"], got["unverified"],
                          got["outside_the_scan"], got["unresolved_shell_reads"]), (8, 7, 1, 1, 1))
        self.assertEqual(len(got["problems"]), 5)
        self.assertEqual(got["problems"][0]["path"], "p0.md")
        self.assertIn("the page says 60 s; the source says 30 s; src-p0.md:1, declared source", got["problems"][0]["reason"])
        self.assertIn("  - file p0.md: DIFFERS_FROM_SOURCE, ", got["text"])
        self.assertEqual(got["text"].count(verdicts.QUOTED_NOTICE), 1)
        self.assertIn("and 2 more", got["text"])
        self.assertIn("1 shell command read files that could not be identified", got["text"])
        self.assertLess(len(got["text"]), 10_000)

    def test_a_search_result_without_status_is_looked_up_and_marked(self):
        self.differs("a.md")
        self.put("b.md", "other\n")
        self.show("a.md", "b.md", tool="Grep")
        got = self.summary()
        self.assertEqual((got["files_with_problem"], got["unverified"]), (1, 1))
        self.assertFalse(got["problems"][0]["agent_was_told"])
        self.assertIn("the agent was not told", got["text"])

    def test_changed_file(self):
        self.put("a.md", "x\n")
        self.show("a.md", verdict="CHANGED_SINCE_SCAN")
        self.assertIn("changed after the scan", self.summary()["text"])


if __name__ == "__main__":
    unittest.main()
