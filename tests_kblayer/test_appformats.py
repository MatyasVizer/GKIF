"""Application formats: one case that yields facts and one that yields nothing or a doubt, each.

The names (quillfin, marblewick, thornby, osmund) are invented, as in ``test_generic``.
"""

from __future__ import annotations

import unittest

from kblayer import appformats
from tests_kblayer.test_generic import GenericCase


class AppCase(GenericCase):
    def doubted(self) -> list[tuple]:
        return self.facts("doubt <> ''")

    def calls(self) -> list[tuple]:
        return sorted(tuple(row) for row in self.conn.execute(
            "SELECT s.name, t.name, f.witness, f.doubt <> '' FROM sysmap_fact f JOIN map_node s ON s.node_id = f.service_id"
            " JOIN map_node t ON t.node_id = f.target_id WHERE f.kind = 'dependency'"))


class Json5Test(AppCase):
    def test_comments_quotes_and_a_unit(self):
        text = ("// settings\n{\n  server: {port: 7010,},\n  /* c */\n  // milliseconds\n  requestTimeout: 30000,\n"
                "  upstreams: {thornby: 'http://thornby:7030'},\n}\n")
        found = self.scan({"services/quillfin/settings.json5": text})
        self.assertEqual(found, [("quillfin", "dependency", "thornby", ""), ("quillfin", "port", "7010", ""),
                                 ("quillfin", "timeout", "30 s", "")])
        self.assertEqual(self.calls(), [("quillfin", "thornby", "address", 0)])

    def test_no_unit_no_time_limit(self):
        text = '{\n  // how long we wait\n  "requestTimeout": 30000\n}\n'
        self.assertEqual(self.scan({"services/quillfin/settings.jsonc": text}), [])

    def test_broken_text_is_refused(self):
        with self.assertRaises(ValueError):
            appformats.read_json5("{a: 1 b: 2}")


class HoconTest(AppCase):
    def test_blocks_and_dotted_keys(self):
        text = ('include "base.conf"\nquillfin {\n  request-timeout = 10 seconds\n  server.port = 7010\n}\n'
                "thornby.max-body-size = 30M\n")
        self.assertEqual(self.scan({"platform/production.conf": text}), [
            ("quillfin", "port", "7010", "prod"), ("quillfin", "timeout", "10 s", "prod"),
            ("thornby", "max_body", "30M", "prod")])

    def test_an_optional_substitution_may_replace(self):
        text = 'play.server.http.port = 7010\nplay.server.http.port = ${?PORT}\nrequest.timeout = ${limit}\n'
        self.assertEqual(self.scan({"services/quillfin/conf/app.conf": text}), [])
        self.assertEqual(self.doubted(), [("quillfin", "port", "7010", "")])

    def test_server_configuration_is_not_hocon(self):
        self.assertFalse(appformats.is_hocon("server {\n  listen 80;\n}\n"))
        self.assertFalse(appformats.is_hocon('job "a" {\n  timeout = 5s\n}\n'))


class ElixirTest(AppCase):
    def test_application_settings(self):
        text = ("import Config\n\nconfig :quillfin,\n  request_timeout: :timer.seconds(30),\n"
                '  upstreams: %{thornby: "http://thornby:7030"}\n\n'
                'config :quillfin, QuillfinWeb.Endpoint, http: [port: 7010]\n')
        self.assertEqual(self.scan({"services/quillfin/config/prod.exs": text}), [
            ("quillfin", "dependency", "thornby", "prod"), ("quillfin", "port", "7010", "prod"),
            ("quillfin", "timeout", "30 s", "prod")])

    def test_other_applications_and_conditions(self):
        text = ('import Config\nconfig :logger, request_timeout: :timer.seconds(3)\nif System.get_env("A") do\n'
                "  config :quillfin, request_timeout: :timer.seconds(9)\nend\n"
                'config :quillfin, save_timeout: String.to_integer(System.get_env("T", "5")), port: System.get_env("P")\n')
        self.assertEqual(self.scan({"services/quillfin/config/runtime.exs": text}), [])
        self.assertEqual(self.doubted(), [])            # "5" has no unit
        text = 'config :quillfin, port: String.to_integer(System.get_env("PORT") || "7010")\n'
        self.assertEqual(self.scan({"services/quillfin/config/runtime.exs": text}), [])
        self.assertEqual(self.doubted(), [("quillfin", "port", "7010", "")])


class PythonTest(AppCase):
    def test_constants(self):
        text = ("from datetime import timedelta\nREQUEST_TIMEOUT = timedelta(seconds=11)\nMAX_RETRIES: int = 3\n"
                'UPSTREAMS = {"thornby": "http://thornby:7030"}\n')
        self.assertEqual(self.scan({"services/quillfin/settings/production.py": text}), [
            ("quillfin", "dependency", "thornby", "prod"), ("quillfin", "retries", "3", "prod"),
            ("quillfin", "timeout", "11 s", "prod")])
        self.assertIn(("quillfin", "REQUEST_TIMEOUT", "11s"), self.keys())

    def test_defaults_and_computed_values(self):
        text = ('import os\nMAX_RETRIES = int(os.environ.get("RETRIES", "5"))\nSAVE_TIMEOUT = compute()\n'
                "if True:\n    OTHER_TIMEOUT = 4\n")
        self.assertEqual(self.scan({"services/quillfin/settings.py": text}), [])
        self.assertEqual(self.doubted(), [("quillfin", "retries", "5", "")])


class PropertiesTest(AppCase):
    def test_profile_prefixes(self):
        text = "%prod.quillfin.save-timeout=17s\n%staging.quillfin.save-timeout=19s\n"
        self.assertEqual(self.scan({"services/quillfin/application.properties": text}), [
            ("quillfin", "timeout", "17 s", "prod"), ("quillfin", "timeout", "19 s", "staging")])

    def test_a_profile_that_is_no_environment(self):
        text = "%blue.quillfin.save-timeout=17s\n#---\nspring.config.activate.on-profile=green\nsave-timeout=3s\n"
        self.assertEqual(self.scan({"services/quillfin/application.properties": text}), [])


class SectionTest(AppCase):
    def test_upstream_sections(self):
        files = {"services/quillfin/config/production.ini": "[upstreams]\nthornby = http://thornby:7030\n",
                 "services/osmund/config/staging.toml": '[services]\nbilling = "marblewick:7020"\n'}
        self.scan(files)
        self.assertEqual(self.calls(), [("osmund", "marblewick", "address", 0), ("quillfin", "thornby", "address", 0)])

    def test_a_shared_file_and_a_public_address(self):
        files = {"config/production.ini": "[upstreams]\nthornby = http://thornby:7030\n",
                 "services/quillfin/config/a.toml": '[peers]\nthornby = "https://thornby.example.com/"\n'}
        self.scan(files)
        self.assertEqual(self.calls(), [])


class GraphTest(AppCase):
    def test_dot_and_structurizr(self):
        dot = 'digraph services {\n  a [label="quillfin"];\n  a -> "thornby" -> "osmund";\n}\n'
        dsl = ('workspace {\n model {\n  q = softwareSystem "quillfin"\n  m = softwareSystem "marblewick"\n'
               '  m -> q "Calls"\n }\n}\n')
        self.scan({"docs/calls.dot": dot, "docs/model.dsl": dsl})
        self.assertEqual(self.calls(), [("marblewick", "quillfin", "list", 0), ("quillfin", "thornby", "list", 0),
                                        ("thornby", "osmund", "list", 0)])

    def test_other_labels_and_other_graphs(self):
        dot = 'digraph g {\n  quillfin -> thornby [label="owns data of"];\n  quillfin -> osmund [label="calls"];\n}\n'
        dsl = 'model {\n q = softwareSystem "quillfin"\n m = softwareSystem "marblewick"\n q -> m "Sends events to"\n}\n'
        flow = "digraph dataflow {\n  thornby -> osmund;\n}\n"
        self.scan({"docs/a.dot": dot, "docs/b.dsl": dsl, "docs/c.gv": flow})
        self.assertEqual(self.calls(), [("quillfin", "osmund", "address", 0), ("thornby", "osmund", "address", 1)])


class ApiTest(AppCase):
    def endpoints(self) -> list[tuple]:
        return sorted(tuple(row) for row in self.conn.execute(
            "SELECT s.name, f.value FROM sysmap_fact f JOIN map_node s ON s.node_id = f.service_id"
            " WHERE f.kind = 'endpoint'"))

    def test_blueprint_typespec_and_go(self):
        self.scan({
            "services/quillfin/api.apib": "FORMAT: 1A\n## Make [POST /v1/a]\n## Item [/v1/a/{id}]\n### Read [GET]\n",
            "services/osmund/main.tsp": '@route("/v1")\nnamespace Osmund {\n  @route("/b") @get op read(): string;\n}\n',
            "services/thornby/routes.go": 'package main\nfunc f() {\n mux.HandleFunc("POST /v1/x", h)\n'
                                          ' _ = os.Getenv("THORNBY_MODE")\n}\n'})
        self.assertEqual(self.endpoints(), [("osmund", "GET /v1/b"), ("quillfin", "GET /v1/a/{id}"),
                                            ("quillfin", "POST /v1/a"), ("thornby", "POST /v1/x")])
        exposed = self.conn.execute("SELECT COUNT(*) FROM map_edge WHERE relation = 'exposes'").fetchone()[0]
        self.assertEqual(exposed, 4)
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM map_edge e JOIN map_node k ON k.node_id = e.dst"
            " WHERE e.relation = 'configured_by' AND k.name = 'THORNBY_MODE'").fetchone()[0], 1)

    def test_no_service_no_verb_no_method(self):
        self.scan({
            "docs/api.apib": "## Make [POST /v1/a]\n",
            "services/osmund/main.tsp": '@route("/b")\nop read(): string;\n',
            "services/thornby/routes.go": '// mux.HandleFunc("POST /v1/x", h)\nmux.HandleFunc("/v1/y", h)\n'})
        self.assertEqual(self.endpoints(), [])


class ContactTest(AppCase):
    SPEC = "openapi: 3.0.0\ninfo:\n  title: quillfin\n  contact:\n    name: {}\npaths: {{}}\n"

    def test_a_team_as_contact(self):
        self.assertEqual(self.scan({"api/quillfin.yaml": self.SPEC.format("Cedar Team")}),
                         [("quillfin", "owner", "Cedar", "")])

    def test_a_desk_or_a_second_source(self):
        self.assertEqual(self.scan({"api/quillfin.yaml": self.SPEC.format("API Support Team")}), [])
        self.assertEqual(self.doubted(), [("quillfin", "owner", "API Support Team", "")])
        found = self.scan({"api/quillfin.yaml": self.SPEC.format("Cedar Team"),
                           "CODEOWNERS": "/services/quillfin/ @harbour/birch\n"})
        self.assertNotIn(("quillfin", "owner", "Cedar", ""), found)


if __name__ == "__main__":
    unittest.main()
