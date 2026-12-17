"""HTTP and review integration checks; all claims are hand-authored fixtures.

These tests exercise local request boundaries and the real governance backend.
They do not measure model quality or establish reviewer authentication.
"""
import http.client
import json
import tempfile
import threading
import unittest
from contextlib import closing
from pathlib import Path

from gkif.governance import Governance
from gkif.index import build
from gkif.workbench import create_workbench_server


class NoModel:
    def __init__(self, **_):
        pass

    def doctor(self):
        return {"ok": False, "service_available": False, "models": [],
                "error": {"message": "Test fixture: no inference service"}}


class WorkbenchHTTPTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.kb, self.state = root / "kb", root / "state"
        self.kb.mkdir()
        (self.kb / "source.md").write_text(
            "# Fictional workshop\n\n"
            "The feed pump P-7 requires inspection J-11 before its next start.\n",
            encoding="utf-8",
        )
        build(self.kb, self.state)
        self.server = create_workbench_server(self.state, self.kb, port=0, model_factory=NoModel)
        self.thread = threading.Thread(target=self.server.serve_forever,
                                       kwargs={"poll_interval": .02}, daemon=True)
        self.thread.start()
        self.origin = "http://127.0.0.1:" + str(self.server.server_port)
        with closing(Governance(self.state)) as governance:
            profile = governance.profile()
        self.snapshot = profile["snapshot"]
        self.passage = next(p for p in profile["passages"] if "P-7" in p["body"])

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)
        self.tmp.cleanup()

    def request(self, path, body=None, *, auth=True, origin=True, headers=None, raw=None):
        method = "POST" if body is not None or raw is not None else "GET"
        request_headers = {}
        if auth:
            request_headers["X-GKIF-Token"] = self.server.launch_token
        if method == "POST":
            request_headers["Content-Type"] = "application/json"
            if origin:
                request_headers["Origin"] = self.origin
        request_headers.update(headers or {})
        data = raw if raw is not None else json.dumps(body).encode() if body is not None else None
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        try:
            connection.request(method, path, body=data, headers=request_headers)
            response = connection.getresponse()
            payload = response.read()
            try:
                value = json.loads(payload)
            except ValueError:
                value = payload.decode()
            return response.status, dict(response.headers), value
        finally:
            connection.close()

    def test_browser_origin_and_token_boundary(self):
        status, headers, shell = self.request("/", auth=False)
        self.assertEqual(status, 200)
        self.assertIn("script-src 'self'", headers["Content-Security-Policy"])
        self.assertIn('src="/studio03.js"', shell)
        self.assertNotIn("https://", shell)
        self.assertEqual(self.request("/api/status", auth=False)[0], 403)
        self.assertEqual(self.request("/api/status", headers={"Host": "example.invalid"})[0], 403)
        self.assertEqual(self.request("/api/status", headers={"Origin": "https://example.invalid"})[0], 403)
        self.assertEqual(self.request("/api/status", headers={"Sec-Fetch-Site": "cross-site"})[0], 403)
        self.assertEqual(self.request("/api/reindex", {}, origin=False)[0], 403)
        self.assertEqual(self.request("/api/reindex", {}, headers={"Origin": "null"})[0], 403)
        self.assertEqual(self.request("/api/status")[0], 200)

    def test_fixed_mount_and_bounded_json(self):
        self.assertEqual(self.request("/api/reindex", {"kb": "/other/directory"})[0], 400)
        self.assertEqual(self.request("/api/status?x=1&x=2")[0], 400)
        self.assertEqual(self.request("/api/reindex", raw=b'{"x":1,"x":2}')[0], 400)
        self.assertEqual(self.request("/api/reindex", raw=b'{"value":NaN}')[0], 400)
        self.assertEqual(self.request("/api/reindex", {}, headers={"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.request("/api/reindex", raw=b"{}", headers={"Content-Length": "1048577"})[0], 400)
        self.assertEqual(self.request("/api/unknown")[0], 404)
        self.assertEqual((self.kb / "source.md").read_text(encoding="utf-8").count("P-7"), 1)

    def test_real_review_publish_and_investigation_via_http(self):
        schema = {
            "name": "Workshop illustration",
            "kinds": [{"id": "asset", "definition": "A physical workshop asset"},
                      {"id": "inspection", "definition": "An inspection requirement"}],
            "predicates": [{"id": "REQUIRES_INSPECTION", "domain": "asset", "range": "inspection",
                            "definition": "The source explicitly requires this inspection for this asset",
                            "required_qualifiers": []}],
            "contracts": [{"id": "inspection_plan", "description": "Review the recorded inspection requirement",
                           "seed_kind": "asset", "routes": [{"id": "requirements",
                              "predicates": ["REQUIRES_INSPECTION"], "cardinality": "all_observed"}]}],
        }
        code, _, staged = self.request("/api/schema", {"payload": schema, "snapshot": self.snapshot})
        self.assertEqual(code, 200, staged)
        sid = staged["id"]
        passage_id = self.passage["id"]
        output = {
            "mentions": [{"id": "a", "kind": "asset", "passage_id": passage_id, "quote": "P-7"},
                         {"id": "b", "kind": "inspection", "passage_id": passage_id, "quote": "J-11"}],
            "claims": [{"subject": "a", "predicate": "REQUIRES_INSPECTION", "object": "b",
                        "evidence": [{"passage_id": passage_id,
                                      "quote": "The feed pump P-7 requires inspection J-11 before its next start."}],
                        "polarity": "positive", "modality": "asserted", "qualifiers": []}],
            "abstentions": [], "schema_gaps": [],
        }
        code, _, captured = self.request("/api/extraction", {
            "schema_id": sid, "snapshot": self.snapshot, "payload": output, "passage_ids": [passage_id],
        })
        self.assertEqual(code, 200, captured)
        cid = captured["candidate_ids"][0]
        decision = {"id": cid, "expected_revision": 0, "reviewer": "test-not-authenticated",
                    "decision": "accept", "reason": "Hand-authored fixture review",
                    "subject_id": "workshop:asset:p7", "object_id": "workshop:inspection:j11"}
        self.assertEqual(self.request("/api/review-candidate", decision)[0], 400)
        code, _, ratified = self.request("/api/review-schema", {
            "id": sid, "expected_revision": 0, "reviewer": "test-not-authenticated",
            "decision": "accept", "reason": "Fixture vocabulary reviewed",
        })
        self.assertEqual(code, 200, ratified)
        code, _, accepted = self.request("/api/review-candidate", decision)
        self.assertEqual(code, 200, accepted)
        self.assertEqual(accepted["status"], "accepted")
        self.assertEqual(self.request("/api/review-candidate", decision)[0], 400)
        code, _, published = self.request("/api/publish", {
            "reviewer": "test-not-authenticated", "expected_snapshot": self.snapshot,
        })
        self.assertEqual(code, 200, published)
        self.assertEqual(published["counts"]["assertions"], 1)
        for layer in ("domain", "evidence", "investigation"):
            self.assertEqual(self.request("/api/graph?layer=" + layer + "&scope=all")[0], 200)
        code, _, run = self.request("/api/investigate", {"contract": "inspection_plan", "seed": "workshop:asset:p7"})
        self.assertEqual(code, 200, run)
        self.assertEqual(run["status"], "REVIEWED_SOURCE_PATHS")
        self.assertTrue(self.request("/api/replay", {"run_id": run["run_id"]})[2]["matches"])
        code, _, withdrawn = self.request("/api/review-candidate", {
            "id": cid, "expected_revision": accepted["revision"], "reviewer": "test-not-authenticated",
            "decision": "withdraw", "reason": "Demonstrate withdrawal preserves history",
        })
        self.assertEqual(code, 200, withdrawn)
        self.assertTrue(withdrawn["withdrawn"])
        self.assertEqual(self.request("/api/investigate", {"contract": "inspection_plan", "seed": "workshop:asset:p7"})[2]["status"], "INCONCLUSIVE")
        code, _, revision = self.request("/api/revise-candidate", {
            "id": cid, "expected_revision": withdrawn["revision"], "reviewer": "test-not-authenticated",
            "reason": "Reconsider identity without inheriting the withdrawn acceptance",
        })
        self.assertEqual(code, 200, revision)
        self.assertNotEqual(revision["id"], cid)
        self.assertEqual(revision["status"], "pending")
        self.assertNotIn("subject_id", revision)
        self.assertEqual(self.request("/api/revise-candidate", {
            "id": cid, "expected_revision": withdrawn["revision"], "reviewer": "test-not-authenticated",
            "reason": "An obsolete view cannot create another revision",
        })[0], 400)
        self.assertTrue(self.request("/api/replay", {"run_id": run["run_id"]})[2]["matches"])
        code, _, retired = self.request("/api/review-schema", {
            "id": sid, "expected_revision": ratified["revision"], "reviewer": "test-not-authenticated",
            "decision": "retire", "reason": "Demonstrate explicit schema retirement",
        })
        self.assertEqual(code, 200, retired)
        self.assertEqual(retired["status"], "retired")


if __name__ == "__main__":
    unittest.main()
