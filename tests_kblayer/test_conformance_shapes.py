"""Statements and manifests in shapes that differ from estate to estate.

The names here (quillfin, marblewick, thornby, the guilds) are invented for these tests and
occur in no estate the package was tuned on. Nothing may depend on a particular word.
"""

from __future__ import annotations

import json
import unittest

from kblayer import conformance, pipeline
from tests_kblayer.helpers import TempCase

CONFIG = """\
apiVersion: v1
kind: ConfigMap
metadata:
  name: {name}-settings
  namespace: harbour-{env}
data:
{data}
"""
DEPLOYMENT = """\
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {name}
  namespace: harbour-{env}
spec:
  replicas: {replicas}
  template:
    metadata:
      labels:
        app.kubernetes.io/name: {name}
        app.kubernetes.io/version: {version}
    spec:
      containers:
        - name: main
          image: images.norvane.example/harbour/{name}:{version}
          envFrom:
            - configMapRef:
                name: {name}-settings
          ports:
            - containerPort: {port}
          resources:
            limits:
              memory: {memory}
"""
SPEC = """\
openapi: 3.1.0
info:
  title: Berth register
  version: 3.4.0
paths:
  /api/v2/berths:
    get: {}
  /api/v2/berths/{berth_id}:
    get: {}
"""
QUILLFIN = {"BERTH_SEARCH_TIMEOUT": "750ms", "RETRY_LIMIT": '"4"', "MAX_BODY_SIZE": "8Mi",
            "RATE_LIMIT_PER_MINUTE": '"600"',
            "MARBLEWICK_ADDR": "http://marblewick.harbour.svc.cluster.local:7020"}


def config(name: str, env: str, **values: str) -> str:
    return CONFIG.format(name=name, env=env, data="\n".join(f"  {k}: {v}" for k, v in values.items()))


def harbour() -> dict[str, str]:
    """A repository with two services in plain folders and one deployment folder for all."""
    quick = {**QUILLFIN, "BERTH_SEARCH_TIMEOUT": "2000ms"}
    common = {"port": 7010, "memory": "384Mi", "version": "3.4.0"}
    return {
        "OWNERS.md": "# x\n",
        ".github/CODEOWNERS": "/quillfin/ @norvane/guild-ash\n/marblewick/* @norvane/guild-birch\n"
                              "/tools/ @norvane/guild-cedar\n",
        "quillfin/pyproject.toml": '[project]\nname = "norvane-quillfin"\nversion = "3.4.0"\n',
        "quillfin/app.py": "x = 1\n",
        "quillfin/openapi.yaml": SPEC,
        "marblewick/app.py": "x = 1\n",
        "deploy/production/quillfin-settings.yaml": config("quillfin", "production", **QUILLFIN),
        "deploy/staging/quillfin-settings.yaml": config("quillfin", "staging", **quick),
        "deploy/production/quillfin.yaml":
            DEPLOYMENT.format(name="quillfin", env="production", replicas=6, **common),
        "deploy/staging/quillfin.yaml":
            DEPLOYMENT.format(name="quillfin", env="staging", replicas=1, **common),
        "deploy/production/marblewick.yaml": DEPLOYMENT.format(
            name="marblewick", env="production", replicas=2, port=7020, memory="1Gi", version="1.8.2"),
    }


class ShapesCase(TempCase):
    def scan(self, page: str, files: dict[str, str] | None = None, path: str = "page.md",
             **more: dict[str, str]) -> dict:
        roots = [self.make_root("harbour", files or harbour()),
                 *(self.make_root(name, content) for name, content in more.items()),
                 self.make_root("handbook", {path: page})]
        summary = pipeline.run(self.state, roots)
        self.assertTrue(summary["ok"], summary)
        self.conn = self.index()
        self.result = conformance.run(self.conn)
        self.conn.commit()
        return self.result

    def found(self, display: int = 1) -> list[tuple[int, str, str]]:
        """(line, stated, in the source) of the findings about the handbook."""
        rows = self.conn.execute("SELECT detail_json FROM finding WHERE display = ?"
                                 " AND detector LIKE 'conformance.%'", (display,))
        details = [json.loads(row[0]) for row in rows]
        return sorted((d["left_at"]["line"], d["left"]["raw"], d["right"]["raw"])
                      for d in details if d["left_at"]["root"] == "handbook")

    def agreed(self) -> int:
        return sum(check["agree"] for check in self.result["checks"].values())


class ServicePageTest(ShapesCase):
    HEAD = "# quillfin: register of berths\n\n| | |\n|---|---|\n"

    def rows(self, *rows: str) -> None:
        self.scan(self.HEAD + "\n".join(rows) + "\n", path="services/quillfin.md")

    def test_right_rows_agree(self):
        self.rows("| Owner | guild-ash |", "| Port | 7010 |", "| Release | 3.4.0 |",
                  "| Time limit (`BERTH_SEARCH_TIMEOUT`) | 750ms production, 2000ms staging |",
                  "| Retries | up to 4 |", "| Largest body | 8 MiB |",
                  "| Rate limit | 600 requests a minute (10 a second, counted over a minute) |",
                  "| Copies | 6 production, 1 staging |", "| Memory limit | 384Mi per copy |")
        self.assertEqual((self.found(), self.found(0)), ([], []))
        self.assertEqual(self.agreed(), 11)

    def test_wrong_rows_differ(self):
        self.rows("| Owner | guild-cedar |", "| Release | 3.3.1 |",
                  "| Time limit | 750ms production, 3000ms staging |", "| Retries | none, on purpose |",
                  "| Largest body | 4 MiB |", "| Rate limit | 300 requests a minute |",
                  "| Copies | 5 production, 1 staging |", "| Memory limit | 256Mi per copy |")
        self.assertEqual(self.found(), [
            (5, "guild-cedar", "guild-ash"), (6, "3.3.1", "3.4.0"), (7, "3000ms", "2000ms"),
            (8, "no retries", "4 retries"), (9, "4 MiB", "8Mi"),
            (10, "300 requests per minute", "600 requests per minute"),
            (11, "5 replicas", "6 replicas"), (12, "256Mi", "384 MiB")])

    def test_not_configured_is_no_value(self):
        self.rows("| Retries | none configured |", "| Rate limit | not set |", "| Copies | not run there |")
        self.assertEqual((self.found(), self.found(0), self.agreed()), ([], [], 0))

    def test_unknown_words_in_a_label_are_respected(self):
        self.rows("| Memory request | 64Mi |", "| Retries of the printer | 9 |", "| API version | 2.0.0 |")
        self.assertEqual((self.found(), self.found(0), self.agreed()), ([], [], 0))

    def test_a_topic_word_in_the_title_is_not_history(self):
        self.scan("# quillfin: archive of berths\n\n- Port: 7011\n")
        self.assertEqual(self.found(), [(3, "7011", "7010")])
        self.scan("# quillfin: incident of 3 March\n\n- Port: 7011\n")
        self.assertEqual(self.found(), [])

    def test_several_labels_on_one_line(self):
        self.scan("# quillfin\n\nGuild: Birch \u00b7 Port: 7011 \u00b7 Release: 3.4.0\n")
        self.assertEqual(self.found(), [(3, "7011", "7010"), (3, "Birch", "guild-ash")])


class OverviewTest(ShapesCase):
    def test_short_owner_names_under_an_unknown_head(self):
        table = ("# Overview\n\n| Program | What | {} | Folder | Port |\n|---|---|---|---|---|\n"
                 "| [quillfin](services/quillfin.md) | Berths | birch | `harbour` | 7010 |\n"
                 "| [marblewick](services/marblewick.md) | Fees | birch | `harbour` | 7020 |\n")
        for head in ("Guild", "People"):        # the shared word of the names, and any other word
            with self.subTest(head):
                self.scan(table.format(head))
                self.assertEqual(self.found(), [(5, "birch", "guild-ash")])
        self.scan(table.format("Reviewers"))
        self.assertEqual(self.found(), [])

    def test_repository_names_are_not_owners(self):
        files = harbour()
        files[".github/CODEOWNERS"] = "/quillfin/ @norvane/harbour\n/marblewick/ @norvane/quay\n"
        self.scan("# Overview\n\n| Service | Where |\n|---|---|\n| quillfin | quay |\n| marblewick | quay |\n",
                  files, quay={"a.md": "# a\n"})
        self.assertEqual(self.found(), [])

    def test_rows_by_owner(self):
        self.scan("# Whom to call\n\n| Guild | Services |\n|---|---|\n| ash | quillfin, marblewick |\n")
        self.assertEqual(self.found(), [(5, "ash for marblewick", "guild-birch")])

    def test_turned_table(self):
        self.scan("# Numbers\n\n| | quillfin | marblewick |\n|---|---|---|\n| Port | 7010 | 7021 |\n"
                  "| Memory limit | 384Mi | 1Gi |\n")
        self.assertEqual(self.found(), [(5, "7021", "7020")])
        self.assertEqual(self.agreed(), 3)

    def test_list_below_a_heading_that_names_the_value(self):
        self.scan("# Numbers\n\n## Ports\n\n- quillfin: 7010\n- marblewick: 7021\n")
        self.assertEqual(self.found(), [(6, "7021", "7020")])

    def test_environment_columns_below_a_heading_about_time(self):
        table = "\n\n| Service | Production | Staging |\n|---|---|---|\n| quillfin | 900ms | 2000ms |\n"
        self.scan("# Limits\n\n## Time limits" + table)
        self.assertEqual(self.found(), [(7, "900ms", "750ms")])
        self.scan("# Limits\n\n## Holidays" + table)
        self.assertEqual(self.found(), [])

    def test_empty_first_cell_continues_the_row_above(self):
        self.scan("# Calls\n\n| Service | Call |\n|---|---|\n| quillfin | `GET /api/v2/berths` |\n"
                  "| | `GET /api/v2/berths/{id}/state` |\n| | `DELETE /api/v2/berths/{id}` |\n")
        self.assertEqual(self.found(), [
            (6, "GET /api/v2/berths/{id}/state", "GET /api/v2/berths/{berth_id}"),
            (7, "DELETE /api/v2/berths/{id}", "no DELETE /api/v2/berths/{id}")])

    def test_denied_endpoint_is_no_statement(self):
        self.scan("# quillfin\n\nThere is no `DELETE /api/v2/berths/{id}`.\n")
        self.assertEqual((self.found(), self.found(0)), ([], []))


class QuantityTest(ShapesCase):
    def shown(self, cell: str) -> list[str]:
        """All shown differences for a rate, those of the comparison stage included."""
        self.scan("---\norigin: derived\nderived_from:\n"
                  "  - harbour/deploy/production/quillfin-settings.yaml\n---\n"
                  f"# quillfin\n\n| Item | Value |\n|---|---|\n| Rate limit | {cell} |\n")
        return [json.loads(row[0])["left"]["raw"] for row in self.conn.execute(
            "SELECT detail_json FROM finding WHERE display = 1 AND type = 'value_differs'")]

    def test_rates_in_different_time_units(self):
        for cell in ("600 requests a minute (10 a second)", "10 requests per second", "36,000 requests per hour",
                     "10/s", "600"):
            with self.subTest(cell):
                self.assertEqual(self.shown(cell), [])
        for cell in ("20 requests per second", "900 requests a minute (15 a second)"):
            with self.subTest(cell):
                self.assertEqual(len(self.shown(cell)), 1)


class RenamedKeyTest(ShapesCase):
    def test_same_value_under_an_old_name(self):
        table = "# Settings\n\n| Service | Setting | Production |\n|---|---|---|\n| quillfin | `{}` | {} |\n"
        self.scan(table.format("BERTH_LOOKUP_TIMEOUT", "750ms"))
        self.assertEqual(self.found(), [(5, "BERTH_LOOKUP_TIMEOUT", "BERTH_SEARCH_TIMEOUT")])
        self.scan(table.format("BERTH_LOOKUP_TIMEOUT", "90s"))      # may be another setting
        self.assertEqual((self.found(), len(self.found(2))), ([], 1))
        self.scan(table.format("CRANE_TIMEOUT", "90s"))             # only the kind of value is the same
        self.assertEqual((self.found(), len(self.found(2))), ([], 1))


CHART = "apiVersion: v2\nname: thornby\nversion: 0.9.0\nappVersion: \"5.1.0\"\n"
VALUES = """\
replicaCount: 3
image:
  repository: images.norvane.example/thornby
  tag: 5.1.0
service:
  port: 80
containerPort: 7030
resources:
  limits:
    memory: 512Mi
livenessProbe:
  timeoutSeconds: 1
env:
  TIDE_FETCH_TIMEOUT: 12s
config:
  rateLimit:
    requestsPerSecond: 5
"""


class OtherManifestsTest(ShapesCase):
    """Helm values, environment files, property files and a Compose entry with its own name."""

    def test_helm_chart_with_an_override(self):
        files = {"go.mod": "module github.com/norvane/thornby\n", "CODEOWNERS": "* @norvane/guild-ash\n",
                 "chart/Chart.yaml": CHART, "chart/values.yaml": VALUES,
                 "chart/values-staging.yaml": "replicaCount: 1\nresources: {}\n"}
        self.scan("# thornby\n\n- Copies: 3 production, 2 staging\n- Memory limit: 640Mi\n- Version: 5.0.9\n"
                  "- Timeout: 10 s\n- Rate limit: 300 requests per minute\n- Port: 7031\n", thornby=files)
        self.assertEqual(self.found(), [
            (3, "2 replicas", "1 replica"), (4, "640Mi", "512 MiB"), (5, "5.0.9", "5.1.0"),
            (6, "10 s", "12s"), (8, "7031", "80, 7030")])

    def test_environment_and_property_files(self):
        files = {"services/thornby/config/production.env": "# x\nTIDE_TIMEOUT=12s\nAPI_TOKEN=abc\nPORT=7030\n",
                 "services/osmund/src/main/resources/application.properties":
                     "server.port=7040\ntide.max-retries=3\n",
                 "services/osmund/a.md": "# a\n"}
        self.scan("# Numbers\n\n| Service | Port | Timeout | Retries |\n|---|---|---|---|\n"
                  "| thornby | 7030 | 10 s | |\n| osmund | 7041 | | 5 |\n", files)
        self.assertEqual(self.found(), [(5, "10 s", "12s"), (6, "5 retries", "3 retries"), (6, "7041", "7040")])
        self.assertEqual(self.conn.execute("SELECT value FROM sysmap_value WHERE redacted").fetchall()[0][0], "")

    def test_compose_entry_named_for_its_role(self):
        files = {"package.json": '{"name": "@norvane/thornby", "version": "5.1.0"}', "CODEOWNERS": "* @norvane/guild-ash\n",
                 "compose.yaml": "services:\n  web:\n    image: images.norvane.example/thornby:5.1.0\n"
                                 "    ports: ['7030:7030']\n    environment:\n"
                                 "      - QUILLFIN_ADDR=http://quillfin.harbour.internal:7010\n"
                                 "  store:\n    image: postgres:16.2\n"}
        self.scan("# thornby\n\n- Port: 7031\n- Calls: marblewick\n- Owner: guild-birch\n", thornby=files)
        self.assertEqual(self.found(), [
            (3, "7031", "7030"), (4, "marblewick", "no marblewick"), (4, "no quillfin", "quillfin"),
            (5, "guild-birch", "guild-ash")])

    def test_owner_names_with_a_shared_ending(self):
        files = harbour()
        files[".github/CODEOWNERS"] = ("/quillfin/ @norvane/tide-squad\n/marblewick/ @norvane/fog-squad\n"
                                       "/tools/ @norvane/dune-squad\n")
        self.scan("# Who\n\n| Service | Squad |\n|---|---|\n| quillfin | Fog |\n| marblewick | fog-squad |\n\n"
                  "The marblewick service is owned by the tide squad.\n", files)
        self.assertEqual(self.found(), [(5, "Fog", "tide-squad"), (8, "tide squad", "fog-squad")])

    def test_catch_all_owner_counts_for_a_repository_of_one_service(self):
        page = "# thornby\n\n- Owner: guild-birch\n"
        owners = {"CODEOWNERS": "* @norvane/guild-ash\n"}
        self.scan(page, thornby={"package.json": '{"name": "thornby"}', **owners})
        self.assertEqual(self.found(), [(3, "guild-birch", "guild-ash")])

    def test_values_that_belong_to_something_else_are_left_alone(self):
        files = {"services/thornby/Chart.yaml": "apiVersion: v2\nname: thornby\nversion: 0.9.0\n",
                 "services/thornby/package.json": '{"name": "thornby", "version": "1.0.0"}',
                 "services/thornby/values.yaml":
                     "env:\n  DB_POOL_TIMEOUT: 3s\n  RATE_LIMIT: 50\nresources:\n  requests:\n    memory: 64Mi\n"
                     "image: {tag: latest}\nautoscaling: {enabled: true}\nreplicaCount: 2\n"}
        self.scan("# thornby\n\n- Timeout: 10 s\n- Rate limit: 80 requests per minute\n- Memory limit: 128Mi\n"
                  "- Version: 4.2.0\n- Replicas: 9\n", files)
        self.assertEqual((self.found(), self.found(0)), ([], []))

    def test_prose(self):
        text = ("# quillfin\n\nBodies may be up to {} in size. The memory limit is {}. It currently runs version {}. "
                "It tries again up to {} times. The time limit is {} in production.\n")
        self.scan(text.format("8 MiB", "384 MiB", "3.4.0", "four", "750 ms"))
        self.assertEqual((self.found(), self.agreed()), ([], 5))
        self.scan(text.format("9 MiB", "512 MiB", "3.5.0", "two", "900 ms"))
        self.assertEqual(len(self.found()), 5)


if __name__ == "__main__":
    unittest.main()
