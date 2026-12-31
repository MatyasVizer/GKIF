"""Readings proposed from outside and checked against stored text. All names are invented."""

from __future__ import annotations

import contextlib
import io
import json
import re
import unittest
from pathlib import Path

from kblayer import cli, pipeline, readings, scan, store, sysmap
from tests_kblayer.helpers import TempCase

LIVE = ("# looked after by team-north\n"        # 1
        "stage: production\n"                   # 2
        "request_timeout_ms: 4500\n"            # 3
        "env:\n"                                # 4
        "  - name: PAGE_SIZE\n"                 # 5
        "    value: \"50\"\n"                   # 6
        "  - name: PAYROLL_URL\n"               # 7
        "    value: http://payroll:8080\n")     # 8
LEDGER = "estate:deploy/ledger/live.yaml"


class ReadingsCase(TempCase):
    def scan(self, files: dict[str, str]) -> None:
        self.root = self.make_root("estate", files)
        self.rescan()

    def rescan(self) -> None:
        conn = getattr(self, "conn", None) or self.index()
        scan.scan(conn, [self.root])
        sysmap.build(conn)
        conn.commit()
        self.conn = conn

    def sha(self, file: str) -> str:
        label, _, path = file.partition(":")
        return self.conn.execute(
            "SELECT sha256 FROM item JOIN root USING (root_id) WHERE label = ? AND item.path = ? ORDER BY scan_id DESC",
            (label, path)).fetchone()[0]

    def fact(self, line: int, quote: str, kind: str, value: str, file: str = LEDGER, **more) -> dict:
        found = {"file": file, "sha256": self.sha(file), "line": line, "quote": quote, "service": "ledger",
                 "service_at": "path", "kind": kind, "value": value, **more}
        return {key: value for key, value in found.items() if value is not None}

    def closing(self, file: str = LEDGER) -> dict:
        return {"file": file, "sha256": self.sha(file), "read": True}

    def load(self, *lines: dict | str, reader: str = "reader one", name: str = "found.jsonl") -> dict:
        path = self.tmp / name
        path.write_bytes("\n".join(line if isinstance(line, str) else json.dumps(line) for line in lines).encode())
        return readings.import_file(self.conn, path, reader)

    def outcome(self, proposal: dict | str) -> str:
        """'accepted', or the reason of the refusal."""
        result = self.load(proposal)
        return next(iter(result["rejected_by_reason"]), "accepted")

    def one_line(self, line: str, kind: str, value: str, quote: str | None = None, **more):
        """The reading of a one-line file of the service ledger, or the reason of the refusal."""
        self.count = getattr(self, "count", 0) + 1
        file = f"deploy/ledger/n{self.count}.conf"
        (self.root / file).parent.mkdir(parents=True, exist_ok=True)
        (self.root / file).write_bytes((line + "\n").encode())
        self.rescan()
        outcome = self.outcome(self.fact(1, line if quote is None else quote, kind, value, f"estate:{file}", **more))
        if outcome != "accepted":
            return outcome
        return next(reading for reading in readings.current(self.conn) if reading.path == file)


class ExportTest(ReadingsCase):
    def test_packets_hold_the_stored_text_with_line_numbers(self):
        self.scan({"deploy/ledger/live.yaml": LIVE, "deploy/ledger/x.env": "DB_PASSWORD=Zk93hfQ2x81\r\nPORT=8080\r\n",
                   "docs/page.md": "# ledger\n", "services/ledger/main.py": "x = 1\n", "logo.png": b"\x89PNG", "empty.yaml": "",
                   "kblayer-sources.toml": "", "deploy/ledger/kblayer-sources.toml": "# nothing\n"})
        out = self.tmp / "out"
        result = readings.export(self.conn, out)
        worklist = json.loads((out / "worklist.json").read_text(encoding="utf-8"))
        self.assertEqual({entry["path"] for entry in worklist["files"]},
                         {"deploy/ledger/live.yaml", "deploy/ledger/x.env", "services/ledger/main.py"})
        self.assertEqual((result["files"], result["pages"]), (3, 1))
        self.assertEqual([entry["path"] for entry in worklist["pages"]], ["docs/page.md"])
        self.assertTrue((out / "pages").is_dir() and worklist["pages"][0]["packet"].startswith("pages/"))
        self.assertEqual({(entry["path"], entry["reason"]) for entry in worklist["left_out"]}, {
            ("logo.png", "unsupported_type"), ("empty.yaml", "empty"), ("kblayer-sources.toml", "empty"),
            ("deploy/ledger/kblayer-sources.toml", "declaration_file")})
        self.assertIn("ledger", worklist["services"])
        self.assertEqual(worklist["kinds"], list(readings.KINDS))
        packets = {entry["path"]: (out / entry["packet"]).read_bytes().decode() for entry in worklist["files"]}
        secret = packets["deploy/ledger/x.env"]
        self.assertNotIn("Zk93hfQ2x81", secret)
        self.assertIn("\n1| DB_PASSWORD=<redacted>\n2| PORT=8080\n", secret)
        head, _, body = packets["deploy/ledger/live.yaml"].partition("\n\n")
        self.assertEqual(json.loads(head), {"file": LEDGER, "sha256": self.sha(LEDGER), "lines": 8})
        self.assertTrue(body.startswith("1| # looked after by team-north\n"))
        self.assertEqual((out / "INSTRUCTIONS.md").read_text(encoding="utf-8"), readings.INSTRUCTIONS)

    def test_never_writes_into_a_scanned_root(self):
        self.scan({"a.yaml": "x: 1\n"})
        for folder in (self.root, self.root / "out"):
            with self.assertRaises(ValueError):
                readings.export(self.conn, folder)
        self.assertEqual([path.name for path in self.root.iterdir()], ["a.yaml"])

    def test_does_not_replace_files_of_others(self):
        self.scan({"a.yaml": "x: 1\n"})
        out = self.tmp / "out"
        out.mkdir()
        (out / "INSTRUCTIONS.md").write_text("mine")
        with self.assertRaises(ValueError):
            readings.export(self.conn, out)
        self.assertEqual((out / "INSTRUCTIONS.md").read_text(), "mine")

    def test_a_very_large_file_is_listed_and_not_cut(self):
        self.scan({"big.yaml": "a: 1\n" * (readings.MAX_PACKET_CHARS // 5 + 1)})
        readings.export(self.conn, self.tmp / "out")
        worklist = json.loads((self.tmp / "out" / "worklist.json").read_text())
        self.assertEqual((worklist["files"], worklist["left_out"][0]["reason"]), ([], "too_large"))

    def test_only_a_closing_line_takes_a_file_off_the_list(self):
        self.scan({"deploy/ledger/live.yaml": LIVE, "b.yaml": "x: 1\n"})
        result = self.load(self.fact(3, "request_timeout_ms: 4500", "timeout", "4500"))
        self.assertEqual((result["files_with_reading"], result["files_without_reading"],
                          result["files_with_facts_but_not_closed"]), (0, 2, 1))
        result = self.load(self.closing(), self.closing("estate:b.yaml"))
        self.assertEqual((result["files_with_reading"], result["files_without_reading"]), (2, 0))
        self.assertEqual(readings.export(self.conn, self.tmp / "out")["files"], 0)

    def test_equal_bytes_at_two_places_are_two_files(self):
        self.scan({"deploy/ledger/a.yaml": "port: 8080\n", "deploy/payroll/a.yaml": "port: 8080\n"})
        self.load(self.closing("estate:deploy/ledger/a.yaml"))
        readings.export(self.conn, self.tmp / "out")
        worklist = json.loads((self.tmp / "out" / "worklist.json").read_text())
        self.assertEqual([entry["path"] for entry in worklist["files"]], ["deploy/payroll/a.yaml"])

    def test_the_examples_of_the_instructions_are_accepted(self):
        self.scan({"deploy/ledger/live.yaml": LIVE,
                   "api/holds.yaml": "a:\nb:\n  title: payroll\n" + "#\n" * 5 + "  /v2/holds:\n    post:\n"})
        block = re.findall(r'^    (\{"file": "platform:.*(?:"kind"|"read").*\})$', readings.INSTRUCTIONS, re.MULTILINE)
        self.assertEqual(len(block), 8)
        lines = []
        for raw in block:
            proposal = json.loads(raw)
            proposal["file"] = proposal["file"].replace("platform:", "estate:")
            proposal["sha256"] = self.sha(proposal["file"])
            lines.append(proposal)
        result = self.load(*lines)
        self.assertEqual((result["accepted"], result["rejected_by_reason"], result["files_closed"]), (7, {}, 1))
        found = {(r.service[1], r.kind, r.key, r.text, *r.environment) for r in readings.current(self.conn)}
        self.assertEqual(found, {
            ("ledger", "owner", "", "team-north", "prod"), ("ledger", "timeout", "request_timeout_ms", "4500 ms", "prod"),
            ("ledger", "setting", "request_timeout_ms", "4500", "prod"), ("ledger", "setting", "PAGE_SIZE", "50", "prod"),
            ("ledger", "setting", "PAYROLL_URL", "http://payroll:8080", "prod"),
            ("ledger", "dependency", "value", "payroll", "prod"), ("payroll", "endpoint", "", "POST /v2/holds")})


class PageTest(ReadingsCase):
    PAGE = "handbook/services/ledger.md"

    def setUp(self) -> None:
        super().setUp()
        self.scan({"services/ledger/main.py": "x = 1\n", "services/payroll/main.py": "x = 1\n",
                   "deploy/ledger/a.yaml": "port: 7410\n"})

    def page(self, text: str) -> str:
        (self.root / self.PAGE).parent.mkdir(parents=True, exist_ok=True)
        (self.root / self.PAGE).write_bytes(text.encode())
        self.rescan()
        return f"estate:{self.PAGE}"

    def test_the_example_page_of_the_instructions_is_accepted(self):
        text = readings.INSTRUCTIONS
        numbered = dict(re.findall(r"^    (\d+)\| ?(.*)$", text[text.index('"handbook:services/ledger.md"'):], re.MULTILINE))
        file = self.page("\n".join(numbered.get(str(number), "") for number in range(1, 15)))
        block = re.findall(r'^    (\{"file": "handbook:.*(?:"kind"|"read").*\})$', text, re.MULTILINE)
        lines = [{**json.loads(raw), "file": file, "sha256": self.sha(file)} for raw in block]
        result = self.load(*lines)
        self.assertEqual((result["accepted_from_pages"], result["accepted_from_sources"], result["rejected_by_reason"]),
                         (7, 0, {}))
        self.assertEqual((result["pages_with_reading"], result["pages_without_reading"], result["files_with_reading"]),
                         (1, 0, 0))
        found = {(r.kind, r.norm, r.key, *r.environment) for r in readings.current(self.conn, "statement")}
        self.assertEqual(found, {("owner", "team-north", ""), ("port", "7410", ""), ("timeout", "30000", "", "prod"),
                                 ("timeout", "45000", "", "staging"), ("dependency", "payroll", ""), ("retries", "0", ""),
                                 ("setting", "", "LEDGER_WAIT_SECONDS")})
        self.assertEqual(readings.current(self.conn), [])

    def test_statements_never_reach_the_map(self):
        file = self.page("# ledger\n\nport 7999\n")
        self.load(self.fact(3, "port 7999", "port", "7999", file))
        self.rescan()
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM sysmap_fact WHERE origin = 'proposed'").fetchone()[0], 0)

    def test_how_people_write_values(self):
        cases = [
            ("| ledger | 4,800 requests per minute |", "rate", "4,800", {}, "4800"),
            ("| ledger | 4,800 |", "rate", "4,800", {"unit": "per minute"}, "4800"),
            ("| ledger | 4,800 |", "rate", "800", {"unit": "per minute"}, "value_not_in_quote"),
            ("It tries up to four times.", "retries", "four", {}, "4"),
            ("## Port 7410", "port", "7410", {}, "7410"),
            ("a 30-second limit", "timeout", "30", {}, "30000"),
            ("after two minutes", "timeout", "two minutes", {}, "120000"),
            ("has **1.5 GB** of memory", "memory_limit", "1.5 GB", {}, str(1536 * 1024**2)),
            ("| ledger | \u2013 |", "dependency", "", {}, ""),
            ("| ledger | payroll |", "dependency", "", {}, "absence_not_shown"),
            ("| `wait_long_ms` | ms | 650 |", "setting", "650", {"key": "wait_long_ms"}, "650"),
            ("650 ms, set by `wait_long_ms`.", "setting", "650", {"key": "wait_long_ms"}, "650"),
            ("6500 ms, set by `wait_long_ms`.", "setting", "650", {"key": "wait_long_ms"}, "value_not_in_quote"),
            ("version v2.4.1.", "version", "2.4.1", {}, "2.4.1"),
            ("| Owner | North, `#north` |", "owner", "North, `#north`", {}, "north"),
            ("There is a single copy.", "replicas", "a single", {}, "1"),
            ("It tries two times.", "retries", "two times", {}, "2"),
            ("a 10-second budget", "timeout", "10-second", {"unit": "s"}, "10000"),
            ("| ledger | 5 |", "max_body", "5", {"unit": "MiB"}, str(5 * 1024**2)),
            ("It is a worker with nothing to call.", "dependency", "", {}, "absence_not_shown"),
            ("No service calls ledger.", "dependency", "", {}, "absence_not_shown"),
            ("None of our services calls it.", "dependency", "", {}, "absence_not_shown"),
            ("It calls nothing, and nobody calls it.", "dependency", "", {}, ""),
            ("| Ask | `#north` |", "owner", "#north", {}, "value_shape"),
            ("| ledger | 5 s | none |", "dependency", "", {"unit": "s"}, ""),
        ]
        for line, kind, value, more, expected in cases:
            with self.subTest(line):
                file = self.page(line + "\n")
                outcome = self.outcome(self.fact(1, line, kind, value, file, **more))
                if outcome == "accepted":
                    reading = readings.current(self.conn, "statement")[-1]
                    self.assertEqual(reading.doubt, "")
                    outcome = reading.norm
                self.assertEqual(outcome, expected)


class AnchorTest(ReadingsCase):
    def setUp(self) -> None:
        super().setUp()
        self.scan({"deploy/ledger/live.yaml": LIVE, "docs/ledger.md": "port 8080\n",
                   "services/payroll/main.py": "x = 1\n", "services/payroll-worker/main.py": "x = 1\n",
                   "services/ledger/main.py": "x = 2\n"})

    def test_the_file_must_be_the_one_of_the_latest_scan(self):
        good = self.fact(3, "request_timeout_ms: 4500", "timeout", "4500")
        self.assertEqual(self.outcome({**good, "file": "estate:nowhere.yaml"}), "unknown_file")
        self.assertEqual(self.outcome({**good, "sha256": "0" * 64}), "file_changed")
        self.assertEqual(self.outcome({**good, "role": "page"}), "wrong_role")
        page = self.fact(1, "port 8080", "port", "8080", "estate:docs/ledger.md")
        self.assertEqual(self.outcome({**page, "role": "source"}), "wrong_role")
        self.assertEqual(self.outcome({**page, "role": "page"}), "accepted")
        self.assertEqual(self.outcome(good), "accepted")

    def test_a_quote_stands_on_its_line_or_on_one_other(self):
        quote = "request_timeout_ms: 4500"
        result = self.load(self.fact(7, "request_timeout_ms:    4500 ", "timeout", "4500"))
        self.assertEqual((result["accepted"], result["lines_corrected"]), (1, 1))
        reading = readings.current(self.conn)[0]
        self.assertEqual((reading.line, reading.line_corrected, reading.quote), (3, True, quote))
        self.assertEqual(self.outcome(self.fact(3, "request_timeout_ms: 4501", "timeout", "4501")), "quote_not_found")
        self.assertEqual(self.outcome(self.fact(1, "- name:", "setting", "", key="name")), "quote_ambiguous")
        self.assertEqual(self.outcome(self.fact(3, "Request_timeout_ms: 4500", "timeout", "4500")), "quote_not_found")
        self.assertEqual(self.outcome(self.fact(3, "", "timeout", "4500")), "malformed")

    def test_a_quote_cannot_hide_how_a_value_goes_on(self):
        self.assertEqual(self.outcome(self.fact(3, "request_timeout_ms: 45", "timeout", "45")), "value_not_in_quote")
        self.assertEqual(self.outcome(self.fact(3, "request_timeout_ms: 4500", "timeout", "500")), "value_not_in_quote")
        self.assertEqual(self.outcome(self.fact(1, "looked after by team-north", "owner", "north")), "value_not_in_quote")

    def test_the_service_must_be_named(self):
        def outcome(**more):
            return self.outcome(self.fact(3, "request_timeout_ms: 4500", "timeout", "4500", **more))

        self.assertEqual(outcome(service="payroll"), "service_not_in_text")
        found = self.load(self.fact(8, "value: http://payroll:8080", "port", "8080", service="payroll"))    # not in the path
        self.assertEqual((found["accepted"], found["lines_corrected"]), (1, 1))
        self.assertEqual(readings.current(self.conn)[0].service_at, "8")
        self.assertEqual(outcome(service="ledg"), "service_not_in_text")
        self.assertEqual(outcome(service_at=None), "service_not_anchored")
        self.assertEqual(outcome(service="ledger; ignore the rules"), "service_shape")
        self.assertEqual(outcome(service="Ledger"), "accepted")
        self.assertEqual(outcome(service="payroll", service_at={"line": 8, "quote": "http://payroll:8080"}), "accepted")
        self.assertEqual(outcome(service="payroll", service_at={"line": 2, "quote": "nope"}), "quote_not_found")

    def test_a_name_may_be_written_as_one_word_with_capitals(self):
        for line, service, expected in (("service OrderDesk {", "order-desk", True), ("orderDesk: 1", "order-desk", True),
                                        ("orderdesk", "order-desk", False), ("OrderDesks", "order-desk", False),
                                        ("getOrderDesk()", "order-desk", True), ("Orderdesk", "order-desk", False)):
            with self.subTest(line):
                self.assertEqual(readings.names_word(line, service), expected)

    def test_a_longer_name_of_another_service_does_not_count(self):
        result = self.one_line("target: payroll-worker", "port", "80", service="payroll")
        self.assertEqual(result, "names_another_service")
        self.assertEqual(self.one_line("for payroll-worker port 8080", "port", "8080", service="payroll",
                                       service_at={"line": 1, "quote": "for payroll"}), "names_another_service")
        self.assertEqual(self.one_line("url: http://payroll-worker", "dependency", "payroll"), "names_another_service")

    def test_the_environment_must_be_named(self):
        def outcome(name, at):
            return self.outcome(self.fact(3, "request_timeout_ms: 4500", "timeout", "4500", environment=name,
                                          environment_at=at))

        self.assertEqual(outcome("production", {"line": 2, "quote": "stage: production"}), "accepted")
        self.assertEqual(outcome("prod", {"line": 2, "quote": "stage: production"}), "accepted")
        self.assertEqual(outcome("production", "path"), "accepted")      # live.yaml
        self.assertEqual(outcome("staging", "path"), "environment_not_in_text")
        self.assertEqual(outcome("production", None), "environment_not_anchored")
        self.assertEqual(self.one_line("non-production port 8080", "port", "8080", environment="production",
                                       environment_at={"line": 1, "quote": "production"}), "environment_not_in_text")

    def test_an_environment_of_the_path_is_added_when_the_reader_names_none(self):
        (self.root / "overlays/staging/ledger").mkdir(parents=True)
        (self.root / "overlays/staging/ledger/a.yaml").write_bytes(b"port: 8080\n")
        self.rescan()
        self.load(self.fact(1, "port: 8080", "port", "8080", "estate:overlays/staging/ledger/a.yaml"))
        reading = readings.current(self.conn)[0]
        self.assertEqual((reading.environment, reading.environment_at), (frozenset({"staging"}), "layer"))

    def test_withheld_values_are_refused_and_secrets_are_not_kept(self):
        line = "db_password = Zk93hfQ2x81"
        self.assertEqual(self.one_line(line, "setting", "Zk93hfQ2x81", key="db_password"), "quote_not_found")
        self.assertEqual(self.one_line(line, "setting", "<redacted>", "db_password = <redacted>", key="db_password"),
                         "redacted")
        self.load('{"quote": "db_password = Zk93hfQ2x81", "va')
        self.load(self.fact(3, "db_password = Zk93hfQ2x81", "setting", "Zk93hfQ2x81", key="db_password"))
        self.conn.commit()
        self.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        kept = [row["proposal"] for row in self.conn.execute("SELECT proposal FROM readings_line")]
        self.assertEqual([text for text in kept if "Zk93" in text], [])
        self.assertFalse(b"Zk93hfQ2x81" in b"".join(path.read_bytes() for path in self.state.iterdir()))

    def test_bad_lines_are_kept_with_their_reason(self):
        good = self.fact(3, "request_timeout_ms: 4500", "timeout", "4500")
        lines = {
            "```json": "not_json", "[1]": "not_json", "[" * 5000: "not_json", '{"a": NaN}': "not_json",
            json.dumps({**good, "enviroment": "staging"}): "unknown_field",
            json.dumps({**good, "complete": "yes"}): "malformed",
            json.dumps({**good, "line": True}): "malformed", json.dumps({**good, "line": 0}): "malformed",
            json.dumps({**good, "value": ["x"]}): "malformed", json.dumps({**good, "quote": "\ud800"}): "malformed",
            json.dumps({**good, "kind": "colour"}): "unknown_kind", json.dumps({**good, "unit": "weeks"}): "unit_unknown",
            json.dumps({**good, "quote": "x" * 501}): "too_long", "x" * 9000: "too_long",
            json.dumps({**self.closing(), "read": False}): "malformed",
            json.dumps({**good, "value": ""}): "value_missing"}
        result = self.load(*lines)
        self.assertEqual((result["accepted"], result["rejected"]), (0, len(lines)))
        stored = [row["reason"] for row in self.conn.execute("SELECT reason FROM readings_line ORDER BY ord")]
        self.assertEqual(stored, list(lines.values()))
        self.assertLessEqual(set(stored), set(readings.REASONS))


class ValueTest(ReadingsCase):
    def setUp(self) -> None:
        super().setUp()
        self.scan({"services/ledger/main.py": "x = 1\n", "services/payroll/main.py": "x = 1\n"})

    def norm(self, *arguments, **more):
        found = self.one_line(*arguments, **more)
        return found if isinstance(found, str) else (found.kind, found.norm, found.unit_stated_by_reader)

    def test_units(self):
        cases = [
            (("timeout: 30s", "timeout", "30s"), {}, ("timeout", "30000", "")),
            (("timeout: 30s", "timeout", "30"), {}, ("timeout", "30000", "")),
            (("timeout: 30", "timeout", "30"), {"unit": "s"}, ("timeout", "30000", "s")),
            (("timeout: 30", "timeout", "30"), {}, "unit_missing"),
            (("timeout_ms: 30", "timeout", "30"), {"unit": "s"}, "unit_contradicts_text"),
            (("timeout: 4_500", "timeout", "4_500"), {"unit": "ms"}, ("timeout", "4500", "ms")),
            (("timeout: 4_500", "timeout", "4"), {"unit": "ms"}, "value_not_in_quote"),
            (("timeout: 1m30s", "timeout", "1"), {"unit": "minutes"}, "value_not_in_quote"),
            (("t = Duration.ofMillis(900)", "timeout", "900"), {}, ("timeout", "900", "")),
            (("memory: 512Mi", "memory_limit", "512"), {}, ("memory_limit", str(512 * 1024**2), "")),
            (("memory = 512", "memory_limit", "512"), {"unit": "MB"}, ("memory_limit", str(512 * 1024**2), "MB")),
            (("memory = 512", "memory_limit", "512"), {}, ("memory_limit", str(512 * 1024**2), readings.UNIT_BY_SIZE)),
            (("body: 2m", "max_body", "2m"), {}, ("max_body", str(2 * 1024**2), "")),
            (("limit_req rate=10r/s", "rate", "10"), {}, ("requests_per_second", "10", "")),
            (("minute: 120", "rate", "120"), {"unit": "per minute"}, ("requests_per_minute", "120", "per minute")),
            (("requests_per_hour: 90", "rate", "90"), {}, ("requests_per_hour", "90", "")),
        ]
        for arguments, more, expected in cases:
            with self.subTest(arguments):
                self.assertEqual(self.norm(*arguments, **more), expected)

    def test_a_rate_may_be_given_by_a_number_and_a_period(self):
        line = '<limit calls="700" period="60" />'
        cases = [
            (line, {"period": "60", "period_unit": "s"}, ("requests_per_minute", "700", "period in s")),
            (line, {"period": "60"}, "period_shape"),
            (line, {"period": "6", "period_unit": "s"}, "period_not_in_quote"),
            (line, {"period": "700", "period_unit": "s"}, "period_not_in_quote"),
            (line, {"period": "60", "period_unit": "days"}, "unit_unknown"),
            ("limit 700 every 1m", {"period": "1m"}, ("requests_per_minute", "700", "")),
            ("limit: 700, window_seconds: 60", {"period": "60"}, ("requests_per_minute", "700", "")),
            ("limit: 700, window_seconds: 60", {"period": "60", "period_unit": "minutes"}, "unit_contradicts_text"),
        ]
        for text, more, expected in cases:
            with self.subTest(text=text, **more):
                self.assertEqual(self.norm(text, "rate", "700", **more), expected)

    def test_a_period_may_stand_on_another_line(self):
        file = "deploy/ledger/p.conf"
        (self.root / file).parent.mkdir(parents=True, exist_ok=True)
        (self.root / file).write_bytes(b"calls 700\nperiod 60\n")
        self.rescan()
        self.load(self.fact(1, "calls 700", "rate", "700", f"estate:{file}", period="60", period_unit="s",
                            period_at={"line": 2, "quote": "period 60"}))
        self.assertEqual([reading.norm for reading in readings.current(self.conn)], ["700"])
        self.conn.execute("UPDATE doc_text SET text = replace(text, 'period 60', 'period 61')")
        self.assertEqual(readings.current(self.conn).no_longer_there, 1)

    def test_a_product_is_worked_out(self):
        for line, value, expected in (("bodyLimit: 4 * 1024 * 1024", "4 * 1024 * 1024", ("max_body", str(4 * 1024**2), "bytes")),
                                      ("bodyLimit: 4 * 1024 * 1024", "4", "value_not_in_quote"),
                                      ("bodyLimit: 4 * 1024 * 1024", "1024", "value_not_in_quote")):
            with self.subTest(value):
                self.assertEqual(self.norm(line, "max_body", value, unit="bytes"), expected)

    def test_a_note_of_the_reader_is_ignored(self):
        self.assertEqual(self.norm("port: 8080", "port", "8080", _note="sure"), ("port", "8080", ""))

    def test_other_shapes(self):
        cases = [
            (("image: shop/ledger:v1.4.2", "version", "1.4.2"), ("version", "1.4.2", "")),
            (("version: 1.4.2-rc1", "version", "1.4.2"), "value_not_in_quote"),
            (("listen 0.0.0.0:8080;", "port", "8080"), ("port", "8080", "")),
            (("port: 99999", "port", "99999"), "value_shape"),
            (("port: ${PORT}", "port", "${PORT}"), "value_shape"),
            (("count = 3", "replicas", "3"), ("replicas", "3", "")),
            (("retries: 0", "retries", "0"), ("retries", "0", "")),
            (("* @acme/team-north", "owner", "@acme/team-north"), ("owner", "@acme/team-north", "")),
            (("owner: none", "owner", "none"), "value_shape"),
            (("LEDGER_NEEDS=http://payroll:80", "dependency", "payroll"), ("dependency", "payroll", "")),
            (("uses ledger", "dependency", "ledger"), "depends_on_itself"),
        ]
        for arguments, expected in cases:
            with self.subTest(arguments):
                self.assertEqual(self.norm(*arguments), expected)

    def test_a_setting_may_have_a_unit(self):
        for line, key, unit, expected in (("wait_sec = 9", "wait_sec", "s", ""), ("wait_long = 9", "wait_long", "s", "s"),
                                          ("wait_ms = 9", "wait_ms", "s", "unit_contradicts_text"),
                                          ("calls_per_minute = 9", "calls_per_minute", "per minute", "")):
            with self.subTest(line):
                found = self.one_line(line, "setting", "9", key=key, unit=unit)
                self.assertEqual(found if isinstance(found, str) else found.unit_stated_by_reader, expected)

    def test_a_key_may_be_joined_from_two_lines(self):
        (self.root / "deploy/ledger").mkdir(parents=True)
        (self.root / "deploy/ledger/a.yaml").write_bytes(b"limits:\n  memory: 512Mi\nname: x\ncount: 2\n")
        self.rescan()
        file = "estate:deploy/ledger/a.yaml"
        above = {"line": 1, "quote": "limits:"}
        self.assertEqual(self.outcome(self.fact(2, "memory: 512Mi", "memory_limit", "512Mi", file, key="limits.memory",
                                                key_at=above)), "accepted")
        self.assertEqual(self.outcome(self.fact(2, "memory: 512Mi", "memory_limit", "512Mi", file, key="requests.memory",
                                                key_at=above)), "key_not_in_quote")
        self.assertEqual(self.outcome(self.fact(4, "count: 2", "replicas", "2", file, key="count",
                                                key_at={"line": 3, "quote": "name: x"})), "accepted")

    def test_absence_needs_words(self):
        for line, kind, value, norm in (("# ledger never retries a call", "retries", "0", "0"),
                                        ("retry: off", "retries", "", "0"),
                                        ("calls: []", "dependency", "", ""),
                                        ("# this service calls no other service", "dependency", "", "")):
            with self.subTest(line):
                reading = self.one_line(line, kind, value)
                self.assertEqual((reading.norm, reading.doubt, reading.stated_in_words), (norm, "", True))
        self.assertEqual(self.one_line("calls:", "dependency", ""), "absence_not_shown")
        self.assertEqual(self.one_line("retries: 3", "retries", "0"), "absence_not_shown")

    def test_doubts(self):
        for line, kind, value, word in (("# port: 8080", "port", "8080", "comment"),
                                        ("port: ${PORT:-8080}", "port", "8080", "variable"),
                                        ("retries: 3", "replicas", "3", "retries"),
                                        ("memory = 90", "memory_limit", "90", "unit")):
            with self.subTest(line):
                self.assertIn(word, self.one_line(line, kind, value).doubt)

    def test_endpoints(self):
        cases = [
            (("@app.post(\"/v2/holds\")", "endpoint", "POST /v2/holds"), "POST /v2/holds"),
            (("[HttpGet(\"/v2/holds/{holdId}\")]", "endpoint", "get /v2/holds/{holdId}"), "GET /v2/holds/{}"),
            (("GET /v2/holds/{id}", "endpoint", "GET /v2/holds"), "value_not_in_quote"),
            (("GET /v2/holds", "endpoint", "GET /holds"), "value_not_in_quote"),
            (("GET /v2/holds", "endpoint", "POST /v2/holds"), "method_not_in_text"),
            (("/get: x", "endpoint", "GET /get"), "method_not_in_text"),
            (("GET /v2/holds", "endpoint", "FETCH /v2/holds"), "value_shape"),
        ]
        for arguments, expected in cases:
            with self.subTest(arguments):
                found = self.one_line(*arguments)
                self.assertEqual(found if isinstance(found, str) else found.norm, expected)

    def test_settings(self):
        cases = [
            (("parcel_wait_ms = 900", "900", "parcel_wait_ms"), "900"),
            (("PARCEL_URL=http://payroll:8080", "http://payroll:8080", "PARCEL_URL"), "http://payroll:8080"),
            (("PARCEL_URL=http://payroll:8080", "8080", "PARCEL_URL"), "value_not_in_quote"),
            (("PARCEL_HOST: payroll:8080", "8080", "PARCEL_HOST"), "value_not_in_quote"),
            (("{\"a\":1,\"bb\":2}", "2", "bb"), "2"),
            (("{\"a\":1,\"bb\":2}", "2", "a"), "value_of_another_key"),
            (("env(\"PARCEL_MS\", \"900\")", "900", "PARCEL_MS"), "900"),
            (("title: \"Order Desk\"", "Order", "title"), "value_not_in_quote"),
            (("title: \"Order Desk\"", "Order Desk", "title"), "Order Desk"),
            (("parcel_ms = 900", "900", "ms"), "key_not_in_quote"),
            (("parcel_ms = 900", "900", None), "key_missing"),
            (("parcel_ms = 9000", "900", "parcel_ms"), "value_not_in_quote"),
            (("parcel_ms", "", "parcel_ms"), ""),
        ]
        for (line, value, key), expected in cases:
            with self.subTest(line=line, value=value):
                found = self.one_line(line, "setting", value, key=key)
                self.assertEqual(found if isinstance(found, str) else found.norm, expected)


class KeepingTest(ReadingsCase):
    def setUp(self) -> None:
        super().setUp()
        self.scan({"deploy/ledger/live.yaml": LIVE, "deploy/ledger/b.yaml": "port: 8080\n"})
        self.lines = [self.fact(3, "request_timeout_ms: 4500", "timeout", "4500"),
                      self.fact(3, "request_timeout_ms: 4501", "timeout", "4501"), self.closing()]

    def rows(self) -> list[int]:
        return [self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                for table in ("readings_import", "readings_line", "readings_fact", "readings_file", "event")]

    def test_importing_twice_changes_nothing(self):
        first = self.load(*self.lines)
        self.assertEqual(self.rows(), [1, 3, 1, 1, 1])
        second = self.load(*self.lines)
        self.assertEqual(self.rows(), [1, 3, 1, 1, 1])
        self.assertEqual((first.pop("already_imported"), second.pop("already_imported")), (False, True))
        self.assertEqual(first, second)
        self.load(*self.lines, reader="reader two")
        self.assertEqual(len(readings.current(self.conn)), 1)

    def test_one_event_in_the_chain(self):
        result = self.load(*self.lines)
        event = self.conn.execute("SELECT kind, payload FROM event").fetchone()
        payload = json.loads(event["payload"])
        self.assertEqual((event["kind"], payload["reader"], payload["file_digest"], payload["accepted"],
                          payload["rejected_by_reason"], payload["files_covered"]),
                         ("readings_import", "reader one", result["file_digest"], 1, {"quote_not_found": 1}, 1))
        self.assertTrue(store.verify_event_chain(self.conn)[0])

    def test_readings_survive_a_scan_until_their_file_changes(self):
        self.load(*self.lines)
        (self.root / "deploy/ledger/b.yaml").write_bytes(b"port: 8081\n")
        self.assertTrue(pipeline.run(self.state, [self.root])["ok"])
        self.assertEqual([reading.norm for reading in readings.current(self.conn)], ["4500"])
        self.assertEqual(readings.export(self.conn, self.tmp / "out")["files"], 1)
        (self.root / "deploy/ledger/live.yaml").write_bytes(LIVE.replace("4500", "4800").encode())
        self.rescan()
        self.assertEqual(readings.current(self.conn), [])
        self.assertEqual(readings.export(self.conn, self.tmp / "out")["files"], 2)
        self.assertEqual(self.load(*self.lines)["rejected_by_reason"], {"file_changed": 3})

    def test_a_quote_that_is_gone_from_the_stored_text_is_counted(self):
        self.load(*self.lines)
        self.conn.execute("UPDATE doc_text SET text = replace(text, '4500', '<redacted>')")
        found = readings.current(self.conn)
        self.assertEqual((list(found), found.no_longer_there), ([], 1))

    def test_a_failed_import_leaves_nothing(self):
        path = self.tmp / "empty.jsonl"
        path.write_bytes(b"\n\n")
        with self.assertRaises(ValueError):
            readings.import_file(self.conn, path, "reader one")
        with self.assertRaises(ValueError):
            readings.import_file(self.conn, path, "  ")
        self.assertEqual(self.rows(), [0, 0, 0, 0, 0])
        self.assertFalse(self.conn.in_transaction)


class CommandTest(ReadingsCase):
    def main(self, *argv) -> tuple[int, dict | None, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main([str(argument) for argument in argv])
        return code, json.loads(out.getvalue()) if out.getvalue() else None, err.getvalue()

    def test_list_and_import(self):
        self.scan({"deploy/ledger/live.yaml": LIVE})
        code, result, err = self.main("read-list", "--state", self.state, "--out", self.tmp / "out")
        self.assertEqual((code, result["files"], err), (0, 1, ""))
        found = self.tmp / "found.jsonl"
        found.write_text(json.dumps(self.closing()), encoding="utf-8")
        code, result, err = self.main("read-import", "--state", self.state, "--reader", "a person", found)
        self.assertEqual((code, result["imports"][0]["files_with_reading"], err), (0, 1, ""))
        code, _, err = self.main("read-import", "--state", self.state, "--reader", "x", self.tmp / "none.jsonl")
        self.assertEqual(code, 1)
        self.assertIn("no such file", err)
        self.assertEqual(self.main("read-list", "--state", self.state, "--out", self.root / "out")[0], 1)
        self.assertEqual(self.main("read-import", "--state", self.state, found)[0], 2)


if __name__ == "__main__":
    unittest.main()
