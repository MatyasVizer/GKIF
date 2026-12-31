"""The generic reader: facts from files in shapes that no reader knows.

The names (quillfin, marblewick, thornby, osmund, the crews ash, birch and cedar) are invented and
occur in no estate the package was tuned on. Nothing may depend on a particular word.
"""

from __future__ import annotations

import json
import unittest

from kblayer import conformance, generic, pipeline
from tests_kblayer.helpers import TempCase

SERVICES = ("quillfin", "marblewick", "thornby", "osmund")
#: Service folders as they stand in a repository; nothing in them states a fact.
CODE = {f"services/{name}/main.py": "x = 1\n" for name in SERVICES}


class GenericCase(TempCase):
    def scan(self, files: dict[str, str], page: str = "# x\n") -> list[tuple]:
        """(service, kind, value, environment) of the facts without a doubt."""
        roots = [self.make_root("harbour", {**CODE, **files}), self.make_root("handbook", {"page.md": page})]
        summary = pipeline.run(self.state, roots)
        self.assertTrue(summary["ok"], summary)
        self.conn = self.index()
        return self.facts("doubt = ''")

    def facts(self, where: str) -> list[tuple]:
        return sorted(tuple(row) for row in self.conn.execute(
            "SELECT DISTINCT n.name, f.kind, f.value, f.environment FROM sysmap_fact f"
            f" JOIN map_node n ON n.node_id = f.service_id WHERE {where}"))

    def keys(self) -> list[tuple]:
        return sorted(tuple(row) for row in self.conn.execute(
            "SELECT h.name, k.name, v.value FROM sysmap_value v JOIN map_node k ON k.node_id = v.node_id"
            " JOIN map_node h ON h.node_id = v.holder_id"))

    def found(self, display: int = 1) -> list[tuple[int, str, str]]:
        conformance.run(self.conn)
        self.conn.commit()
        rows = self.conn.execute("SELECT detail_json FROM finding WHERE display = ?"
                                 " AND detector LIKE 'conformance.%'", (display,))
        details = [json.loads(row[0]) for row in rows]
        return sorted((d["left_at"]["line"], d["left"]["raw"], d["right"]["raw"]) for d in details)


class ServiceTest(GenericCase):
    """How the service of a value is found."""

    def test_records_of_a_registry(self):
        registry = "".join(f'[[component]]\nid = "{name}"\nguild = "{guild}"\nport = {port}\nuses = [{uses}]\n'
                           for name, guild, port, uses in (
                               ("quillfin", "ash", 7010, '"marblewick", "thornby"'), ("marblewick", "ash", 7020, ""),
                               ("thornby", "birch", 7030, '"postgres"'), ("osmund", "birch", 7040, '"thornby"')))
        self.assertEqual(self.scan({"registry/all.toml": registry}), sorted([
            ("quillfin", "dependency", "marblewick", ""), ("quillfin", "dependency", "thornby", ""),
            ("marblewick", "dependency", "", ""), ("osmund", "dependency", "thornby", ""),
            *((name, "port", port, "") for name, port in zip(SERVICES, ("7010", "7020", "7030", "7040"))),
            ("quillfin", "owner", "ash", ""), ("marblewick", "owner", "ash", ""), ("thornby", "owner", "birch", ""),
            ("osmund", "owner", "birch", "")]))

    def test_names_that_only_a_registry_gives(self):
        files = {"registry/services.yaml": "services:\n  - name: vexley\n    team: ash\n  - name: tarnbrook\n    team: birch\n",
                 "nginx/vexley.conf": "location / {\n  client_max_body_size 3m;\n  proxy_pass http://127.0.0.1:7050;\n}\n"}
        self.assertEqual(self.scan(files), [
            ("tarnbrook", "owner", "birch", ""), ("vexley", "max_body", "3m", ""),
            ("vexley", "owner", "ash", ""), ("vexley", "port", "7050", "")])

    def test_settings_of_one_application_are_no_list_of_services(self):
        """The first keys of ``application.yaml`` belong to a framework or to the application itself."""
        text = "lanternweb:\n  deployment:\n    port: 7010\nquillfin:\n  maxRetries: 3\n"
        for name in ("application.yaml", "application-production.yaml"):
            with self.subTest(name=name):
                self.scan({f"services/quillfin/{name}": text})
                names = {row[0] for row in self.conn.execute("SELECT name FROM map_node WHERE type = 'service'")}
                self.assertEqual(names, set(SERVICES))
        # A file that is named after a list still is one.
        self.scan({"registry/applications.yaml": "lanternweb: {port: 7050}\nquillfin: {port: 7010}\n"})
        self.assertIn(("lanternweb", "port", "7050", ""), self.facts("doubt = ''"))

    def test_mapping_keyed_by_services(self):
        text = ("ports:\n  quillfin: 7010\n  osmund: 7040\nreplicas:\n  thornby: {production: 4, staging: 1}\n"
                "timeouts:\n  marblewick: 1500ms\n")
        self.assertEqual(self.scan({"platform/numbers.yaml": text}), [
            ("marblewick", "timeout", "1500 ms", ""), ("osmund", "port", "7040", ""), ("quillfin", "port", "7010", ""),
            ("thornby", "replicas", "1", "staging"), ("thornby", "replicas", "4", "prod")])

    def test_names_that_carry_their_purpose(self):
        text = ("http:\n  middlewares:\n    - name: quillfin-rate\n      rateLimit: {average: 5, period: 1s}\n"
                "    - name: osmund-body-limit\n      buffering: {maxRequestBodyBytes: 2097152}\n"
                "    - name: quillfin-osmund\n      rateLimit: {average: 9, period: 1s}\n")
        self.assertEqual(self.scan({"edge/rules.yaml": text}), [
            ("osmund", "max_body", "2097152 bytes", ""), ("quillfin", "requests_per_second", "5", "")])

    def test_block_that_sends_requests_to_one_service(self):
        text = ("routes:\n  - path: /q\n    backend: http://quillfin:7010\n    timeout: 4s\n"
                "  - path: /both\n    backend: http://quillfin:7010\n    upstream: http://osmund:7040\n    timeout: 9s\n")
        self.assertEqual(self.scan({"edge/routes.yaml": text}), [("quillfin", "timeout", "4 s", "")])

    def test_record_that_one_service_refers_to(self):
        text = ("rules:\n  - name: gentle-start\n    rate_limit: 30/s\n  - name: for-everyone\n    rate_limit: 9/s\n"
                "routers:\n  - service: thornby\n    use: [gentle-start, for-everyone]\n"
                "  - service: osmund\n    use: [for-everyone]\n")
        self.assertEqual(self.scan({"edge/rules.yaml": text}), [("thornby", "requests_per_second", "30", "")])

    def test_file_and_folder_names(self):
        self.assertEqual(self.scan({
            "hosts/live/osmund.ini": "[server]\nport = 7040\n",
            "settings/thornby/limits.toml": "[http]\nrequest_timeout_ms = 900\n",
            "units/quillfin.service": "[Service]\nExecStart=/opt/q --port 7010 --name x\nMemoryMax=768M\nTimeoutStopSec=9\n",
            "overlays/east/marblewick.yaml": "instances: 5\n"}), [
                ("marblewick", "replicas", "5", "east"), ("osmund", "port", "7040", "prod"),
                ("quillfin", "memory_limit", "768M", ""), ("quillfin", "port", "7010", ""),
                ("thornby", "timeout", "900 ms", "")])

    def test_values_for_a_neighbour_belong_to_nobody(self):
        text = ("clients:\n  osmund: {timeout: 3s, url: 'http://osmund:7040'}\n"
                "upstreams:\n  - name: marblewick\n    retries: 4\ndatabase: {name: quills, port: 5432}\n"
                "cache: {timeout: 1s}\nserver: {timeout: 20s}\n")
        self.assertEqual(self.scan({"services/quillfin/settings/calls.yaml": text}), [
            ("quillfin", "dependency", "marblewick", ""), ("quillfin", "dependency", "osmund", ""),
            ("quillfin", "timeout", "20 s", "")])

    def test_unknown_heading_is_doubtful(self):
        self.assertEqual(self.scan({"settings/thornby.yaml": "nightly_export: {timeout: 90s}\n"}), [])
        self.assertEqual(self.facts("doubt LIKE '%nightly_export%'"), [("thornby", "timeout", "90 s", "")])

    def test_tools_and_tests_say_nothing(self):
        files = {"services/thornby/tests/limits.yaml": "port: 1234\n", "services/thornby/pytest.ini": "[pytest]\ntimeout = 5s\n",
                 "services/thornby/gradle/wrapper/gradle-wrapper.properties": "retries=0\n"}
        self.assertEqual(self.scan(files), [])


class KindTest(GenericCase):
    """What kind of fact a key names, and its value with a unit."""

    def one(self, text: str) -> list[tuple[str, str]]:
        return [(kind, value) for _, kind, value, _ in self.scan({"settings/thornby.yaml": text})]

    def test_units_come_from_the_key_or_beside_it(self):
        text = ("reply_timeout_ms: 2500\nmax_retries: 3\nmemory_mb: 512\nmaxBodySizeKb: 64\n"
                "rate_limit: {requests: 90, window_seconds: 60}\n")
        self.assertEqual(self.one(text), [("max_body", "65536 bytes"), ("memory_limit", "536870912 bytes"),
                                          ("requests_per_minute", "90"), ("retries", "3"), ("timeout", "2500 ms")])

    def test_units_beside_the_value(self):
        self.assertEqual(self.one("timeout: {value: 7, unit: seconds}\nthrottling: {limit: 40, per: hour}\n"),
                         [("requests_per_hour", "40"), ("timeout", "7 s")])

    def test_values_without_a_unit_are_no_values(self):
        self.assertEqual(self.one("timeout: 30\nrate_limit: 100\nmemory: 800\nmax_attempts: 4\n"), [])
        self.assertEqual({row[1] for row in self.facts("doubt <> ''")}, {"memory_limit", "retries"})

    def test_other_things_with_the_same_words(self):
        self.assertEqual(self.one(
            "livenessProbe: {timeout: 1s}\nresources: {requests: {memory: 64Mi}}\ndb_port: 5432\nmetrics: {port: 9090}\n"
            "api_version: 1.2.3\nidle_timeout: 60s\nprogress_deadline: 60s\nburst: 5\nport: '{{ port }}'\nversion: latest\n"), [])

    def test_scaled_services_have_no_fixed_number(self):
        self.assertEqual(self.one("replicas: 3\nautoscaling: {min_replicas: 2, max_replicas: 9}\n"), [])

    def test_periods(self):
        for text, key, beside, wanted in (
                ("900r/m", "RATE", None, ("900", "requests_per_minute")), ("100 per second", "LIMIT", None, ("100", "requests_per_second")),
                ("60rpm", "LIMIT", None, ("60", "requests_per_minute")), ("1_200", "REQUESTS_PER_MINUTE", None, ("1200", "requests_per_minute")),
                ("100", "AVERAGE", 10, ("600", "requests_per_minute")), ("100", "AVERAGE", None, None), ("x", "RATE", 1, None)):
            self.assertEqual(generic._rate(text, key, beside), wanted, text)


class ShapesTest(GenericCase):
    """Whole files as different tools want them."""

    def test_overlays_with_generated_settings(self):
        text = ("resources: [../../base]\nimages:\n  - name: images.example/harbour/quillfin\n    newTag: 4.5.6\n"
                "replicas:\n  - name: quillfin\n    count: 6\nconfigMapGenerator:\n  - name: quillfin-settings\n    literals:\n"
                "      - REPLY_TIMEOUT_SECONDS=8\n      - OSMUND_BASE=http://osmund.harbour:7040\n      - API_TOKEN=abc123def456\n")
        self.assertEqual(self.scan({"deploy/overlays/live/kustomization.yaml": text}), [
            ("quillfin", "dependency", "osmund", "prod"), ("quillfin", "replicas", "6", "prod"),
            ("quillfin", "version", "4.5.6", "prod")])
        self.assertIn(("quillfin", "REPLY_TIMEOUT_SECONDS", "8"), self.keys())
        self.assertNotIn("abc123def456", json.dumps(self.keys()))

    def test_variables_of_an_inventory(self):
        text = ("mar_blewick: {}\nosmund:\n  release: 2.8.1\n  instances: 3\n  memory_max: 256M\n  environment:\n"
                "    HARVEST_READ_TIMEOUT_SECONDS: 35\n    THORNBY_BASE: http://thornby.quay.harbour.example:7030\n"
                "    HOME_PAGE: https://quillfin.example.com\n")
        self.assertEqual(self.scan({"play/group_vars/stage/osmund.yml": text}), [
            ("osmund", "dependency", "thornby", "staging"), ("osmund", "memory_limit", "256M", "staging"),
            ("osmund", "replicas", "3", "staging"), ("osmund", "version", "2.8.1", "staging")])

    def test_job_and_cluster_definitions(self):
        files = {
            "jobs/all.nomad": 'job "thornby" {\n  group "thornby" {\n    count = 4\n    task "main" {\n      env {\n'
                              '        PORT = "7030"\n        OSMUND_ADDR = "http://osmund.service.consul:7040"\n      }\n'
                              '      config { image = "images.example/thornby:1.9.0" }\n'
                              '      resources { memory = 300 }\n    }\n  }\n}\n',
            "infra/prod/marblewick.tf": 'module "x" {\n  name = "marblewick"\n  desired_count = 2\n  container_port = 7020\n'
                                        '  image = "images.example/marblewick:3.1.4"\n  cpu = var.cpu\n}\n'}
        self.assertEqual(self.scan(files), [
            ("marblewick", "port", "7020", "prod"), ("marblewick", "replicas", "2", "prod"),
            ("marblewick", "version", "3.1.4", "prod"), ("thornby", "dependency", "osmund", ""),
            ("thornby", "port", "7030", ""), ("thornby", "replicas", "4", ""), ("thornby", "version", "1.9.0", "")])

    def test_one_proxy_file_for_all(self):
        text = ("limit_req_zone $addr zone=quillfin:10m rate=12r/s;\n"
                "upstream osmund_backend { server osmund:7040; }\n"
                "server {\n  listen 443 ssl;\n  server_name osmund.harbour.example;\n  client_max_body_size 5m;\n"
                "  location / { proxy_pass http://osmund_backend; proxy_read_timeout 45s; }\n}\n"
                "server {\n  server_name harbour.example;\n  client_max_body_size 9m;\n"
                "  location /a { proxy_pass http://quillfin:7010; }\n  location /b { proxy_pass http://thornby:7030; }\n}\n")
        self.assertEqual(self.scan({"edge/site.conf": text}), [
            ("osmund", "max_body", "5m", ""), ("osmund", "timeout", "45 s", ""),
            ("quillfin", "requests_per_second", "12", "")])

    def test_sections_and_sites(self):
        self.assertEqual(self.scan({
            "edge/lb.cfg": "defaults\n  timeout connect 5s\nbackend thornby\n  timeout server 25s\n  server a thornby:7030 check\n",
            "edge/Caddyfile": "osmund.harbour.example {\n  request_body {\n    max_size 10MB\n  }\n  reverse_proxy osmund:7040\n}\n"}), [
                ("osmund", "max_body", "10MB", ""), ("thornby", "timeout", "25 s", "")])

    def test_embedded_files_and_patches(self):
        text = ("apiVersion: v1\nkind: ConfigMap\nmetadata: {name: quillfin-files}\ndata:\n  settings.toml: |\n"
                "    [server]\n    request_timeout = \"11s\"\n")
        patch = ("patches:\n  - target: {kind: Deployment, name: osmund}\n    patch: |-\n"
                 "      - op: replace\n        path: /spec/replicas\n        value: 7\n")
        self.assertEqual(self.scan({"deploy/files.yaml": text, "deploy/envs/qa/kustomization.yaml": patch}), [
            ("osmund", "replicas", "7", "qa"), ("quillfin", "timeout", "11 s", "")])
        self.assertEqual(self.conn.execute("SELECT line FROM sysmap_fact WHERE kind = 'timeout'").fetchone()[0], 7)

    def test_tables_and_pairs(self):
        self.assertEqual(self.scan({
            "registry/services.csv": "service,squad,port\nquillfin,ash,7010\nosmund,ash,7040\nthornby,birch,7030\n",
            "registry/calls.yaml": "calls:\n  - {from: quillfin, to: osmund}\n  - {from: osmund, to: elsewhere}\n",
            "registry/denied.yaml": "forbidden_calls:\n  - {caller: thornby, callee: osmund}\n"}), [
                ("osmund", "owner", "ash", ""), ("osmund", "port", "7040", ""), ("quillfin", "dependency", "osmund", ""),
                ("quillfin", "owner", "ash", ""), ("quillfin", "port", "7010", ""), ("thornby", "owner", "birch", ""),
                ("thornby", "port", "7030", "")])


class OwnerTest(GenericCase):
    def owners(self, files: dict[str, str]) -> list[tuple[str, str]]:
        return [(name, value) for name, kind, value, _ in self.scan(files) if kind == "owner"]

    def test_teams_that_list_their_services(self):
        wanted = [("marblewick", "birch"), ("osmund", "ash"), ("quillfin", "ash")]
        for text in ("teams:\n  ash: [quillfin, osmund]\n  birch: [marblewick]\n",
                     "squads:\n  - name: ash\n    services: [quillfin, osmund]\n  - name: birch\n    services: [marblewick]\n",
                     "guilds:\n  ash:\n    chat: '#ash'\n    owns:\n      - quillfin\n      - osmund\n  birch:\n    owns: [marblewick]\n"):
            with self.subTest(text):
                self.assertEqual(self.owners({"people/who.yaml": text}), wanted)

    def test_one_descriptor_in_each_folder(self):
        files = {f"services/{name}/about.yaml": f"owner:\n  crew: {crew}\n  mail: {crew}@harbour.example\n"
                 for name, crew in zip(SERVICES, ("ash", "ash", "birch", "birch"))}
        self.assertEqual(self.owners(files), [
            ("marblewick", "ash"), ("osmund", "birch"), ("quillfin", "ash"), ("thornby", "birch")])

    def test_words_for_a_group_need_values_that_recur(self):
        files = {"services/quillfin/a.yaml": "group: nightly\n", "services/osmund/a.yaml": "group: hourly\n"}
        self.assertEqual(self.owners(files), [])

    def test_owners_of_files_and_repositories_are_none(self):
        files = {f"services/{name}/a.yaml": "owner: root\nrepository: {owner: harbour}\nteam: harbour@example.com\n"
                 for name in SERVICES}
        self.assertEqual(self.owners(files), [])


class JudgingTest(GenericCase):
    """What is shown, and what is only recorded."""

    REGISTRY = "services:\n" + "".join(
        f"  - {{name: {name}, squad: {squad}, calls: [{calls}]}}\n" for name, squad, calls in (
            ("quillfin", "ash", "osmund, thornby"), ("marblewick", "ash", ""), ("thornby", "birch", "osmund"),
            ("osmund", "birch", "")))
    HEAD = "# Who\n\n| Service | Squad | Calls |\n|---|---|---|\n"

    def test_plain_facts_are_shown(self):
        self.scan({"registry/services.yaml": self.REGISTRY}, self.HEAD
                  + "| quillfin | Birch, `#birch` | osmund |\n| thornby | Birch | osmund, marblewick |\n"
                    "| osmund | birch | nobody |\n| marblewick | ash | thornby |\n")
        self.assertEqual(self.found(), [
            (5, "Birch", "ash"), (5, "no thornby", "thornby"), (6, "marblewick", "no marblewick"), (8, "thornby", "no thornby")])
        self.assertEqual(self.found(0), [])

    def test_a_reader_that_says_something_else_hides_the_finding(self):
        files = {"registry/services.yaml": self.REGISTRY,
                 "CODEOWNERS": "/services/quillfin/ @harbour/cedar\n/services/thornby/ @harbour/birch\n/tools/ @harbour/ash\n"}
        self.scan(files, self.HEAD.replace(" Calls |", "").replace("---|---|---|", "---|---|")
                  + "| quillfin | birch |\n| thornby | ash |\n")
        self.assertEqual((self.found(), self.found(2)), ([(6, "ash", "birch")], [(5, "birch", "cedar")]))

    def test_two_kinds_of_evidence_for_calls(self):
        files = {"registry/services.yaml": self.REGISTRY,
                 "deploy/quillfin.yaml": "environment: {OSMUND_URL: 'http://osmund:7040'}\n"}
        page = "# quillfin\n\n- Calls: {}\n"
        self.scan(files, page.format("osmund"))            # only the registry knows of thornby
        self.assertEqual((self.found(), self.found(2)), ([], [(3, "no thornby", "thornby")]))
        self.scan(files, page.format("thornby, marblewick"))
        self.assertEqual(self.found(), [(3, "marblewick", "no marblewick"), (3, "no osmund", "osmund")])

    def test_known_readers_keep_their_calls(self):
        compose = ("services:\n  quillfin:\n    build: .\n    depends_on: [osmund]\n    environment:\n"
                   "      THORNBY_URL: http://thornby:7030\n")
        extra = {"settings/quillfin.yaml": "marblewick_base: http://marblewick.harbour:7020\n"}
        self.scan({"compose.yaml": compose, **extra}, "# quillfin\n\n- Calls: osmund\n")
        self.assertEqual((self.found(), self.found(0)), ([(3, "no thornby", "thornby")], []))
        self.scan({"compose.yaml": compose, **extra}, "# quillfin\n\n- Calls: osmund, thornby\n")
        self.assertEqual((self.found(), self.found(2)), ([], [(3, "no marblewick", "marblewick")]))

    def test_several_values_are_only_recorded(self):
        files = {"a/thornby.yaml": "port: 7030\nmemory_limit: 1G\n", "b/thornby.yaml": "port: 7031\nmemory_limit: 1G\n"}
        self.scan(files, "# thornby\n\n- Port: 7035\n- Memory limit: 2 GiB\n")
        self.assertEqual((self.found(), self.found(2)), ([(4, "2 GiB", "1024 MiB")], [(3, "7035", "7030, 7031")]))

    def test_environments_from_the_structure(self):
        files = {"limits.yaml": "quillfin:\n  production: {timeout: 5s}\n  staging: {timeout: 9s}\n"
                                "thornby: {timeout: 4s}\nosmund: {timeout: 4s}\n"}
        self.scan(files, "| Service | Timeout production | Timeout staging |\n|---|---|---|\n"
                         "| quillfin | 5 s | 5 s |\n| thornby | 4 s | 6 s |\n")
        self.assertEqual(self.found(), [(3, "5 s", "9 s"), (4, "6 s", "4 s")])

    def test_doubtful_facts_are_never_shown(self):
        self.scan({"settings/thornby.yaml": "nightly_export: {timeout: 90s}\nmemory: 512\n"},
                  "# thornby\n\n- Timeout: 10 s\n- Memory limit: 512 MiB\n")
        self.assertEqual((self.found(), self.found(2)), ([], [(3, "10 s", "90 s")]))

    def test_wording_of_a_finding(self):
        self.scan({"registry/services.yaml": self.REGISTRY}, "# quillfin\n\n- Squad: birch\n")
        self.found()
        detail = json.loads(self.conn.execute(
            "SELECT detail_json FROM finding WHERE detector = 'conformance.owner'").fetchone()[0])
        self.assertEqual((detail["found_by"], detail["right"]["label"], detail["right_at"]["line"]),
                         ("generic reader", "squad", 2))


if __name__ == "__main__":
    unittest.main()
