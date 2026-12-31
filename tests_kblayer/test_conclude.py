"""Tests for conclusions and the investigation report: real pipeline on a tiny estate, no model."""

from __future__ import annotations

import contextlib
import io
import json
import os
from unittest import mock

from kblayer import api, cli, conclude, coverage, hooks, investigation, mcp_server, pipeline, store, trace
from tests_kblayer.helpers import TempCase

SPEC = (
    "---\norigin: original\n---\n# Payment API\n\n## Timeouts\n\n"
    "The request timeout is 30 seconds. Clients retry at most 3 times.\n"
)
PAGE = (
    "---\norigin: derived\nderived_from: specs/pay.md\n---\n# Payments overview\n\n## Timeouts\n\n"
    "Requests time out after 60 seconds, and clients retry up to 3 times.\n"
)
CONFIG = "service: payments\ntimeout_ms: 30000\nregion: north\n"
SPEC_LINE = {"path": "specs/pay.md", "lines": "8"}
PAGE_LINE = {"path": "docs/pay.md", "lines": "9"}


class ConcludeCase(TempCase):
    def setUp(self):
        super().setUp()
        self.root = self.make_root("kb", {"specs/pay.md": SPEC, "docs/pay.md": PAGE, "conf/pay.yaml": CONFIG})
        self.assertTrue(pipeline.run(self.state, [self.root])["ok"])
        self.server = mcp_server.Server(self.state)
        self.server._legacy_ready = True

    def call(self, name, arguments) -> dict:
        result = self.server._call_tool({"name": name, "arguments": arguments}, "tester")
        payload = json.loads(result["content"][0]["text"])
        self.assertEqual(result["isError"], "error" in payload, payload)
        return payload

    def concluded(self, *conclusions, question="What is the timeout?", **more) -> dict:
        return self.call("kb_conclude", {"question": question, "conclusions": list(conclusions), **more})

    def one(self, value=None, *evidence, claim="The timeout.") -> dict:
        given = {"claim": claim, "evidence": list(evidence)}
        if value is not None:
            given["value"] = value
        return self.concluded(given)["conclusions"][0]

    def rows(self):
        return self.trace().execute("SELECT * FROM trace ORDER BY seq").fetchall()


class SupportTests(ConcludeCase):
    def test_every_support_word(self):
        self.assertEqual(self.one("30 seconds", SPEC_LINE)["support"], "supported")
        differs = self.one("60 seconds", PAGE_LINE)
        self.assertEqual(differs["support"], "differs_from_source")
        self.assertEqual(differs["sources"], [{"path": "specs/pay.md", "line": 8, "value": "30 seconds", "kind": "probable"}])
        self.assertIn("Use 30 seconds from specs/pay.md:8", differs["what_to_do"])
        missing = self.one("45 seconds", SPEC_LINE)
        self.assertEqual(missing["support"], "value_not_in_evidence")
        self.assertIn("The request timeout is 30 seconds", " ".join(missing["reasons"]))
        self.assertEqual(self.one("30 s", {"path": "specs/none.md", "lines": "1"})["support"], "evidence_not_found")
        self.assertEqual(self.one("30 s")["support"], "no_evidence")

    def test_value_written_differently(self):
        for value in ("30s", "30 s", "0.5 min", "30000 ms"):
            with self.subTest(value=value):
                self.assertEqual(self.one(value, SPEC_LINE)["support"], "supported")
                self.assertEqual(self.one(value, {"path": "conf/pay.yaml", "lines": "2"})["support"], "supported")

    def test_words_are_compared_as_written_and_not_inside_other_words(self):
        region = {"path": "conf/pay.yaml", "lines": "3"}
        self.assertEqual(self.one("NORTH", region)["support"], "supported")
        self.assertEqual(self.one("nor", region)["support"], "value_not_in_evidence")
        self.assertEqual(self.one("300", {"path": "conf/pay.yaml", "lines": "2"})["support"], "value_not_in_evidence")

    def test_quote_and_lines(self):
        good = dict(SPEC_LINE, quote="request timeout is   30 seconds")
        self.assertEqual(self.one(None, good)["support"], "supported")
        for place, said in ((dict(SPEC_LINE, quote="timeout is 31 seconds"), "does not occur"),
                            ({"path": "specs/pay.md", "lines": "4", "quote": "30 seconds"}, "on lines 8-8"),
                            ({"path": "specs/pay.md", "lines": "99"}, "lines, so lines 99")):
            with self.subTest(said=said):
                entry = self.one(None, place)
                self.assertEqual(entry["support"], "evidence_not_found")
                self.assertIn(said, entry["reasons"][0])

    def test_one_missing_place_outweighs_the_others(self):
        entry = self.one("30 seconds", SPEC_LINE, {"path": "../x.md", "lines": "1"})
        self.assertEqual(entry["support"], "evidence_not_found")

    def test_the_source_value_beside_the_differing_page_is_supported(self):
        entry = self.one("30 seconds", SPEC_LINE, PAGE_LINE)
        self.assertEqual(entry["support"], "supported")
        self.assertIn("your value gives the source", " ".join(entry["reasons"]))

    def test_a_difference_about_another_type_of_value_does_not_count(self):
        entry = self.one("3", PAGE_LINE)
        self.assertEqual(entry["support"], "supported")
        self.assertIn("about a value that yours does not state", " ".join(entry["reasons"]))
        self.assertEqual(self.one(None, PAGE_LINE)["support"], "differs_from_source")

    def test_a_file_changed_since_the_scan_is_said(self):
        (self.root / "conf" / "pay.yaml").write_text("changed\n")
        entry = self.one("30 s", {"path": "conf/pay.yaml", "lines": "2"})
        self.assertEqual(entry["support"], "supported")
        self.assertIn("changed since the scan", " ".join(entry["reasons"]))


class ServedTests(ConcludeCase):
    def test_earlier_calls_of_this_session_only(self):
        self.call("kb_check", {"items": [SPEC_LINE]})
        other = mcp_server.Server(self.state)
        other._legacy_ready = True
        other._call_tool({"name": "kb_check", "arguments": {"items": [PAGE_LINE]}}, "other")
        answer = self.concluded({"claim": "a", "evidence": [SPEC_LINE]}, {"claim": "b", "evidence": [PAGE_LINE]})
        self.assertNotIn("served it", " ".join(answer["conclusions"][0].get("reasons", [])))
        self.assertIn("served it", " ".join(answer["conclusions"][1]["reasons"]))
        kept = trace.conclusions(self.trace())[3]["conclusions"]
        self.assertEqual([c["evidence"][0]["served_in"] for c in kept], [[1], []])

    def test_the_receipt_counts_a_conclusion_as_showing_no_content(self):
        self.one(None, PAGE_LINE)
        receipt = coverage.receipt(self.index(), self.trace(), self.server.session_id, ["specs/*"])
        self.assertEqual(receipt["exposed"], [])


class JoinedTests(ConcludeCase):
    """Hooks and the server write under two ids; one investigation is one session."""

    def hook(self, host, event, tool, tool_input, **more):
        payload = {"session_id": host, "hook_event_name": event, "tool_name": tool, "tool_input": tool_input,
                   "cwd": str(self.root), **more}
        return hooks.handle(payload, self.state, shell_hooks=True)

    def read(self, host, path):
        self.hook(host, "PostToolUse", "Read", {"file_path": str(self.root / path)}, tool_response={})

    def kb(self, host, server, name, arguments) -> dict:
        """A kb_ call as Claude Code makes it: the hook first, then the server."""
        self.assertEqual(self.hook(host, "PreToolUse", f"mcp__kblayer__{name}", arguments), {})
        result = server._call_tool({"name": name, "arguments": arguments}, "claude-code")
        return json.loads(result["content"][0]["text"])

    def new_server(self):
        server = mcp_server.Server(self.state)
        server._legacy_ready = True
        return server

    def conclusion(self, *paths):
        lines = {"specs/pay.md": SPEC_LINE, "docs/pay.md": PAGE_LINE}
        return {"question": "Timeout?", "conclusions": [{"claim": "c", "evidence": [lines[p] for p in paths]}]}

    def test_a_conclusion_as_the_first_call_sees_the_reads_before_it(self):
        self.read("host-a", "specs/pay.md")
        answer = self.kb("host-a", self.server, "kb_conclude", self.conclusion("specs/pay.md", "docs/pay.md"))
        reasons = answer["conclusions"][0]["reasons"]
        self.assertNotIn("specs/pay.md", " ".join(r for r in reasons if "served" in r))
        self.assertIn("docs/pay.md: no recorded call of this session served it", reasons)

    def test_either_id_gives_the_whole_investigation(self):
        self.read("host-a", "docs/pay.md")
        self.kb("host-a", self.server, "kb_check", {"items": [SPEC_LINE]})
        self.read("host-a", "conf/pay.yaml")
        self.kb("host-a", self.server, "kb_conclude", self.conclusion("specs/pay.md", "docs/pay.md"))
        for session in ("host-a", self.server.session_id):
            with self.subTest(session=session):
                report = investigation.steps(self.trace(), self.index(), session)
                self.assertEqual(report["session_id"], "host-a")
                self.assertEqual([s["tool"] for s in report["steps"]], ["Read", "kb_check", "Read", "kb_conclude"])
                self.assertEqual(report["server_sessions"], [self.server.session_id])
                self.assertEqual(trace.summarize(self.trace(), session)["rows"], 4)
                receipt = coverage.receipt(self.index(), self.trace(), session, ["**/*"])
                self.assertEqual(sorted(e["path"] for e in receipt["exposed"]), ["conf/pay.yaml", "docs/pay.md"])
                self.assertEqual([e["path"] for e in receipt["named_only"]], ["specs/pay.md"])     # kb_check
        text = investigation.as_text(report)
        self.assertIn("file shown in step 2", text)
        self.assertIn("file shown in step 1", text)
        self.assertEqual(report["coverage_level"], "mcp_file_and_shell_hooks")
        self.assertEqual(investigation.newest_session(self.trace()), "host-a")
        (listed,) = investigation.sessions(self.trace())["sessions"]
        self.assertEqual((listed["session_id"], listed["calls"]), ("host-a", 4))
        self.assertEqual(trace.summarize(self.trace())["sessions"], 1)
        self.assertEqual(trace.verify_chain(self.trace()), (True, 6, None))

    def test_two_agents_are_not_mixed_up(self):
        other = self.new_server()
        self.read("host-a", "specs/pay.md")
        self.read("host-b", "docs/pay.md")
        self.kb("host-a", self.server, "kb_find", {"query": "timeout"})
        self.kb("host-b", other, "kb_find", {"query": "retries"})
        for host, server in (("host-a", self.server), ("host-b", other)):
            self.assertEqual(trace.session_rows(self.trace(), server.session_id)[0], host)
            self.assertEqual(trace.summarize(self.trace(), host)["rows"], 2)

    def test_the_same_call_by_two_agents_at_once_joins_neither(self):
        other = self.new_server()
        arguments = {"query": "timeout"}
        for host in ("host-a", "host-b"):
            self.hook(host, "PreToolUse", "mcp__kblayer__kb_find", arguments)
        for server in (other, self.server):
            server._call_tool({"name": "kb_find", "arguments": arguments}, "claude-code")
        for server in (other, self.server):
            self.assertEqual(trace.session_rows(self.trace(), server.session_id)[0], server.session_id)

    def test_a_server_that_outlives_the_agents_session_is_joined_anew(self):
        self.kb("host-a", self.server, "kb_find", {"query": "timeout"})
        self.kb("host-b", self.server, "kb_find", {"query": "timeout"})
        for host in ("host-a", "host-b"):
            self.assertEqual(trace.summarize(self.trace(), host)["rows"], 1)

    def test_a_hook_row_whose_call_never_came_is_dropped_after_a_while(self):
        with mock.patch.object(store, "utc_now", return_value="2026-01-01T00:00:00Z"):
            self.hook("host-a", "PreToolUse", "mcp__kblayer__kb_find", {"query": "timeout"})
        self.call("kb_find", {"query": "timeout"})
        self.assertEqual(trace.session_rows(self.trace(), self.server.session_id)[0], self.server.session_id)

    def test_without_hooks_it_says_what_is_not_known(self):
        answer = self.concluded({"claim": "c", "evidence": [PAGE_LINE]})
        self.assertIn("does not mean that it did not read it", " ".join(answer["conclusions"][0]["reasons"]))
        (self.state / "hooks_installed").write_text("another project\n")
        self.call("kb_find", {"query": "timeout"})
        report = investigation.steps(self.trace(), None, self.server.session_id)
        self.assertEqual(report["coverage_level"], "mcp_only")
        self.assertIn("opened or searched by itself were not recorded", investigation.as_text(report))

    def test_the_command_line_takes_the_agents_session(self):
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "host-a"}):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cli.main(["check", "specs/pay.md:8", "--state", str(self.state)]), 0)
        self.read("host-a", "docs/pay.md")
        self.assertEqual(trace.summarize(self.trace(), "host-a")["rows"], 2)

    def test_the_summary_for_the_person_counts_both(self):
        self.read("host-a", "docs/pay.md")
        self.kb("host-a", self.server, "kb_find", {"query": "request timeout"})
        message = self.hook("host-a", "Stop", None, {})["systemMessage"]
        self.assertIn("3 scanned files", message)


class StoredTests(ConcludeCase):
    def test_question_and_conclusion_are_kept_and_covered_by_the_chain(self):
        self.one("30 seconds", SPEC_LINE, claim="DB_PASSWORD=quillfin-9931-zz")
        row = self.rows()[0]
        self.assertEqual(row["query_text"], "What is the timeout?")
        kept = trace.conclusions(self.trace())[1]
        self.assertNotIn("quillfin", json.dumps(kept))
        self.assertEqual(trace.verify_chain(self.trace()), (True, 1, None))

    def test_tampering_is_detected(self):
        self.one("30 seconds", SPEC_LINE)
        conn = self.trace()
        for statement in (
            "UPDATE trace_conclusion SET content_json = replace(content_json, 'supported', 'differs_from_source')",
            "DELETE FROM trace_conclusion",
            "UPDATE trace SET conclusion_sha = ''",
            "DELETE FROM trace",
        ):
            with self.subTest(statement=statement):
                conn.execute(statement)
                self.assertFalse(trace.verify_chain(conn)[0])
                conn.rollback()
        self.assertTrue(trace.verify_chain(conn)[0])

    def test_opt_out_keeps_hashes_only(self):
        with mock.patch.dict(os.environ, {"KBLAYER_TRACE_QUERIES": "0"}):
            self.call("kb_find", {"query": "timeout"})
            self.one("30 seconds", SPEC_LINE)
        self.assertEqual([r["query_text"] for r in self.rows()], ["", ""])
        self.assertEqual(self.rows()[1]["query_hash"], store.sha256_hex(b"What is the timeout?"))
        kept = trace.conclusions(self.trace())[2]
        self.assertEqual(kept["question"], "")
        report = investigation.as_text(investigation.steps(self.trace(), None, self.server.session_id))
        self.assertIn("text not kept", report)
        self.assertNotIn("What is the timeout", report)

    def test_an_older_trace_verifies_and_is_upgraded(self):
        self.call("kb_find", {"query": "timeout"})
        conn = self.trace()
        self.assertNotIn("conclusion_sha", [r[1] for r in conn.execute("PRAGMA table_info(trace)")])
        self.assertEqual(trace.verify_chain(conn), (True, 1, None))
        self.one("30 seconds", SPEC_LINE)
        self.call("kb_find", {"query": "timeout"})
        self.assertEqual(trace.verify_chain(self.trace()), (True, 3, None))


class LimitTests(ConcludeCase):
    def test_size_caps(self):
        claim = {"claim": "c"}
        for arguments in (
            {"question": "q", "conclusions": []},
            {"question": "q", "conclusions": [claim] * 21},
            {"question": "q" * 2001, "conclusions": [claim]},
            {"question": "q", "conclusions": [{"claim": "c" * 1001}]},
            {"question": "q", "conclusions": [{"claim": "c", "evidence": [SPEC_LINE] * 11}]},
            {"question": "q", "conclusions": [{"claim": "c", "evidence": [{"path": "a"}]}]},
            {"question": "q", "conclusions": [claim], "not_found": ["n"] * 21},
        ):
            with self.subTest(arguments=str(arguments)[:60]):
                self.assertEqual(self.call("kb_conclude", arguments)["error"], "invalid_arguments")
        self.assertEqual(trace.conclusions(self.trace()), {})

    def test_the_largest_answer_fits(self):
        many = [{"claim": "c" * 1000, "value": "45 seconds", "evidence": [PAGE_LINE] * 10}] * 20
        result = self.server._call_tool(
            {"name": "kb_conclude", "arguments": {"question": "q", "conclusions": many}}, "tester")
        self.assertLessEqual(len(result["content"][0]["text"]), mcp_server.RESULT_CAPS["kb_conclude"])
        self.assertEqual(len(trace.conclusions(self.trace())[1]["conclusions"]), 20)


class ReportTests(ConcludeCase):
    def test_steps_and_sessions(self):
        self.call("kb_check", {"items": [SPEC_LINE]})
        self.concluded({"claim": "30 s it is.", "value": "30 s", "evidence": [SPEC_LINE]},
                       {"claim": "Unread page.", "evidence": [PAGE_LINE]}, not_found=["a staging value"])
        report = investigation.steps(self.trace(), self.index(), self.server.session_id)
        self.assertEqual([s["step"] for s in report["steps"]], [1, 2])
        self.assertGreaterEqual(report["steps"][0]["files"][0]["passages"], 1)
        text = investigation.as_text(report)
        self.assertTrue(text.isascii())
        for part in ("Step 1", "kb_check", "asked: What is the timeout?", "conclusion 1: supported",
                     "file shown in step 1", "| The request timeout is 30 seconds", "no recorded call of this session served it",
                     "not found: a staging value", "Not seen by this trace", "Trace chain: intact"):
            self.assertIn(part, text)
        listed = investigation.sessions(self.trace())
        self.assertEqual(listed["sessions"][0]["first_question"], "What is the timeout?")
        self.assertIn(self.server.session_id, investigation.as_text(listed))

    def test_non_ascii_is_escaped(self):
        self.one(claim="Fizetés ‹x›")
        report = investigation.steps(self.trace(), None, self.server.session_id)
        self.assertIn("Fizet\\xe9s", investigation.as_text(report))


class CliTests(ConcludeCase):
    def run_cli(self, *argv) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main([*argv, "--state", str(self.state)])
        return code, out.getvalue() + err.getvalue()

    def test_conclude_then_report(self):
        given = self.tmp / "given.json"
        given.write_text(json.dumps({"question": "Timeout?", "conclusions": [
            {"claim": "30 s.", "value": "30 s", "evidence": [SPEC_LINE]}]}), encoding="utf-8")
        self.assertEqual(self.run_cli("check", "specs/pay.md:8", "--session", "t")[0], 0)
        code, out = self.run_cli("conclude", str(given), "--session", "t")
        self.assertEqual((code, json.loads(out)["summary"]), (0, {"supported": 1}))
        code, out = self.run_cli("trace", "--steps", "--session", "last")
        self.assertEqual(code, 0)
        self.assertIn("file shown in step 1", out)
        code, out = self.run_cli("trace", "--steps", "--json")
        self.assertEqual(json.loads(out)["sessions"][0]["conclusions"], 1)
        code, out = self.run_cli("trace")
        self.assertEqual(json.loads(out)["by_tool"], {"check": 1, "conclude": 1})

    def test_input_that_is_no_conclusion(self):
        given = self.tmp / "bad.json"
        for content in ("not json", "{}", '{"question": "q", "conclusions": []}'):
            given.write_text(content)
            self.assertEqual(self.run_cli("conclude", str(given))[0], 2)
