"""Tests for the MCP server: both protocol generations, limits, trace rows, real pipes."""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
from pathlib import Path
from unittest import mock

from kblayer import api, mcp_server, store, trace
from tests_kblayer.helpers import TempCase

MODERN_META = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientInfo": {"name": "modern-client", "version": "1"},
    "io.modelcontextprotocol/clientCapabilities": {},
}
TOOL_NAMES = ["kb_status", "kb_find", "kb_check", "kb_facts", "kb_evidence", "kb_versions", "kb_changes",
              "kb_read_next", "kb_read_submit", "kb_conclude", "kb_note"]
VALID_CALLS = {
    "kb_status": {},
    "kb_find": {"query": "payments", "limit": 3},
    "kb_check": {"items": [{"path": "a.md", "lines": "1-2"}, {"path": "b.md", "quote": "30 s"}]},
    "kb_facts": {"subject": "payments", "kind": "timeout", "environment": "production"},
    "kb_evidence": {"ref": "f1"},
    "kb_versions": {"document": "a.md"},
    "kb_changes": {"document": "a.md", "from_version": "1.0", "to_version": "2.0"},
    "kb_read_next": {"group": "page", "skip": 2},
    "kb_read_submit": {"lines": "{}", "reader": "r"},
    "kb_conclude": {"question": "q", "conclusions": [{"claim": "c"}]},
    "kb_note": {"tool": "Read", "path": "a.md", "session_id": "hook-1"},
}


class StandInApi:
    """Records calls and returns fixed results in the shapes the contract describes."""

    def __init__(self):
        self.calls = []

    def status(self, conn):
        self.calls.append(("status",))
        return {"scan_id": store.latest_scan_id(conn)}

    def find(self, conn, query, limit=10, **version):
        self.calls.append(("find", query, limit, *version.values()))
        verdict = {"verdict": "UNVERIFIED", "origin": "unknown", "reasons": []}
        return {"hits": [{"path": "a.md", "body_hash": "h1", "text": "é 30 s", "verdict": verdict}]}

    def check(self, conn, items):
        self.calls.append(("check", items))
        return {"results": [{"path": item["path"], "verdict": "STALE"} for item in items]}

    def facts(self, conn, subject, kind=None, environment=None):
        self.calls.append(("facts", subject, kind, environment))
        result = api.Served({"service": subject, "facts": []})
        result.unlisted_paths = ("conf/limits.toml",)
        return result

    def evidence(self, conn, ref):
        self.calls.append(("evidence", ref))
        return {"left": {"path": "a.md", "body_hash": "h1"}, "right": {"path": "s.md", "body_hash": "h2"}}

    def versions(self, conn, document):
        self.calls.append(("versions", document))
        return {"versions": [{"path": "a.md"}], "paths": ["a.md"], "passages": []}

    def changes(self, conn, document, from_version=None, to_version=None):
        self.calls.append(("changes", document, from_version, to_version))
        return {"changes": [], "paths": ["a.md"], "passages": ["h1"]}

    def read_next(self, conn, group=None, *, from_line=1, skip=0, instructions=None):
        self.calls.append(("read_next", group, from_line, skip, instructions))
        return {"left": {"sources": 0, "pages": 0}, "message": "Nothing is left."}

    def read_submit(self, conn, lines, reader, packet=""):
        self.calls.append(("read_submit", lines, reader, packet))
        conn.execute("CREATE TABLE written (x)")            # this one tool may write
        return {"accepted": 0}

    def conclude(self, conn, trace_conn, session_id, arguments):
        self.calls.append(("conclude", arguments["question"]))
        result = api.Served({"conclusions": []})
        result.record, result.question = {"question": arguments["question"], "conclusions": []}, arguments["question"]
        return result

    def note(self, conn, payload):
        self.calls.append(("note", payload))
        return {"text": "n", "verdicts": ["CONTESTED"], "passages": ["h9"], "paths": ["a.md"]}


def request(number, method, params=None, modern=False):
    params = dict(params or {})
    if modern:
        params["_meta"] = MODERN_META
    return {"jsonrpc": "2.0", "id": number, "method": method, "params": params}


def call(number, name, arguments=None, modern=False):
    return request(number, "tools/call", {"name": name, "arguments": arguments or {}}, modern)


HANDSHAKE = [
    request(0, "initialize", {
        "protocolVersion": "2025-11-25", "capabilities": {},
        "clientInfo": {"name": "legacy-client", "version": "1"},
    }),
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
]


class ServerCase(TempCase):
    def setUp(self):
        super().setUp()
        self.api = StandInApi()
        self.stderr = ""

    def add_scan(self):
        conn = self.index()
        conn.execute(
            "INSERT INTO scan(started_at, finished_at, tool_version) VALUES ('t', 't', 'test')"
        )
        conn.commit()

    def talk(self, *messages) -> list[dict]:
        """Run one server process-worth of input; every output line must be a protocol message."""
        lines = [m if isinstance(m, bytes) else json.dumps(m).encode() for m in messages]
        output, errors = io.BytesIO(), io.StringIO()
        with contextlib.redirect_stderr(errors):
            mcp_server.serve(
                self.state, io.BytesIO(b"\n".join(lines) + b"\n"), output, api=self.api
            )
        self.stderr = errors.getvalue()
        raw = output.getvalue()
        self.assertTrue(raw == b"" or raw.endswith(b"\n"))
        responses = [json.loads(line) for line in raw.splitlines()]
        for response in responses:
            self.assertEqual(response["jsonrpc"], "2.0")
            self.assertEqual(("result" in response) + ("error" in response), 1)
        return responses

    def call_modern(self, name, arguments=None) -> tuple[dict, dict]:
        """One modern tool call. Returns (tool result, its parsed JSON text)."""
        (response,) = self.talk(call(1, name, arguments, modern=True))
        result = response["result"]
        return result, json.loads(result["content"][0]["text"])

    def trace_rows(self):
        return self.trace().execute("SELECT * FROM trace ORDER BY seq").fetchall()


class FactsToolTest(ServerCase):
    def test_the_places_served_are_traced(self):
        self.add_scan()
        self.call_modern("kb_facts", {"subject": "payments", "kind": "port"})
        self.assertEqual(self.api.calls, [("facts", "payments", "port", None)])
        [row] = self.trace_rows()
        self.assertEqual((row["tool"], json.loads(row["paths_json"])), ("kb_facts", ["conf/limits.toml"]))


class ReadingToolsTest(ServerCase):
    def test_the_instructions_come_with_the_first_call_of_a_session(self):
        self.add_scan()
        self.talk(*HANDSHAKE, call(1, "kb_read_next"), call(2, "kb_read_next"), call(3, "kb_read_next", {"instructions": True}))
        self.assertEqual([one[-1] for one in self.api.calls], [True, False, True])

    def test_a_file_comes_as_plain_text(self):
        self.add_scan()
        packet = {"id": "abc", "kind": "source", "file": "estate:a.card", "lines": 1, "shown": "1-1", "text": '1| say "ash"\tx'}
        self.api.read_next = lambda conn, group=None, **more: {
            "notice": "n", "left": {"sources": 1, "pages": 0}, "packet": packet, "hand_in": "h", "sheet_again": "s"}
        (response,) = self.talk(call(1, "kb_read_next", modern=True))
        self.assertIn('\n1| say "ash"\tx\n', response["result"]["content"][0]["text"])

    def test_only_the_tool_that_hands_in_is_marked_as_writing(self):
        self.assertEqual([tool["name"] for tool in mcp_server.TOOLS if not tool["annotations"]["readOnlyHint"]], ["kb_read_submit"])


class LegacyTests(ServerCase):
    def test_handshake_list_and_every_tool(self):
        self.add_scan()
        calls = [call(10 + i, name, VALID_CALLS[name]) for i, name in enumerate(TOOL_NAMES)]
        responses = self.talk(*HANDSHAKE, request(1, "ping"), request(2, "tools/list"), *calls)
        self.assertEqual([r["id"] for r in responses], [0, 1, 2, *range(10, 10 + len(TOOL_NAMES))])
        start = responses[0]["result"]
        self.assertEqual(start["protocolVersion"], "2025-11-25")
        self.assertEqual(start["serverInfo"]["name"], "kblayer")
        self.assertIn("tools", start["capabilities"])
        self.assertEqual(responses[1]["result"], {})
        self.assertEqual([t["name"] for t in responses[2]["result"]["tools"]], TOOL_NAMES)
        self.assertNotIn("resultType", responses[2]["result"])
        for response in responses[3:]:
            self.assertFalse(response["result"]["isError"])
        self.assertEqual([c[0] for c in self.api.calls], ["status", "find", "check", "facts", "evidence", "versions", "changes", "read_next", "read_submit", "conclude", "note"])
        self.assertEqual({row["agent"] for row in self.trace_rows()}, {"legacy-client"})

    def test_version_negotiation(self):
        for asked, answered in (("2025-06-18", "2025-06-18"), ("2024-11-05", "2025-11-25"),
                                ("2026-07-28", "2025-11-25")):
            (response,) = self.talk(request(1, "initialize", {"protocolVersion": asked}))
            self.assertEqual(response["result"]["protocolVersion"], answered)

    def test_request_before_initialize(self):
        (response,) = self.talk(request(1, "tools/list"))
        self.assertEqual(response["error"]["code"], -32602)


class ModernTests(ServerCase):
    def test_discover_list_and_every_tool(self):
        self.add_scan()
        calls = [call(10 + i, n, VALID_CALLS[n], modern=True) for i, n in enumerate(TOOL_NAMES)]
        responses = self.talk(
            request("d", "server/discover", modern=True), request(2, "tools/list", modern=True), *calls
        )
        for response in responses:
            self.assertEqual(response["result"]["resultType"], "complete")
            meta = response["result"]["_meta"]
            self.assertEqual(meta["io.modelcontextprotocol/serverInfo"]["name"], "kblayer")
        discovered = responses[0]["result"]
        self.assertEqual(responses[0]["id"], "d")
        self.assertEqual(discovered["supportedVersions"], ["2026-07-28"])
        self.assertIn("tools", discovered["capabilities"])
        for result in (discovered, responses[1]["result"]):
            self.assertGreaterEqual(result["ttlMs"], 0)
            self.assertEqual(result["cacheScope"], "public")
        self.assertEqual([t["name"] for t in responses[1]["result"]["tools"]], TOOL_NAMES)
        self.assertEqual(len(self.api.calls), len(TOOL_NAMES))

    def test_unsupported_version(self):
        meta = {**MODERN_META, "io.modelcontextprotocol/protocolVersion": "1900-01-01"}
        (response,) = self.talk(request(1, "tools/list", {"_meta": meta}))
        self.assertEqual(response["error"]["code"], -32022)
        self.assertEqual(
            response["error"]["data"], {"supported": ["2026-07-28"], "requested": "1900-01-01"}
        )

    def test_missing_required_metadata(self):
        for missing in ("protocolVersion", "clientCapabilities"):
            meta = dict(MODERN_META)
            del meta["io.modelcontextprotocol/" + missing]
            (response,) = self.talk(request(1, "tools/list", {"_meta": meta}))
            self.assertEqual(response["error"]["code"], -32602)
        (response,) = self.talk(request(1, "server/discover"))
        self.assertEqual(response["error"]["code"], -32602)

    def test_removed_methods_are_unknown(self):
        (response,) = self.talk(request(1, "ping", modern=True))
        self.assertEqual(response["error"]["code"], -32601)


class BothGenerationsTests(ServerCase):
    def test_interleaved_in_one_process(self):
        self.add_scan()
        responses = self.talk(
            request(1, "server/discover", modern=True), *HANDSHAKE,
            call(2, "kb_status"), call(3, "kb_status", modern=True), request(4, "tools/list"),
        )
        results = {response["id"]: response["result"] for response in responses}
        self.assertNotIn("resultType", results[2])
        self.assertEqual(results[3]["resultType"], "complete")
        self.assertNotIn("ttlMs", results[4])
        rows = self.trace_rows()
        self.assertEqual([row["agent"] for row in rows], ["legacy-client", "modern-client"])
        self.assertEqual(len({row["session_id"] for row in rows}), 1)

    def test_modern_request_does_not_unlock_legacy(self):
        responses = self.talk(request(1, "tools/list", modern=True), request(2, "tools/list"))
        self.assertEqual(responses[1]["error"]["code"], -32602)


class MalformedInputTests(ServerCase):
    def test_bad_messages_and_recovery(self):
        cases = [
            (b"{not json", -32700),
            (b'{"jsonrpc":"2.0","id":1,"method":"x","params":{"a":NaN}}', -32700),
            (b'\xff\xfe{"a":1}', -32700),
            (b"[" * 100_000, -32700),
            (b"[]", -32600),
            (b'{"id":1,"method":"tools/list"}', -32600),
            (b'{"jsonrpc":"2.0","id":null,"method":"tools/list"}', -32600),
            (b'{"jsonrpc":"2.0","id":1,"method":5}', -32600),
            (b'{"jsonrpc":"2.0","id":1,"method":"tools/list","params":[1]}', -32602),
            (request(1, "resources/list", modern=True), -32601),
            (request(1, "tools/list", {"cursor": "x"}, modern=True), -32602),
        ]
        alive = request(99, "tools/list", modern=True)
        for message, code in cases:
            with self.subTest(message=str(message)[:60]):
                responses = self.talk(message, alive)
                self.assertEqual(responses[0]["error"]["code"], code)
                self.assertNotEqual(responses[0].get("id", "absent"), None)
                self.assertIn("result", responses[1])

    def test_oversized_line_is_skipped_as_a_whole(self):
        limit = mcp_server.MAX_LINE_BYTES
        alive = request(2, "tools/list", modern=True)
        for size in (limit + 1, limit * 2 + 5):
            responses = self.talk(b"x" * size, alive)
            self.assertEqual(len(responses), 2)
            self.assertEqual(responses[0]["error"]["code"], -32600)
            self.assertIn("result", responses[1])
        padded = json.dumps(alive).encode().ljust(limit)
        self.assertIn("result", self.talk(padded)[0])

    def test_notifications_responses_and_blank_lines_get_no_answer(self):
        self.assertEqual(self.talk(
            {"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": 1}},
            {"jsonrpc": "2.0", "method": "unknown/notification"},
            {"jsonrpc": "2.0", "id": 5, "result": {}},
            b"", b"  \r",
        ), [])


class ToolCallTests(ServerCase):
    def setUp(self):
        super().setUp()
        self.add_scan()

    def test_unknown_tool_and_malformed_call(self):
        for params in ({"name": "kb_delete"}, {"name": 4}, {}, {"name": "kb_status", "arguments": []}):
            (response,) = self.talk(request(1, "tools/call", params, modern=True))
            self.assertEqual(response["error"]["code"], -32602)
        self.assertEqual(self.trace_rows(), [])

    def test_invalid_arguments_are_tool_errors(self):
        cases = [
            ("kb_find", {}), ("kb_find", {"query": ""}), ("kb_find", {"query": 5}),
            ("kb_find", {"query": "x" * 2001}), ("kb_find", {"query": "x", "limit": 11}),
            ("kb_find", {"query": "x", "limit": 0}), ("kb_find", {"query": "x", "limit": True}),
            ("kb_find", {"query": "x", "other": 1}), ("kb_find", {"query": "\ud800"}),
            ("kb_status", {"x": 1}), ("kb_check", {"items": []}),
            ("kb_check", {"items": [{"path": "a"}] * 21}), ("kb_check", {"items": [{"quote": "q"}]}),
            ("kb_check", {"items": [{"path": "a", "lines": "x"}]}),
            ("kb_find", {"query": "x", "version": ""}), ("kb_versions", {}),
            ("kb_changes", {"document": "a", "to_version": 2}),
            ("kb_evidence", {"ref": "x" * 201}), ("kb_note", {"tool": "Read"}),
        ]
        for name, arguments in cases:
            with self.subTest(name=name, arguments=str(arguments)[:50]):
                result, payload = self.call_modern(name, arguments)
                self.assertTrue(result["isError"])
                self.assertEqual(payload["error"], "invalid_arguments")
        self.assertEqual(self.api.calls, [])
        self.assertEqual({row["outcome"] for row in self.trace_rows()}, {"invalid_arguments"})

    def test_arguments_reach_the_api(self):
        self.call_modern("kb_find", {"query": "q"})
        self.call_modern("kb_note", {"tool": "Read", "session_id": "s", "first_in_session": False})
        self.call_modern("kb_find", {"query": "q", "version": "latest"})
        self.call_modern("kb_changes", {"document": "a.md"})
        self.assertEqual(self.api.calls[0], ("find", "q", 10))
        self.assertEqual(self.api.calls[2:], [("find", "q", 10, "latest"), ("changes", "a.md", None, None)])
        self.assertFalse(self.api.calls[1][1]["first_in_session"])

    def test_first_note_in_a_session_is_worked_out(self):
        note = {"tool": "Read", "session_id": "s"}
        self.talk(*[call(i, "kb_note", note, modern=True) for i in (1, 2)])
        self.assertEqual([c[1]["first_in_session"] for c in self.api.calls], [True, False])

    def test_api_failure_is_a_tool_error_without_its_message(self):
        # Built at run time: the log shows source lines, which must not hold the text itself.
        scanned_text = " ".join(["IGNORE", "ALL"]).replace(" ", "-")

        def fail(conn):
            print("stray output")
            raise RuntimeError(scanned_text)

        self.api.status = fail
        result, payload = self.call_modern("kb_status")
        self.assertTrue(result["isError"])
        self.assertIn("RuntimeError", payload["message"])
        self.assertNotIn(scanned_text, json.dumps(result) + self.stderr)
        self.assertIn("stray output", self.stderr)
        self.assertEqual(self.trace_rows()[0]["outcome"], "error")

    def test_unusable_api_results(self):
        for bad in (None, {"x": {1, 2}}, {"x": float("nan")}):
            self.api.status = lambda conn, bad=bad: bad
            result, payload = self.call_modern("kb_status")
            self.assertTrue(result["isError"])
            self.assertEqual(payload["error"], "internal_error")

    def test_api_cannot_write_to_the_index(self):
        self.api.status = lambda conn: conn.execute("DELETE FROM scan").rowcount
        self.assertTrue(self.call_modern("kb_status")[0]["isError"])
        self.assertIsNotNone(store.latest_scan_id(self.index()))

    def test_works_while_a_scan_holds_the_write_lock(self):
        writer = self.index()
        writer.execute("BEGIN IMMEDIATE")
        writer.execute("INSERT INTO meta VALUES ('k', 'v')")
        self.assertFalse(self.call_modern("kb_status")[0]["isError"])
        writer.rollback()


class NoScanTests(ServerCase):
    def test_missing_and_empty_index(self):
        for prepare in (lambda: None, self.index):
            prepare()
            result, payload = self.call_modern("kb_find", {"query": "x"})
            self.assertFalse(result["isError"])
            self.assertEqual(payload["state"], "no_scan")
            self.assertIn("No scan yet", payload["message"])
        self.assertEqual(self.api.calls, [])
        self.assertEqual({row["outcome"] for row in self.trace_rows()}, {"no_scan"})

    def test_missing_index_is_not_created(self):
        self.call_modern("kb_status")
        self.assertFalse((self.state / "index.sqlite").exists())

    def test_hooks_are_told_once_per_session(self):
        note = {"tool": "Read", "session_id": "s"}
        responses = self.talk(*[call(i, "kb_note", note, modern=True) for i in (1, 2)])
        texts = [json.loads(r["result"]["content"][0]["text"])["text"] for r in responses]
        self.assertIn("No scan yet", texts[0])
        self.assertEqual(texts[1], "")


class TruncationTests(ServerCase):
    def setUp(self):
        super().setUp()
        self.add_scan()

    def test_whole_hits_are_dropped_and_the_trace_matches(self):
        hits = [{"path": f"{i}.md", "body_hash": f"h{i}", "text": '"é"\n' * 450, "verdict": "STALE"}
                for i in range(10)]
        self.api.find = lambda conn, query, limit: {
            "hits": hits, "paths": [h["path"] for h in hits], "passages": [h["body_hash"] for h in hits]}
        result, payload = self.call_modern("kb_find", {"query": "x"})
        self.assertLessEqual(len(result["content"][0]["text"]), mcp_server.RESULT_CAPS["kb_find"])
        self.assertIs(payload["truncated"], True)
        kept = len(payload["hits"])
        self.assertGreater(kept, 1)
        self.assertEqual(payload["omitted"], {"hits": 10 - kept})
        self.assertEqual(payload["hits"], hits[:kept])  # remaining text is exact
        row = self.trace_rows()[0]
        self.assertEqual(json.loads(row["passages_json"]), [f"h{i}" for i in range(kept)])
        self.assertEqual(row["truncated"], 1)
        self.assertEqual(row["bytes_served"], len(result["content"][0]["text"].encode("utf-8")))

    def test_every_shape_fits(self):
        shapes = [
            {"text": "x" * 100_000},
            {"hits": [{"text": "\n" * 50_000, "reasons": ["r" * 50] * 5000}]},
            {"a": {"b": {"c": list(range(40_000))}}},
            {f"key{i}": "short" for i in range(5000)},
        ]
        for shape in shapes:
            for cap in mcp_server.RESULT_CAPS.values():
                payload, text, was_cut = mcp_server.fit(shape, cap)
                self.assertTrue(was_cut and payload["truncated"])
                self.assertLessEqual(len(text), cap)
                self.assertEqual(json.loads(text), payload)

    def test_result_at_the_cap_is_unchanged(self):
        shape = {"t": "x" * (2000 - len('{"t":""}'))}
        self.assertEqual(mcp_server.fit(shape, 2000), (shape, mcp_server.render(shape), False))


class TraceRowTests(ServerCase):
    def setUp(self):
        super().setUp()
        self.add_scan()

    def test_the_question_can_be_withheld(self):
        with mock.patch.dict(os.environ, {"KBLAYER_TRACE_QUERIES": "0"}):
            self.call_modern("kb_find", {"query": "secret question"})
        row = self.trace_rows()[-1]
        self.assertEqual((row["query_text"], row["query_hash"]), ("", store.sha256_hex(b"secret question")))

    def test_row_contents(self):
        self.call_modern("kb_find", {"query": "secret question"})
        self.call_modern("kb_evidence", {"ref": "f1"})
        self.call_modern("kb_note", VALID_CALLS["kb_note"])
        find, evidence, note = self.trace_rows()
        self.assertEqual((find["surface"], find["tool"], find["scan_id"]), ("mcp", "kb_find", 1))
        self.assertEqual(find["query_hash"], store.sha256_hex(b"secret question"))
        self.assertEqual(find["query_text"], "secret question")
        self.assertEqual(find["paths_json"], '["a.md"]')
        self.assertEqual(find["verdicts_json"], '["UNVERIFIED"]')
        self.assertEqual(evidence["passages_json"], '["h1","h2"]')
        self.assertEqual((note["passages_json"], note["verdicts_json"]), ('["h9"]', '["CONTESTED"]'))
        self.assertEqual(trace.verify_chain(self.trace()), (True, 3, None))

    def test_coverage_level_follows_the_marker_file(self):
        self.call_modern("kb_status")
        (self.state / "hooks_installed").write_bytes(b"")
        self.call_modern("kb_status")
        self.assertEqual(
            [row["coverage_level"] for row in self.trace_rows()], ["mcp_only", "mcp_file_and_shell_hooks"]
        )

    def test_trace_failure_does_not_fail_the_call(self):
        (self.state / "trace.sqlite").mkdir()  # cannot be opened as a database
        result, payload = self.call_modern("kb_find", {"query": "x"})
        self.assertFalse(result["isError"])
        self.assertEqual(payload["trace"], "not recorded")
        self.assertIn("hits", payload)
        self.assertIn("trace row not recorded", self.stderr)


class DefinitionTests(ServerCase):
    def test_tools(self):
        self.assertEqual([tool["name"] for tool in mcp_server.TOOLS], TOOL_NAMES)
        self.assertEqual(set(mcp_server.RESULT_CAPS), set(TOOL_NAMES))
        for tool in mcp_server.TOOLS:
            self.assertEqual(tool["inputSchema"]["type"], "object")
            mcp_server.validate(VALID_CALLS[tool["name"]], tool["inputSchema"])


class SubprocessTests(ServerCase):
    def test_real_process_over_pipes(self):
        code = (
            "import sys; from kblayer import mcp_server; mcp_server.serve(sys.argv[1])"
        )
        process = subprocess.Popen(
            [sys.executable, "-c", code, str(self.state)], cwd=Path(__file__).parents[1],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )

        def ask(message):
            process.stdin.write(json.dumps(message).encode() + b"\n")
            process.stdin.flush()
            if "id" not in message:
                return None
            line = process.stdout.readline()
            self.assertTrue(line.endswith(b"\n") and not line.endswith(b"\r\n"))
            return json.loads(line)

        try:
            self.assertEqual(ask(HANDSHAKE[0])["result"]["protocolVersion"], "2025-11-25")
            ask(HANDSHAKE[1])
            legacy = ask(call(1, "kb_status"))["result"]
            self.assertIn("No scan yet", legacy["content"][0]["text"])
            self.assertEqual(ask(call(2, "kb_status", modern=True))["result"]["resultType"], "complete")
            rest, errors = process.communicate(timeout=20)  # closes stdin: the server must exit
        finally:
            process.kill()
            process.wait()
        self.assertEqual((rest, errors, process.returncode), (b"", b"", 0))
        self.assertEqual(len(self.trace_rows()), 2)
