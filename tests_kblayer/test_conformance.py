"""Tests for kblayer.conformance, through the real pipeline on a small estate."""

from __future__ import annotations

import json
import unittest

from kblayer import conformance, pipeline, store, sysmap, verdicts
from tests_kblayer.helpers import TempCase

COMPOSE = """\
services:
  shop-orders:
    image: acme/shop-orders
    ports: ["8100:8100"]
    environment:
      ORD_TIMEOUT_MS: "9000"
      ORD_MAX_RETRIES: "2"
      SHOP_LEDGER_URL: http://shop-ledger:8200
      SHOP_MAIL_URL: http://shop-mail:8300
    deploy:
      replicas: 4
      resources: {limits: {memory: 512M}}
  shop-ledger:
    image: acme/shop-ledger
    ports: ["8200:8200"]
    environment:
      LED_MAX_RETRIES: "0"
      SHOP_MAIL_URL: http://shop-mail:8300
  shop-mail:
    image: acme/shop-mail
    ports: ["8300:8300"]
"""
OPENAPI = """\
openapi: 3.0.3
info:
  title: Shop Orders
x-rate-limit-per-minute: 1500
x-max-request-bytes: 2097152
paths:
  /v1/order-requests:
    post: {}
  /v1/order-requests/{id}:
    get: {}
"""
CODEOWNERS = """\
/services/shop-orders/ @acme/team-red
/services/shop-ledger/ @acme/team-blue
/services/shop-mail/ @acme/team-blue
"""
HEAD = "---\norigin: derived\nderived_from:\n  - repos/shop/CODEOWNERS\n---\n"
ORDERS_WRONG = HEAD + """\
# Order service (shop-orders)

| Item | Value |
|---|---|
| Owner | [team-blue](owners.md) |
| Calls | [shop-ledger](shop-ledger.md) |
| Called by | shop-mail |

Create an order with `POST /v1/order-claims`.
"""
LEDGER_WRONG = HEAD + """\
# Ledger (shop-ledger)

- **Port:** 8250
- **Calls:** shop-mail, shop-orders
- **Must not call:** shop-orders

It retries up to three times when a call fails.
"""
MAIL_RIGHT = HEAD + """\
# Mail (shop-mail)

| Item | Value |
|---|---|
| Owner | team-blue |
| Port | 8300 |
| Must not call | shop-ledger, shop-orders |
| Called by | shop-orders, shop-ledger |

Shop Mail listens on port 8300. It was owned by team-red until May.
"""


class ConformanceCase(TempCase):
    def scan(self, wiki: dict[str, str], **repository: str) -> dict:
        """Run the pipeline on the shop repository and a wiki, then the conformance stage."""
        files = {"docker-compose.yml": COMPOSE, "CODEOWNERS": CODEOWNERS,
                 "services/shop-orders/openapi.yaml": OPENAPI,
                 "services/shop-ledger/README.md": "# x\n", "services/shop-mail/README.md": "# x\n"}
        files.update(repository.get("files", {}))
        roots = [self.make_root("repos/shop", files), self.make_root("wiki", wiki)]
        summary = pipeline.run(self.state, roots)
        self.assertTrue(summary["ok"], summary)
        self.conn = self.index()
        result = conformance.run(self.conn)
        self.conn.commit()
        return result

    def page(self, body: str, title: str = "Order service (shop-orders)", head: str = HEAD) -> dict:
        return self.scan({"page.md": f"{head}# {title}\n\n{body}\n"})

    def findings(self, display: int = 1) -> list[tuple[str, int, str, str]]:
        """(page, line, check, reason text) of this stage's findings."""
        found = []
        for row in self.conn.execute("SELECT * FROM finding WHERE detector LIKE 'conformance.%'"
                                     " AND display = ?", (display,)):
            detail = json.loads(row["detail_json"])
            at = detail["left_at"]
            text = verdicts._reason_text(self.conn, row["type"], detail, False)
            found.append((at["path"], at["line"], detail["check"], text))
        return sorted(found)

    def shown_texts(self) -> list[str]:
        return [text for *_, text in self.findings()]


class WikiTest(ConformanceCase):
    def setUp(self) -> None:
        super().setUp()
        self.result = self.scan({"shop-orders.md": ORDERS_WRONG, "shop-ledger.md": LEDGER_WRONG,
                                 "shop-mail.md": MAIL_RIGHT})

    def test_every_planted_error_is_found_and_nothing_else(self):
        compose = "shop/docker-compose.yml"
        self.assertEqual(self.findings(), [
            ("shop-ledger.md", 8, "port", f"shop-ledger, port: the page says 8250; the source says 8200; {compose}:15, probable source"),
            ("shop-ledger.md", 9, "dependencies", f"shop-ledger, dependencies: the page says shop-orders; the source says no shop-orders; {compose}, probable source"),
            ("shop-ledger.md", 12, "value", f"shop-ledger, retries: the page says 3 retries; the source says no retries; {compose}:17, probable source"),
            ("shop-orders.md", 10, "owner",
             "shop-orders, owner: the page says team-blue; the source says team-red; shop/CODEOWNERS:1, declared source"),
            ("shop-orders.md", 11, "dependencies", f"shop-orders, dependencies: the page says no shop-mail; the source says shop-mail; {compose}:9, probable source"),
            ("shop-orders.md", 14, "endpoint",
             "shop-orders, endpoint: the page says POST /v1/order-claims; the source says POST /v1/order-requests; "
             "shop/services/shop-orders/openapi.yaml:8, probable source"),
        ])
        self.assertEqual((self.result["shown"], self.result["hidden"]), (6, 0))

    def test_verdict_of_the_file_shows_them(self):
        root_id = self.conn.execute("SELECT root_id FROM root WHERE label = 'wiki'").fetchone()[0]
        verdict = verdicts.for_file(self.conn, root_id, "shop-orders.md")
        self.assertEqual(verdict["verdict"], "DIFFERS_FROM_SOURCE")
        self.assertIn("the page says team-blue; the source says team-red", " ".join(r["text"] for r in verdict["reasons"]))
        right = verdicts.for_file(self.conn, root_id, "shop-mail.md")
        self.assertNotEqual(right["verdict"], "DIFFERS_FROM_SOURCE")

    def test_what_was_left_alone_is_counted(self):
        self.assertEqual(self.result["skipped"], {
            "dependencies: another relation (not allowed, or called by)": 4,
            "owner: not about the present state": 1})
        self.assertEqual(self.result["checks"]["port"], {"shown": 1, "hidden": 0, "agree": 2})
        self.assertEqual(self.result["checks"]["owner"]["agree"], 1)
        self.assertEqual(len(self.result["undecided"]), 5)

    def test_both_sides_exist(self):
        for row in self.conn.execute(
                "SELECT * FROM finding WHERE detector LIKE 'conformance.%'"):
            detail = json.loads(row["detail_json"])
            self.assertIsNotNone(store.get_body(self.conn, row["right_hash"]))
            left = detail["left"]
            body = store.get_body(self.conn, row["left_hash"])
            self.assertTrue(body[left["start"]:left["end"]].strip())
            self.assertIn(detail["attributed_by"], ("title", "sentence", "table row"))

    def test_idempotent_and_keeps_other_findings(self):
        def snapshot():
            return [tuple(row) for row in self.conn.execute("SELECT * FROM finding ORDER BY 1")]

        self.conn.execute(
            "INSERT INTO finding SELECT 'other', type, left_hash, right_hash, detail_json,"
            " 'someone.else', 0, scan_id FROM finding LIMIT 1")
        before = snapshot()
        self.assertEqual(conformance.run(self.conn), self.result)
        self.assertEqual(snapshot(), before)


class AttributionTest(ConformanceCase):
    def test_table_with_a_service_column(self):
        self.scan({"a.md": "# Ports\n\n| Team | Services | Port |\n|---|---|---|\n"
                           "| team-red | shop-orders, shop-mail | 1 |\n"
                           "| team-blue | shop-ledger | 9999 |\n"})
        self.assertEqual(["; ".join(text.split("; ")[:2]) for text in self.shown_texts()],
                         ["owner: the page says 'team-red for shop-mail'; the source says team-blue",
                          "shop-ledger, port: the page says 9999; the source says 8200"])

    def test_not_attributed(self):
        for title, body in (
            ("Operations", "| Port | 9999 |\n|---|---|\n| Port | 9999 |"),
            ("Operations", "shop-orders and shop-mail are served on port 9999."),
            ("Order service (shop-orders)", "shop-mail is served on port 9999."),
            ("shop-orders and shop-mail", "- **Port:** 9999"),
            ("Neighbours of shop-orders",
             "| Service | Timeout | Retries |\n|---|---|---|\n| shop-ledger | 3 s | 5 |"),
        ):
            with self.subTest(body):
                result = self.page(body, title)
                self.assertEqual((result["shown"], result["hidden"]), (0, 0))
                self.assertTrue(result["skipped"])

    def test_sentence_and_address(self):
        self.page("shop-ledger is served on port 9999. See http://shop-mail:9998/x.", "Operations")
        self.assertEqual(["; ".join(text.split("; ")[:2]) for text in self.shown_texts()],
                         ["shop-ledger, port: the page says 9999; the source says 8200",
                          "shop-mail, port: the page says 9998; the source says 8300"])

    def test_same_text_on_pages_of_two_services(self):
        table = "| Item | Value |\n|---|---|\n| Owner | team-blue |\n"
        self.scan({"a.md": f"# shop-orders\n\n{table}", "b.md": f"# shop-ledger\n\n{table}"})
        self.assertEqual(self.findings(), [])
        self.assertEqual(len(self.findings(display=0)), 1)

    def test_plain_word_service_needs_a_clear_name(self):
        compose = "services:\n  payments:\n    image: x\n    ports: ['8000:8000']\n"
        files = {"docker-compose.yml": compose}
        for title, expected in (("payments", 1), ("Payments service", 1), ("Taking payments", 0)):
            with self.subTest(title):
                self.scan({"a.md": f"# {title}\n\n- **Port:** 9999\n"}, files=files)
                self.assertEqual(len(self.findings()), expected)


class WordingTest(ConformanceCase):
    """Statements on the page of shop-orders: 9000 ms, 2 retries, 4 replicas, 512 MiB."""

    AGREE = (
        "- **Owner:** Team Red", "- **Owner:** `@acme/team-red`", "- **Port:** `8100`",
        "- **Calls:** shop-ledger and shop-mail", "- **Timeout:** 9 seconds",
        "- **Retries:** 2", "- **Replicas:** 4", "- **Memory:** 512 MiB", "- **Memory limit:** 0.5 GiB",
        "It retries up to two times.", "It allows 1,500 requests per minute.",
        "- **Largest body:** 2 MiB", "Use `GET /v1/order-requests/{number}`.",
        "- **ORD_TIMEOUT_MS:** 9000", "It calls shop-ledger to book.",
    )
    DIFFER = {
        "- **Timeout:** 5 s": "shop-orders, timeout: the page says 5 s; the source says 9000 ms",
        "- **Retries:** none": "shop-orders, retries: the page says no retries; the source says 2 retries",
        "The service does not retry.": "shop-orders, retries: the page says no retries; the source says 2 retries",
        "It runs with three replicas.": "shop-orders, replicas: the page says 3 replicas; the source says 4 replicas",
        "- **Memory:** 1 GiB": "shop-orders, memory: the page says 1 GiB; the source says 512 MiB",
        "It allows 900 requests per minute.": "shop-orders, requests_per_minute: the page says 900 requests per minute; the source says 1500 requests per minute",
        "- **ORD_TIMEOUT_MS:** 100": "shop-orders, ORD_TIMEOUT_MS: the page says 100 ms; the source says 9000 ms",
        "Maintained by Team Blue.": "shop-orders, owner: the page says 'Team Blue'; the source says team-red",
        "Use `GET /v1/order-requests/{id}/status`.":
            "shop-orders, endpoint: the page says GET /v1/order-requests/{id}/status; the source says GET /v1/order-requests/{id}",
    }
    SILENT = (
        "- **Contact:** #team-orders", "- **Owner:** the team lead", "- **Owner:** Jane Doe",
        "It retried three times.", "It should retry 5 times.", "It does not retry failed writes.",
        "It will be owned by team-blue.", "It waits on a timeout of 3 s was measured.",
        "It connects to the database on port 5432.", "It must not call shop-orders.",
        "Nobody calls shop-orders.", "- **Timeout:** short", "- **Default port:** 1",
        "- **Calls:** outside carriers",
    )

    def test_agreement(self):
        for body in self.AGREE:
            with self.subTest(body):
                result = self.page(body)
                self.assertEqual((result["shown"], result["hidden"]), (0, 0))
                self.assertEqual(sum(c["agree"] for c in result["checks"].values()), 1)

    def test_a_decimal_symbol_for_a_binary_unit_is_recorded_and_not_shown(self):
        for body, shown, hidden in (("- **Memory:** 512 MB", 0, 1), ("- **Memory:** 512MB", 0, 1),
                                    ("- **Memory:** 640 MB", 1, 0), ("- **Memory:** 512 GB", 1, 0)):
            with self.subTest(body):
                result = self.page(body)
                self.assertEqual((result["shown"], result["hidden"]), (shown, hidden))

    def test_difference(self):
        for body, expected in self.DIFFER.items():
            with self.subTest(body):
                self.page(body)
                self.assertEqual(["; ".join(t.split("; ")[:2]) for t in self.shown_texts()], [expected])

    def test_silent(self):
        for body in self.SILENT:
            with self.subTest(body):
                result = self.page(body)
                self.assertEqual((result["shown"], result["hidden"]), (0, 0))

    def test_hidden_with_a_reason(self):
        for body, reason in (
            ("Use `GET /v1/health`.", "not in any captured specification"),
            ("Use `POST /v1/refunds`.", "the differing path segments are unrelated words"),
            ("Use `POST /v1/order-claims` or `POST /v1/order-requests`.",
             "the document states the specified endpoint as well"),
        ):
            with self.subTest(body):
                self.page(body)
                self.assertEqual(self.findings(), [])
                detail, = self.conn.execute("SELECT detail_json FROM finding WHERE detector"
                                            " = 'conformance.endpoint'").fetchone()
                self.assertEqual(json.loads(detail)["hidden_because"], reason)

    def test_incident_reports_are_skipped(self):
        result = self.page("## Incident of 3 May\n\n- **Port:** 9999")
        self.assertEqual(result["shown"], 0)
        self.assertEqual(result["skipped"], {"passages about the past or a decision": 1})

    def test_declared_original_is_contested(self):
        self.page("- **Port:** 9999", head="---\norigin: original\n---\n")
        self.assertEqual(self.shown_texts(),
                         ["shop-orders, port: 9999 here; 8100 in shop/docker-compose.yml:4; both are originals"])
        kinds = {row[0] for row in self.conn.execute(
            "SELECT type FROM finding WHERE detector LIKE 'conformance.%'")}
        self.assertEqual(kinds, {"contested"})

    def test_catch_all_owner_is_hidden(self):
        self.scan({"a.md": "# shop-orders\n\n- **Owner:** team-blue\n"},
                  files={"CODEOWNERS": "* @acme/platform\n"})
        self.assertEqual((self.findings(), len(self.findings(display=0))), ([], 1))


class EnvironmentTest(ConformanceCase):
    FILES = {
        "docker-compose.yml": "services: {}\n",
        "deploy/production/compose.yaml":
            "services:\n  shop-orders:\n    image: x\n    environment:\n      ORD_TIMEOUT_MS: 9000\n",
        "deploy/staging/compose.yaml":
            "services:\n  shop-orders:\n    image: x\n    environment:\n      ORD_TIMEOUT_MS: 20000\n",
    }

    def check(self, body: str) -> tuple[list[str], int]:
        self.scan({"a.md": f"# Timeouts\n\n{body}\n"}, files=self.FILES)
        return ["; ".join(t.split("; ")[:2]) for t in self.shown_texts()], len(self.findings(display=0))

    def test_columns_name_the_environment(self):
        table = ("| Service | Production | Staging | Setting |\n|---|---|---|---|\n"
                 "| shop-orders | {} | {} | `ORD_TIMEOUT_MS` |")
        self.assertEqual(self.check(table.format("9 s", "20 s")), ([], 0))
        self.assertEqual(self.check(table.format("20 s", "20 s")), (["shop-orders, production: the page says 20 s; the source says 9000 ms"], 0))

    def test_other_environment_is_scope(self):
        table = "| Service | QA timeout |\n|---|---|\n| shop-orders | 1 s |"
        self.assertEqual(self.check(table), ([], 0))

    def test_no_environment_matches_any_value(self):
        table = "| Service | Timeout |\n|---|---|\n| shop-orders | {} |"
        self.assertEqual(self.check(table.format("20 s")), ([], 0))
        self.assertEqual(self.check(table.format("1 s")), ([], 1))


class SettingsTest(ConformanceCase):
    """The settings that ``sysmap`` records for this module."""

    def test_settings_and_their_units(self):
        manifest = ("apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: shop-search\nspec:\n"
                    "  replicas: 3\n  template:\n    spec:\n      containers:\n        - name: a\n"
                    "          resources:\n            limits:\n              memory: 512M\n")
        self.scan({"a.md": "# A\n"}, files={"k8s/search.yaml": manifest})
        rows = {(row["name"], row["setting"]): (row["norm"], row["path"], row["line"])
                for row in self.conn.execute(
                    "SELECT * FROM sysmap_setting JOIN map_node ON node_id = service_id")}
        spec = "services/shop-orders/openapi.yaml"
        self.assertEqual(rows, {
            ("shop-search", "replicas"): ("3", "k8s/search.yaml", 6),
            ("shop-search", "memory_limit"): ("512000000", "k8s/search.yaml", 13),
            ("shop-orders", "replicas"): ("4", "docker-compose.yml", 11),
            ("shop-orders", "memory_limit"): (str(512 * 1024**2), "docker-compose.yml", 12),
            ("shop-orders", "requests_per_minute"): ("1500", spec, 4),
            ("shop-orders", "max_body"): ("2097152", spec, 5),
        })

    def test_no_scan_and_no_services(self):
        conn = self.index()
        self.assertEqual(conformance.run(conn)["shown"], 0)
        sysmap.build(conn)
        self.assertEqual(conformance.run(conn)["scan_id"], None)


if __name__ == "__main__":
    unittest.main()
