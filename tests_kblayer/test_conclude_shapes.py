"""Shapes of claims that a literal comparison doubted, each with a case that must stay doubted."""

from __future__ import annotations

import contextlib
import io
import json
import os

from kblayer import api, cli, mcp_server, pipeline, store
from tests_kblayer.helpers import TempCase

HAPROXY = (
    "frontend quillfin\n  bind *:8080\n  stick-table type ip size 100k expire 1m store http_req_rate(1m)\n"
    "  http-request track-sc0 src\n  http-request deny deny_status 429 if { sc_http_req_rate(0) gt 1400 }\n"
    "  default_backend quillfin\nbackend quillfin\n  server s1 quillfin:8080\n"
)
SETTINGS = "from datetime import timedelta\nMAX_WAIT = timedelta(seconds=150)\nSERVICE = 'quillfin'\n"
UNIT = "[Container]\nContainerName=quillfin\nImage=quillfin:1.2.0\nPublishPort=8080:8080\n[Service]\nMemoryMax=4096M\n"
KRAKEND = (
    '{\n  "version": 3,\n  "endpoints": [{"endpoint": "/v1/x", "extra_config": {"qos/ratelimit/router": {\n'
    '    "client_max_rate": 450,\n    "every": "1m"}},\n'
    '    "backend": [{"host": ["http://quillfin:8080"], "url_pattern": "/v1/x"}]}]\n}\n'
)
ROUTES = 'fun routes() {\n  post("/v2/quotes") {\n  }\n}\n'
PROGRAM = 'app.MapPost("/v2/quotes", (Quote q) => q);\n'
OPENAPI = (
    "openapi: 3.0.0\ninfo:\n  title: quillfin\n  version: 6.5.0\npaths:\n  /v2/quotes:\n    post:\n      summary: make\n"
    "  /v2/orders:\n    get:\n      summary: list\n"
)
CONFIG = ('service: ostrel\nmaxRequestBodyBytes: 3145728\nRETRY_LIMIT: "3"\nQUILLFIN_URL: http://quillfin:8080\n'
          "batch: 70\ngrace_ms: 90\n")
DEPLOYMENT = (
    "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: ostrel\nspec:\n  template:\n    spec:\n"
    "      containers:\n      - name: ostrel\n        image: ostrel:2.0.0\n"
)
SPEC = ("---\norigin: original\n---\n# Payment API\n\n## Timeouts\n\n"
        "The request timeout is 30 seconds. Clients retry at most 3 times.\n")
PAGE = ("---\norigin: derived\nderived_from: specs/pay.md\n---\n# Payments overview\n\n## Timeouts\n\n"
        "Requests time out after 60 seconds, and clients retry up to 3 times.\n")


class ShapeCase(TempCase):
    def setUp(self):
        super().setUp()
        self.quillfin = self.make_root("repos/quillfin", {
            "deploy/haproxy.cfg": HAPROXY, "quillfin/settings.py": SETTINGS, "deploy/quillfin.container": UNIT,
            "deploy/krakend.json": KRAKEND, "src/routes.kt": ROUTES, "src/Program.cs": PROGRAM,
            "api/openapi.yaml": OPENAPI, "deploy/prod.yaml": "a: 1\n", "specs/pay.md": SPEC, "docs/pay.md": PAGE,
        })
        self.ostrel = self.make_root("repos/ostrel", {"config.yaml": CONFIG, "deploy/prod.yaml": DEPLOYMENT})
        self.assertTrue(pipeline.run(self.state, [self.quillfin, self.ostrel])["ok"])
        self.server = mcp_server.Server(self.state)
        self.server._legacy_ready = True

    def judge(self, value, *places, claim="c") -> dict:
        given = {"claim": claim, "evidence": [{"path": path, "lines": lines} for path, lines in places]}
        if value is not None:
            given["value"] = value
        result = self.server._call_tool(
            {"name": "kb_conclude", "arguments": {"question": "q", "conclusions": [given]}}, "tester")
        return json.loads(result["content"][0]["text"])["conclusions"][0]

    def check(self, cases):
        for support, value, *places in cases:
            with self.subTest(value=value, places=places):
                entry = self.judge(value, *places)
                self.assertEqual(entry["support"], support, entry.get("reasons"))


OK, NO = "supported", "value_not_in_evidence"
HA, PY, UN, KR = (("quillfin/deploy/haproxy.cfg", "5"), ("quillfin/quillfin/settings.py", "2"),
                  ("quillfin/deploy/quillfin.container", "6"), ("quillfin/deploy/krakend.json", "4"))
BODY, RETRY, CALL = ("ostrel/config.yaml", "2"), ("ostrel/config.yaml", "3"), ("ostrel/config.yaml", "4")
BATCH, GRACE = ("ostrel/config.yaml", "5"), ("ostrel/config.yaml", "6")


class ReadLineTests(ShapeCase):
    def test_the_line_as_the_layer_read_it(self):
        self.check((
            (OK, "1400 requests per minute", HA), (OK, "150 s", PY), (OK, "4096 MiB", UN),
            (OK, "450 requests per minute", KR), (OK, "3 MiB", BODY), (OK, "3 retries", RETRY),
            (NO, "1400 requests per second", HA), (NO, "1500 requests per minute", HA), (NO, "150 ms", PY),
            (NO, "4096 MB", ("quillfin/deploy/quillfin.container", "3")), (NO, "450 requests per hour", KR),
            (NO, "4 MiB", BODY), (NO, "4 retries", RETRY),
        ))
        self.assertIn("the layer read line 5", " ".join(self.judge("1400 requests per minute", HA)["reasons"]))

    def test_a_bare_number_that_the_layer_did_not_read(self):
        entry = self.judge("70 requests", BATCH)
        self.assertEqual(entry["support"], OK)
        self.assertIn("unit is not written on the line", " ".join(entry["reasons"]))
        self.check(((NO, "71 requests", BATCH), (NO, "90 s", GRACE)))      # the line's key says milliseconds


class CompoundTests(ShapeCase):
    def test_every_part_must_stand_somewhere(self):
        self.check((
            (OK, "ostrel, quillfin", CALL), (OK, "ostrel 3, quillfin 150 s", RETRY, PY),
            (OK, "150 s staging, 3 retries", PY, RETRY), (OK, "body 3 MiB and memory 4096 MiB", BODY, UN),
            (NO, "ostrel, zanthor", CALL), (NO, "3 retries, 99 s", RETRY, PY),
            (NO, "body 5 MiB, memory 4096 MiB", BODY, UN), (NO, "quillfin 3 retries, ostrel 150 s", RETRY, PY),
        ))
        entry = self.judge("3 retries, 99 s", RETRY, PY)
        self.assertEqual(entry["reasons"][0], "not found on the cited lines: '99 s'")


class EndpointTests(ShapeCase):
    def test_method_and_path(self):
        kt, cs, api_ = ("quillfin/src/routes.kt", "2"), ("quillfin/src/Program.cs", "1"), ("quillfin/api/openapi.yaml", "6-7")
        self.check((
            (OK, "POST /v2/quotes", kt), (OK, "POST /v2/quotes", cs), (OK, "POST /v2/quotes", api_),
            (OK, "GET /v2/orders", ("quillfin/api/openapi.yaml", "9-10")),
            (NO, "DELETE /v2/quotes", kt), (NO, "POST /v2/quote", cs), (NO, "GET /v2/quotes", ("quillfin/api/openapi.yaml", "6-10")),
            (NO, "POST /v2/orders", api_),
        ))


class PathTests(ShapeCase):
    def test_a_path_from_a_folder_above_the_root(self):
        for path in ("repos/quillfin/deploy/haproxy.cfg", "kb/repos/quillfin/deploy/haproxy.cfg", "quillfin/deploy/haproxy.cfg"):
            with self.subTest(path=path):
                self.assertEqual(self.judge("8080", (path, "2"))["support"], OK)
                (item,) = api.check(self.index(), [{"path": path}])["items"]
                self.assertEqual((item["root"], item["path"]), ("quillfin", "deploy/haproxy.cfg"))
        for path in ("repos/quillfin/deploy/none.cfg", "repos/elsewhere/deploy/haproxy.cfg/x"):
            self.assertEqual(self.judge("8080", (path, "2"))["support"], "evidence_not_found")

    def test_a_path_in_two_roots_says_how_to_write_it(self):
        entry = self.judge("1", ("deploy/prod.yaml", "1"))
        self.assertEqual(entry["support"], "evidence_not_found")
        for written in ("write it as", "quillfin/deploy/prod.yaml", "ostrel/deploy/prod.yaml"):
            self.assertIn(written, entry["reasons"][0])
        self.assertEqual(self.judge("1", ("quillfin/deploy/prod.yaml", "1"))["support"], OK)


class BothSidesTests(ShapeCase):
    SOURCE, PAGE = ("quillfin/specs/pay.md", "8"), ("quillfin/docs/pay.md", "9")

    def test_the_source_value_given_beside_the_pages(self):
        self.check((
            (OK, "30 seconds; the page says 60 seconds", self.SOURCE),
            (OK, "30 seconds; the page says 60 seconds", self.SOURCE, self.PAGE),
            (OK, "30 seconds", self.SOURCE, self.PAGE), (OK, "30 s, not 60 s", self.PAGE, self.SOURCE),
            (OK, None, self.SOURCE, self.PAGE),
            ("differs_from_source", "60 seconds", self.PAGE), ("differs_from_source", "60", self.PAGE),
            ("differs_from_source", "60 seconds", self.SOURCE, self.PAGE), ("differs_from_source", None, self.PAGE),
            (NO, "45 seconds; the page says 60 seconds", self.SOURCE),
            (NO, "30 seconds; the page says 75 seconds", self.SOURCE),
        ))


class CliTests(ShapeCase):
    def run_cli(self, *argv) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main([*argv, "--state", str(self.state)])
        return code, out.getvalue() + err.getvalue()

    def test_the_document_as_an_argument_and_from_the_current_folder(self):
        document = json.dumps({"question": "q", "conclusions": [
            {"claim": "c", "value": "8080", "evidence": [{"path": "haproxy.cfg", "lines": "2"}]}]})
        before = os.getcwd()
        os.chdir(self.quillfin / "deploy")
        try:
            code, out = self.run_cli("conclude", document)
            self.assertEqual((code, json.loads(out)["summary"]), (0, {"supported": 1}))
            code, out = self.run_cli("check", "haproxy.cfg:2")
            self.assertEqual(json.loads(out)["items"][0]["path"], "deploy/haproxy.cfg")
        finally:
            os.chdir(before)

    def test_the_error_message_shows_the_shape(self):
        for given in ('{"question": "q"}', '{nonsense'):
            code, out = self.run_cli("conclude", given)
            self.assertEqual(code, 2)
            self.assertIn('\\"conclusions\\": [{\\"claim\\"', out)
