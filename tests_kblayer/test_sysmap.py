"""Tests for kblayer.sysmap on a small estate written straight into the index tables."""

from __future__ import annotations

import json
import re
import unittest

from kblayer import store, sysmap
from tests_kblayer.helpers import TempCase

OPENAPI_YAML = """\
openapi: 3.0.3
info:
  title: Payments API
paths:
  /v1/payments:
    get: {summary: List}
    post:
      summary: Create
  /v1/payments/{id}:
    parameters: []
    get:
      summary: Read
  /v1/refunds:
    post: {}
"""

OPENAPI_JSON = """\
{
  "openapi": "3.0.0",
  "info": {"title": "ledger-core"},
  "paths": {
    "/v1/entries/{entryId}": {
      "get": {"summary": "Read an entry"}
    }
  }
}
"""

COMPOSE = """\
services:
  payments-api:
    image: acme/payments
    environment:
      PAYMENT_TIMEOUT_MS: 30000
      LEDGER_URL: http://ledger-core:8080/v1
      DB_PASSWORD: hunter2
      PARTNER_URL: https://notifier.example.com
    ports:
      - "9000:8000"
    depends_on:
      - ledger_core
  ledger-core:
    image: acme/ledger
    environment:
      - LOG_FORMAT=json
  notifier:
    image: acme/notifier
"""

DEPLOYMENT = """\
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ledger-core
spec:
  template:
    spec:
      containers:
        - name: main
          ports:
            - containerPort: 8080
          envFrom:
            - configMapRef:
                name: ledger-config
          env:
            - name: NOTIFIER_ADDR
              value: notifier.prod.svc.cluster.local:9100
---
apiVersion: v1
kind: Service
metadata:
  name: ledger-core
spec:
  ports:
    - port: 80
      targetPort: 8080
"""

CONFIG_MAP = """\
apiVersion: v1
kind: ConfigMap
metadata:
  name: ledger-config
data:
  LEDGER_MAX_ENTRIES: "500"
  app.env: |
    # defaults
    LEDGER_RETRY_COUNT=3
"""

CODEOWNERS = """\
# owners
* @acme/platform
/services/payments-api/ @acme/payments-team
"""

PYTHON_CODE = '''\
import logging
logger = logging.getLogger(__name__)
# raise ValueError("commented out message")


def refund(refund_id, attempts):
    logger.error("Refund %s rejected: ledger unavailable after %d attempts", refund_id, attempts)
    raise HTTPError(status_code=404, detail=f"PAY-1042: refund {refund_id} "
                    "does not exist")
'''

TYPESCRIPT_CODE = """\
export function post(entry: Entry) {
  if (!entry.id) {
    throw new Error("Entry " + entry.id + " has no booking date");
  }
  console.error(`Entry ${entry.id} could not be stored`);
}
"""

PAYMENTS_DOC = """\
# Payments

The payments-api service calls `POST /v1/refunds` and GET /v1/payments/{paymentId}.
Lists come from /v1/payments, see also DELETE /v1/refunds.
Raise PAYMENT_TIMEOUT_MS when slow; MY_PAYMENT_TIMEOUT_MS and payments-api-v2 differ.
"""

RUNBOOK = """\
# Runbook

When you see "Refund 17 rejected: ledger unavailable after 3 attempts", ask @acme/payments-team.

PAY-1042 means the refund is unknown.
"""

NOTIFIER_DOC = """\
# Alerts

Our notifier is a plain word here, but the notifier service and `notifier` are names.
"""

ESTATE = {
    "services/payments-api/openapi.yaml": ("source", OPENAPI_YAML),
    "services/payments-api/src/refund.py": ("code", PYTHON_CODE),
    "services/ledger-core/openapi.json": ("source", OPENAPI_JSON),
    "services/ledger-core/src/post.ts": ("code", TYPESCRIPT_CODE),
    "services/ledger-core/package.json": (
        "source", '{\n  "name": "@acme/ledger",\n  "dependencies": {\n    "notifier": "1"\n  }\n}\n'),
    "docker-compose.yml": ("source", COMPOSE),
    "k8s/ledger.yaml": ("source", DEPLOYMENT),
    "k8s/config.yaml": ("source", CONFIG_MAP),
    "k8s/broken.yaml": ("source", "a: 1\nb: &anchor 2\n"),
    "CODEOWNERS": ("source", CODEOWNERS),
    "settings.toml": ("source", "x = 1\n"),
    "docs/payments.md": ("doc", PAYMENTS_DOC),
    "docs/runbook.md": ("doc", RUNBOOK),
    "docs/alerts.md": ("doc", NOTIFIER_DOC),
}

TABLES = ("map_node", "map_edge", "map_mention", "map_ambiguous", "sysmap_value", "sysmap_setting")


class SysmapCase(TempCase):
    """Writes items, texts and passages directly, so the scan module is not needed."""

    def setUp(self) -> None:
        super().setUp()
        self.conn = self.index()

    def write_scan(self, roots: dict[str, dict[str, tuple[str, str]]]) -> None:
        conn = self.conn
        scan_id = conn.execute(
            "INSERT INTO scan(started_at, finished_at, tool_version) VALUES ('t', 't', 'test')"
        ).lastrowid
        for label, files in roots.items():
            path = f"D:/estate/{label}"
            conn.execute("INSERT OR IGNORE INTO root(path, label) VALUES (?, ?)", (path, label))
            root_id = conn.execute("SELECT root_id FROM root WHERE path = ?", (path,)).fetchone()[0]
            for rel, (kind, text) in files.items():
                sha = store.put_blob(conn, text.encode("utf-8"))
                conn.execute(
                    "INSERT INTO item(scan_id, root_id, path, state, kind, sha256)"
                    " VALUES (?, ?, ?, 'captured', ?, ?)", (scan_id, root_id, rel, kind, sha))
                self.write_text(sha, text)
        conn.commit()

    def write_text(self, sha: str, text: str) -> None:
        """One passage per paragraph block; blank runs belong to the block before."""
        cursor = self.conn.execute(
            "INSERT OR IGNORE INTO doc_text(sha256, canon_version, text) VALUES (?, 'test', ?)",
            (sha, text))
        if not cursor.rowcount:
            return
        doc_text_id = cursor.lastrowid
        start = 0
        for number, match in enumerate(re.finditer(r".+?(?:\n\n+|\Z)", text, re.DOTALL)):
            body = match.group()
            line = text.count("\n", 0, start) + 1
            self.conn.execute(
                "INSERT INTO passage(doc_text_id, ord, start_char, end_char, start_line, end_line,"
                " kind, body_hash) VALUES (?, ?, ?, ?, ?, ?, 'para', ?)",
                (doc_text_id, number, start, match.end(), line, line + body.count("\n"),
                 store.put_body(self.conn, body)))
            start = match.end()

    def build(self, files: dict[str, tuple[str, str]]) -> dict:
        self.write_scan({"shop": files})
        return sysmap.build(self.conn)

    def edges(self) -> set[tuple]:
        """(source, relation, target, path, line) for every edge."""
        return {tuple(row) for row in self.conn.execute(
            "SELECT a.name, e.relation, b.name, e.path, e.line FROM map_edge e"
            " JOIN map_node a ON a.node_id = e.src JOIN map_node b ON b.node_id = e.dst")}

    def names(self, node_type: str) -> set[str]:
        return {row["name"] for row in self.conn.execute(
            "SELECT name FROM map_node WHERE type = ?", (node_type,))}

    def mentions(self) -> set[tuple[str, str]]:
        """(node name, the exact text its offsets select)."""
        return {(row["name"], row["text"][row["start"]:row["end"]]) for row in self.conn.execute(
            "SELECT n.name, b.text, m.start, m.end FROM map_mention m"
            " JOIN map_node n USING (node_id) JOIN body b USING (body_hash)")}

    def snapshot(self) -> dict[str, list[tuple]]:
        return {table: [tuple(row) for row in self.conn.execute(f"SELECT * FROM {table}")]
                for table in TABLES}

    def lookup(self, term: str, limit: int = 20) -> list[tuple[str, str]]:
        return [(hit["match"], hit["name"]) for hit in sysmap.lookup(self.conn, term, limit)]


class EstateTest(SysmapCase):
    def setUp(self) -> None:
        super().setUp()
        self.result = self.build(ESTATE)

    def test_nodes(self):
        self.assertEqual(
            self.names("service"),
            {"payments-api", "ledger-core", "notifier", "ledger"})
        self.assertEqual(self.names("endpoint"), {
            "GET /v1/payments", "POST /v1/payments", "GET /v1/payments/{id}", "POST /v1/refunds",
            "GET /v1/entries/{entryId}"})
        self.assertEqual(self.names("config_key"), {
            "PAYMENT_TIMEOUT_MS", "LEDGER_URL", "DB_PASSWORD", "PARTNER_URL", "LOG_FORMAT",
            "NOTIFIER_ADDR", "LEDGER_MAX_ENTRIES", "app.env", "LEDGER_RETRY_COUNT"})
        self.assertEqual(self.names("error_string"), {
            "Refund %s rejected: ledger unavailable after %d attempts",
            "PAY-1042: refund {refund_id} does not exist",
            "Entry {} has no booking date", "Entry ${entry.id} could not be stored"})
        self.assertEqual(self.names("port"), {"9000", "8000", "80", "8080"})
        self.assertEqual(self.names("repository"), {"shop"})
        self.assertEqual(self.names("owner"), {"@acme/platform", "@acme/payments-team"})
        self.assertEqual(self.result["nodes"]["service"], 4)

    def test_edges_cite_file_and_line(self):
        spec = "services/payments-api/openapi.yaml"
        compose = "docker-compose.yml"
        expected = {
            ("Payments API", "exposes", "GET /v1/payments", spec, 6),
            ("Payments API", "exposes", "POST /v1/refunds", spec, 14),
            ("ledger-core", "exposes", "GET /v1/entries/{entryId}",
             "services/ledger-core/openapi.json", 6),
            ("payments-api", "configured_by", "PAYMENT_TIMEOUT_MS", compose, 5),
            ("payments-api", "depends_on", "ledger-core", compose, 6),
            ("payments-api", "depends_on", "ledger-core", compose, 12),
            ("payments-api", "publishes_port", "9000", compose, 10),
            ("payments-api", "listens_on", "8000", compose, 10),
            ("ledger-core", "configured_by", "LOG_FORMAT", compose, 16),
            ("ledger-core", "listens_on", "8080", "k8s/ledger.yaml", 11),
            ("ledger-core", "listens_on", "8080", "k8s/ledger.yaml", 26),
            ("ledger-core", "configured_by", "NOTIFIER_ADDR", "k8s/ledger.yaml", 17),
            ("ledger-core", "depends_on", "notifier", "k8s/ledger.yaml", 17),
            ("ledger-core", "configured_by", "LEDGER_MAX_ENTRIES", "k8s/config.yaml", 6),
            ("ledger-core", "configured_by", "LEDGER_RETRY_COUNT", "k8s/config.yaml", 9),
            ("ledger-core", "packaged_as", "ledger", "services/ledger-core/package.json", 2),
            ("ledger-core", "depends_on", "notifier", "services/ledger-core/package.json", 4),
            ("payments-api", "owned_by", "@acme/payments-team", "CODEOWNERS", 3),
            ("ledger-core", "owned_by", "@acme/platform", "CODEOWNERS", 2),
            ("/services/payments-api/", "owned_by", "@acme/payments-team", "CODEOWNERS", 3),
            ("payments-api", "emits", "Refund %s rejected: ledger unavailable after %d attempts",
             "services/payments-api/src/refund.py", 7),
            ("payments-api", "emits", "PAY-1042: refund {refund_id} does not exist",
             "services/payments-api/src/refund.py", 8),
            ("ledger-core", "emits", "Entry {} has no booking date",
             "services/ledger-core/src/post.ts", 3),
        }
        # "Payments API" and "payments-api" are one node, named as first seen: by its folder.
        renamed = {tuple("payments-api" if part == "Payments API" else part for part in edge)
                   for edge in expected}
        self.assertEqual(renamed - self.edges(), set())
        self.assertIn(("payments-api", "lives_in", "shop", spec, 0), self.edges())
        self.assertEqual(self.result["edges"], len(self.edges()))

    def test_external_address_is_no_dependency(self):
        dependencies = {(a, c) for a, relation, c, *_ in self.edges() if relation == "depends_on"}
        self.assertEqual(dependencies, {("payments-api", "ledger-core"), ("ledger-core", "notifier")})

    def test_unparsed_and_unrecognised_files_are_listed(self):
        self.assertEqual(self.result["unparsed"], [
            {"root": "shop", "path": "k8s/broken.yaml", "reason": "line 2: anchor"}])
        self.assertEqual(self.result["unrecognised"], [{"root": "shop", "path": "settings.toml"}])

    def test_values_are_kept_and_secrets_are_not(self):
        rows = {row["name"]: (row["value"], row["redacted"]) for row in self.conn.execute(
            "SELECT n.name, v.value, v.redacted FROM sysmap_value v JOIN map_node n USING (node_id)")}
        self.assertEqual(rows["PAYMENT_TIMEOUT_MS"], ("30000", 0))
        self.assertEqual(rows["LEDGER_RETRY_COUNT"], ("3", 0))
        self.assertEqual(rows["DB_PASSWORD"], ("", 1))

    def test_mentions(self):
        refund = "Refund %s rejected: ledger unavailable after %d attempts"
        self.assertEqual(self.mentions(), {
            ("payments-api", "payments-api"),
            ("POST /v1/refunds", "POST /v1/refunds"),
            ("GET /v1/payments/{id}", "GET /v1/payments/{paymentId}"),
            ("PAYMENT_TIMEOUT_MS", "PAYMENT_TIMEOUT_MS"),
            (refund, "Refund 17 rejected: ledger unavailable after 3 attempts"),
            ("PAY-1042: refund {refund_id} does not exist", "PAY-1042"),
            ("@acme/payments-team", "@acme/payments-team"),
            ("notifier", "notifier"),
        })
        starts = [row["start"] for row in self.conn.execute(
            "SELECT m.start FROM map_mention m JOIN map_node n USING (node_id)"
            " WHERE n.name = 'notifier' ORDER BY m.start")]
        line = NOTIFIER_DOC.split("\n\n")[1]
        self.assertEqual(starts, [line.index("notifier service"), line.index("`notifier`") + 1])
        self.assertEqual(self.result["mentions"], 9)

    def test_ambiguous_names_are_listed_not_attached(self):
        rows = self.conn.execute("SELECT * FROM map_ambiguous ORDER BY name").fetchall()
        self.assertEqual([(row["name"], row["path"], row["line"]) for row in rows], [
            ("/v1/payments", "docs/payments.md", 4),
            ("DELETE /v1/refunds", "docs/payments.md", 4)])
        ids = {row["name"]: row["node_id"] for row in self.conn.execute("SELECT * FROM map_node")}
        self.assertEqual(json.loads(rows[0]["candidates"]),
                         sorted([ids["GET /v1/payments"], ids["POST /v1/payments"]]))
        self.assertEqual(json.loads(rows[1]["candidates"]), [ids["POST /v1/refunds"]])
        self.assertEqual(self.result["ambiguous"], 2)

    def test_lookup_service(self):
        hit = sysmap.lookup(self.conn, "Payments_API")[0]
        self.assertEqual((hit["type"], hit["name"], hit["match"]),
                         ("service", "payments-api", "exact"))
        self.assertEqual(len(hit["bodies"]), 1)
        self.assertIn("payments-api service", store.get_body(self.conn, hit["bodies"][0]))
        cited = {(e["relation"], e["direction"], e["name"], e["path"], e["line"])
                 for e in hit["edges"]}
        self.assertIn(("depends_on", "out", "ledger-core", "docker-compose.yml", 12), cited)
        self.assertEqual(self.lookup("payments")[0], ("prefix", "payments-api"))
        self.assertIn(("contains", "ledger-core"), self.lookup("core"))
        self.assertIn(("contains", "ledger-core"), self.lookup("ledger core timeout"))

    def test_lookup_follows_declared_names(self):
        hits = sysmap.lookup(self.conn, "ledger-core")
        self.assertEqual([(h["name"], h["match"], h.get("via")) for h in hits[:2]],
                         [("ledger-core", "exact", None), ("ledger", "exact", "packaged_as")])

    def test_lookup_endpoint(self):
        by_id = ("exact", "GET /v1/payments/{id}")
        for term in ("/v1/payments/123", "GET /v1/payments/123", "/v1/payments/{paymentId}",
                     "https://shop.example.com/v1/payments/123?full=1"):
            with self.subTest(term):
                self.assertEqual(self.lookup(term)[0], by_id)
        self.assertEqual(self.lookup("POST /v1/payments/123"), [])
        self.assertEqual(self.lookup("/v1/payments"), [
            ("exact", "GET /v1/payments"), ("exact", "POST /v1/payments"),
            ("prefix", "GET /v1/payments/{id}")])
        self.assertEqual(self.lookup("/api/v1/payments/123"), [("contains", by_id[1])])

    def test_lookup_config_key(self):
        hit, = sysmap.lookup(self.conn, "PAYMENT_TIMEOUT_MS")
        self.assertEqual((hit["type"], hit["match"], len(hit["bodies"])), ("config_key", "exact", 1))
        self.assertEqual(self.lookup("PAYMENT_TIME"), [("prefix", "PAYMENT_TIMEOUT_MS")])

    def test_lookup_log_line(self):
        template = "Refund %s rejected: ledger unavailable after %d attempts"
        message = "Refund 8812 rejected: ledger unavailable after 3 attempts"
        hit = sysmap.lookup(self.conn, message)[0]
        self.assertEqual((hit["name"], hit["match"]), (template, "exact"))
        self.assertEqual([(e["name"], e["path"], e["line"]) for e in hit["edges"]],
                         [("payments-api", "services/payments-api/src/refund.py", 7)])
        self.assertIn("Refund 17", store.get_body(self.conn, hit["bodies"][0]))
        line = f"2026-12-22T10:00:00Z ERROR payments-api {message} POST /v1/refunds 503"
        self.assertEqual(self.lookup(line), [
            ("contains", template), ("contains", "payments-api"), ("contains", "ledger"),
            ("contains", "POST /v1/refunds")])
        self.assertEqual(self.lookup("Entry 5 could not be stored"),
                         [("exact", "Entry ${entry.id} could not be stored")])
        self.assertEqual(self.lookup("rejected: ledger unavailable")[0], ("contains", template))

    def test_lookup_file_path(self):
        for term in ("services/payments-api/src/refund.py",
                     "D:\\estate\\shop\\services\\payments-api\\src\\refund.py"):
            with self.subTest(term):
                self.assertEqual(self.lookup(term)[0], ("exact", "payments-api"))
                self.assertIn(("contains", "/services/payments-api/"), self.lookup(term))

    def test_lookup_limits_and_misses(self):
        self.assertEqual(len(self.lookup("/v1/payments", limit=1)), 1)
        for term in ("", "   ", "no-such-thing", "an unrelated sentence"):
            self.assertEqual(self.lookup(term), [])

    def test_build_is_idempotent(self):
        before = self.snapshot()
        self.assertEqual(sysmap.build(self.conn), self.result)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.conn.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_new_scan_replaces_the_map_and_keeps_ids(self):
        before = {row["name"]: row["node_id"] for row in self.conn.execute("SELECT * FROM map_node")}
        files = dict(ESTATE)
        del files["CODEOWNERS"]
        files["docs/payments.md"] = ("doc", "Nothing here.\n")
        self.build(files)
        self.assertEqual(self.names("owner"), set())
        after = {row["name"]: row["node_id"] for row in self.conn.execute("SELECT * FROM map_node")}
        self.assertTrue(after.items() <= before.items())
        self.assertNotIn("payments-api", {name for name, _ in self.mentions()})


class RuleTest(SysmapCase):
    """Single rules that the estate does not exercise."""

    def test_no_scan(self):
        self.assertEqual(sysmap.build(self.conn), {
            "nodes": {}, "edges": 0, "mentions": 0, "ambiguous": 0, "unparsed": [],
            "unrecognised": []})
        self.assertEqual(sysmap.lookup(self.conn, "x"), [])

    def test_root_is_a_service(self):
        self.build({"go.mod": ("source", "module github.com/acme/billing/v2\n\nrequire (\n"
                               "\tgithub.com/acme/other v1.0.0\n)\n"),
                    "main.go": ("code", 'func f() error {\n\treturn fmt.Errorf("invoice %d is '
                                'locked: %w", id, err)\n}\n')})
        self.assertIn(("shop", "lives_in", "shop", "go.mod", 0), self.edges())
        self.assertIn(("shop", "packaged_as", "billing", "go.mod", 1), self.edges())
        self.assertIn(("shop", "emits", "invoice %d is locked: %w", "main.go", 2), self.edges())
        self.assertEqual(self.lookup("D:/estate/shop/main.go")[0], ("exact", "shop"))

    def test_manifest_of_a_repository_of_several_workloads_is_no_service(self):
        """"packhouse" is the module of the whole repository; the units are what runs."""
        workload = ("apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: {0}\nspec:\n  template:\n    spec:\n"
                    "      containers:\n        - name: {0}\n          image: example/{0}:1.4.2\n")
        files = {"go.mod": ("source", "module example.test/packhouse\n"),
                 "cmd/quillfin/main.go": ("code", "package main\n"), "cmd/osmund/main.go": ("code", "package main\n"),
                 "ops/quillfin.yaml": ("source", workload.format("quillfin")),
                 "ops/osmund.yaml": ("source", workload.format("osmund"))}
        self.build(files)
        self.assertEqual(self.names("service"), {"quillfin", "osmund"})
        # A workload of that name shows that the top of the repository runs as well.
        self.build({**files, "ops/packhouse.yaml": ("source", workload.format("packhouse"))})
        self.assertEqual(self.names("service"), {"quillfin", "osmund", "packhouse"})
        # Folders that are not deployed on their own may be parts of one application.
        self.build({name: files[name] for name in files if not name.startswith("ops/")}
                   | {"services/mail/send.go": ("code", "package mail\n"), "services/tax/add.go": ("code", "package tax\n")})
        self.assertIn("packhouse", self.names("service"))

    def test_other_manifests(self):
        pom = ("<project>\n<parent><artifactId>base</artifactId></parent>\n"
               "<artifactId>stock-service</artifactId>\n<dependencies><dependency>\n"
               "<artifactId>price-service</artifactId></dependency></dependencies>\n</project>\n")
        project = ('[build-system]\nname = "no"\n[project]\nname = "price-service"\n'
                   'dependencies = [\n  "stock-service>=1",\n]\n')
        docker = "FROM x\nENV STOCK_LIMIT=5 \\\n    STOCK_MODE=\"slow one\"\n"
        java = ('class A {\n  void f() {\n    throw new IllegalStateException(\n'
                '        String.format("Stock %s is gone", id));\n  }\n}\n')
        self.build({"services/stock/pom.xml": ("source", pom),
                    "services/stock/Dockerfile": ("source", docker),
                    "services/stock/A.java": ("code", java),
                    "services/price/pyproject.toml": ("source", project)})
        self.assertLessEqual({
            ("stock", "packaged_as", "stock-service", "services/stock/pom.xml", 3),
            ("stock", "depends_on", "price-service", "services/stock/pom.xml", 5),
            ("price", "packaged_as", "price-service", "services/price/pyproject.toml", 4),
            ("price", "depends_on", "stock-service", "services/price/pyproject.toml", 6),
            ("stock", "configured_by", "STOCK_LIMIT", "services/stock/Dockerfile", 2),
            ("stock", "configured_by", "STOCK_MODE", "services/stock/Dockerfile", 3),
            ("stock", "emits", "Stock %s is gone", "services/stock/A.java", 4),
        }, self.edges())
        self.assertNotIn("base", self.names("service"))

    def test_swagger_base_path(self):
        self.build({"api.yaml": ("source", "swagger: '2.0'\nbasePath: /v2\ninfo:\n  title: Old API\n"
                                 "paths:\n  /items:\n    get: {}\n")})
        self.assertIn(("Old API", "exposes", "GET /v2/items", "api.yaml", 7), self.edges())

    def test_same_label_in_two_roots(self):
        conn = self.conn
        self.write_scan({"a/web": {"x.yaml": ("source", "a: 1\n")},
                         "b/web": {"x.yaml": ("source", "a: 1\n")}})
        conn.execute("UPDATE root SET label = 'web'")
        self.assertEqual(sysmap.build(conn)["nodes"], {"repository": 2})

    def test_name_shared_by_two_types_is_ambiguous(self):
        compose = ("services:\n  job-queue:\n    image: x\n    environment:\n      job-queue: 1\n")
        result = self.build({"compose.yaml": ("source", compose),
                             "a.md": ("doc", "\n\nUse job-queue here.\n")})
        self.assertEqual((result["mentions"], result["ambiguous"]), (0, 1))
        row = self.conn.execute("SELECT name, path, line FROM map_ambiguous").fetchone()
        self.assertEqual(tuple(row), ("job-queue", "a.md", 3))

    def test_longer_name_wins(self):
        compose = "services:\n  Order API:\n    image: x\n  Order API Gateway:\n    image: x\n"
        self.build({"compose.yaml": ("source", compose),
                    "a.md": ("doc", "The Order API Gateway is up.\n")})
        self.assertEqual(self.mentions(), {("Order API Gateway", "Order API Gateway")})

    def test_plain_word_attaches_only_where_it_stands_alone(self):
        texts = {
            "# orders": 1, "# Runbook: orders": 1, "title: orders": 1, "| orders | 3 |": 1,
            "services/orders/x": 1, "`orders`": 1,
            "we take orders daily": 0, "# Taking orders": 0, "| open orders | 3 |": 0,
            "pre-orders service": 0,
        }
        for text, expected in texts.items():
            with self.subTest(text):
                result = self.build({
                    "compose.yaml": ("source", "services:\n  orders:\n    image: x\n"),
                    "a.md": ("doc", text + "\n")})
                self.assertEqual(result["mentions"], expected)

    def test_codeowners_last_match_wins(self):
        self.build({"services/web-app/a.md": ("doc", "x\n"),
                    "services/api-app/a.md": ("doc", "x\n"),
                    ".github/CODEOWNERS": ("source", "/services/ @one\n*.js @two\n"
                                           "/services/api-app\n/services/web-app/docs/ @three\n")})
        owned = {edge[:3] for edge in self.edges() if edge[0].endswith("-app")}
        self.assertEqual({edge for edge in owned if edge[1] == "owned_by"},
                         {("web-app", "owned_by", "@one")})

    def test_folder_named_like_a_workload_is_the_service(self):
        manifest = ("apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: {0}\nspec:\n  template:\n"
                    "    spec:\n      containers:\n        - image: r.example/quay/{0}:2.0.1\n")
        spec = "openapi: 3.0.0\ninfo:\n  title: {}\n  version: 2.0.1\npaths:\n  /v1/{}:\n    get: {{}}\n"
        self.build({
            "run/osmund.yaml": ("source", manifest.format("osmund")),
            "run/pellgrave-run.yaml": ("source", manifest.format("pellgrave").replace(
                "name: pellgrave", "name: pellgrave-run", 1)),
            "osmund/api.json.yaml": ("source", spec.format("Tides", "tides")),
            "pellgrave/main.go": ("code", "package main\n"),
            "specs/pellgrave.yaml": ("source", spec.format("Fees", "fees")),
            "CODEOWNERS": ("source", "/osmund/ @norvane/ash\n/pellgrave/* @norvane/birch\n")})
        edges = {edge[:3] for edge in self.edges()}
        self.assertLessEqual({
            ("osmund", "holds_spec_of", "Tides"), ("pellgrave", "holds_spec_of", "Fees"),
            ("osmund", "owned_by", "@norvane/ash"), ("pellgrave", "owned_by", "@norvane/birch")}, edges)
        self.assertNotIn("pellgrave-run", self.names("service"))
        self.assertEqual(self.lookup("pellgrave/main.go")[0], ("exact", "pellgrave"))

    def test_catalogue_entry_and_ingress(self):
        entry = ("apiVersion: backstage.io/v1alpha1\nkind: Component\nmetadata:\n  name: osmund\nspec:\n"
                 "  owner: group:default/ash\n  dependsOn:\n    - component:default/pellgrave\n")
        ingress = ("apiVersion: networking.k8s.io/v1\nkind: Ingress\nmetadata:\n  name: door\n  annotations:\n"
                   "    nginx.ingress.kubernetes.io/limit-rps: \"20\"\n"
                   "    nginx.ingress.kubernetes.io/proxy-body-size: 8m\nspec:\n  rules:\n    - http:\n"
                   "        paths:\n          - backend:\n              service:\n                name: osmund\n")
        self.build({"osmund/catalog-info.yaml": ("source", entry), "door.yaml": ("source", ingress),
                    "pellgrave/catalog-info.yaml": ("source", entry.replace("osmund", "pellgrave"))})
        self.assertLessEqual({("osmund", "owned_by", "ash"), ("osmund", "depends_on", "pellgrave")},
                             {edge[:3] for edge in self.edges()})
        settings = {(row["setting"], row["norm"]) for row in self.conn.execute("SELECT * FROM sysmap_setting")}
        self.assertEqual(settings, {("requests_per_second", "20"), ("max_body", str(8 * 1024**2))})

    def test_private_and_public_addresses(self):
        for host, expected in (("pellgrave.quay.internal", True), ("pellgrave.quay.svc.cluster.local", True),
                               ("pellgrave.example.com", False)):
            with self.subTest(host):
                self.build({"compose.yaml": ("source", (
                    "services:\n  osmund:\n    image: x\n    environment:\n"
                    f"      PEER_URL: https://{host}/a\n  pellgrave:\n    image: y\n"))})
                found = ("osmund", "depends_on", "pellgrave") in {edge[:3] for edge in self.edges()}
                self.assertEqual(found, expected)

    def test_message_calls_by_language(self):
        """Which calls count, with the placeholder forms kept as written."""
        cases = {
            "a.py": ("self._logger.warning('disk {} is slow')\ncatalog.error('not a log call')\n",
                     {"disk {} is slow"}),
            "b.py": ("raise ValueError('100%% of %(name)s' % x)\nprint('plain print')\n",
                     {"100%% of %(name)s"}),
            "c.js": ("log.error({ err }, 'after an object');\nthrow new AppError(404, 'no user');\n"
                     "// throw new Error('in a comment')\n", {"after an object", "no user"}),
            "d.java": ('LOG.warn("late by " + ms() + " ms");\n', {"late by {} ms"}),
            "e.go": ("panic(`raw \\n text`)\nslog.Error(\"queue full\", err)\n",
                     {"raw \\n text", "queue full"}),
        }
        for path, (code, expected) in cases.items():
            with self.subTest(path):
                self.build({path: ("code", code)})
                self.assertEqual(self.names("error_string"), expected)

    def test_unreadable_messages_are_reported(self):
        result = self.build({"a.py": ("code", 'raise ValueError("a message" if x else "b")\n')})
        self.assertEqual(result["unparsed"][0]["reason"],
                         "line 1: message literal could not be read to its end")

    def test_malformed_files_do_not_stop_the_build(self):
        result = self.build({
            "pom.xml": ("source", "<!DOCTYPE a [<!ENTITY b 'c'>]><project/>"),
            "x/pom.xml": ("source", "<project>"),
            "pyproject.toml": ("source", "a = \n"),
            "package.json": ("source", "{,}"),
            "odd/package.json": ("source", "[]"),
            "compose.yaml": ("source", "services:\n  a-b: text\n  c-d:\n    ports: text\n"),
            "k.yaml": ("source", "apiVersion: v1\nkind: Deployment\nmetadata: x\nspec: y\n"),
            "o.yaml": ("source", "openapi: 3.0.0\npaths: text\n"),
            "p.json": ("source", '{"openapi": "3.0.0", "info": [], "paths": {"/a": null}}'),
        })
        self.assertEqual({entry["path"] for entry in result["unparsed"]}, {
            "pom.xml", "x/pom.xml", "pyproject.toml", "package.json", "k.yaml", "o.yaml", "p.json"})


if __name__ == "__main__":
    unittest.main()
