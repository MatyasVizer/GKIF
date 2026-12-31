"""Readings of assisted readers in the map, the checks, the findings and the reports. All names are invented."""

from __future__ import annotations

import json
import unittest

from kblayer import alerts, api, conformance, coverage, generic, pipeline, readings, sysmap, verify
from tests_kblayer.helpers import TempCase

#: A notation that no reader of the package knows. Unknown words, so nothing is found without a reading.
CARD = "== quillfin ==\nminded by: ash-crew\nears on 7411\npatience ~ 900\nasks marblewick\nweb: put /v2/crates\n"
CARD_PATH = "estate:cards/quillfin.card"


class AssistedCase(TempCase):
    def build(self, files: dict[str, str], pages: dict[str, str]) -> None:
        plain = {f"services/{name}/main.py": "x = 1\n" for name in ("marblewick", "thornby")}
        self.roots_used = [self.make_root("estate", {**plain, **files}), self.make_root("wiki", pages)]
        self.run_scan()

    def run_scan(self) -> dict:
        result = pipeline.run(self.state, self.roots_used)
        self.assertTrue(result["ok"], result)
        self.conn = getattr(self, "conn", None) or self.index()
        return result

    def fact(self, line: int, quote: str, kind: str, value: str, file: str = CARD_PATH, **more) -> dict:
        label, _, path = file.partition(":")
        sha = self.conn.execute("SELECT i.sha256 FROM item i JOIN root r USING (root_id) WHERE r.label = ? AND i.path = ?"
                                " ORDER BY i.scan_id DESC", (label, path)).fetchone()[0]
        return {"file": file, "sha256": sha, "line": line, "quote": quote, "service": "quillfin", "service_at": "path",
                "kind": kind, "value": value, **more}

    def closing(self, file: str = CARD_PATH) -> dict:
        found = self.fact(1, "x", "port", "1", file)
        return {"file": found["file"], "sha256": found["sha256"], "read": True}

    def read(self, *proposals: dict, reader: str = "reader one", accepted: int | None = None) -> None:
        path = self.tmp / "found.jsonl"
        path.write_text("\n".join(map(json.dumps, proposals)), encoding="utf-8")
        result = readings.import_file(self.conn, path, reader)
        self.assertEqual(result["rejected_by_reason"], {})
        self.run_scan()

    def details(self, display: int = 1) -> list[dict]:
        return [json.loads(row[0]) for row in self.conn.execute(
            "SELECT detail_json FROM finding WHERE detector LIKE 'conformance.%' AND display = ?", (display,))]

    def shown(self) -> set[tuple]:
        return {(d["check"], d["left"]["raw"], d["right"]["raw"]) for d in self.details()}


class FactsTest(AssistedCase):
    PAGE = ("# quillfin\n\n- Owner: birch-crew\n- Port: 7400\n- Timeout: 2 s\n- Calls: thornby\n\n"
            "Clients send `PUT /v2/boxes`.\n")

    def test_each_kind_reaches_its_check(self):
        self.build({"cards/quillfin.card": CARD, "cards/thornby.card": "minded by: birch-crew\n"}, {"quillfin.md": self.PAGE})
        self.assertEqual(self.shown(), set())
        self.read(self.fact(2, "minded by: ash-crew", "owner", "ash-crew"),
                  {**self.fact(1, "minded by: birch-crew", "owner", "birch-crew", "estate:cards/thornby.card"),
                   "service": "thornby"}, self.fact(3, "ears on 7411", "port", "7411"),
                  self.fact(4, "patience ~ 900", "timeout", "900", unit="ms"),
                  self.fact(5, "asks marblewick", "dependency", "marblewick"),
                  self.fact(6, "put /v2/crates", "endpoint", "PUT /v2/crates"), self.closing())
        self.assertEqual({(check, here) for check, here, _ in self.shown()},
                         {("owner", "birch-crew"), ("port", "7400"), ("value", "2 s"), ("dependencies", "thornby"),
                          ("dependencies", "no marblewick")})
        for detail in self.details():
            self.assertEqual((detail["found_by"], detail["reader"], detail["basis"]),
                             ("assisted reader", "reader one", "inferred"))
        timeout = next(d for d in self.details() if d["check"] == "value")
        self.assertEqual(timeout["unit_stated_by_reader"], "ms")
        self.assertEqual({row[0] for row in self.conn.execute(
            "SELECT relation FROM map_edge WHERE detector = 'proposed'")},
            {"owned_by", "listens_on", "depends_on", "exposes"})

    def test_a_renamed_lower_case_key_is_found_only_with_readings(self):
        page = "# quillfin\n\nThe wait is 650 ms, set by `crate_lookup_wait_ms`.\n"
        self.build({"cards/quillfin.card": "crate_answer_wait_ms ~ 650\n"}, {"quillfin.md": page})
        self.assertEqual(self.shown(), set())
        self.read(self.fact(1, "crate_answer_wait_ms ~ 650", "setting", "650", key="crate_answer_wait_ms"))
        self.assertEqual(self.shown(), {("config_key", "crate_lookup_wait_ms", "crate_answer_wait_ms")})

    def test_an_owner_written_in_two_lengths_is_one_owner(self):
        files = {"cards/quillfin.card": "minded by: Ash Engineering\n", "cards/quillfin.reg": "crew ash-eng\n",
                 "cards/thornby.reg": "crew birch-eng\n"}
        self.build(files, {"quillfin.md": "# quillfin\n\n- Owner: birch-eng\n", "b.md": "# quillfin\n\n- Owner: ash-eng\n"})
        self.read(self.fact(1, "minded by: Ash Engineering", "owner", "Ash Engineering"),
                  self.fact(1, "crew ash-eng", "owner", "ash-eng", "estate:cards/quillfin.reg"),
                  {**self.fact(1, "crew birch-eng", "owner", "birch-eng", "estate:cards/thornby.reg"), "service": "thornby"})
        self.assertEqual({here for _, here, _ in self.shown()}, {"birch-eng"})

    def test_an_absence_is_hidden_when_the_text_suggests_the_call(self):
        card = "put /v2/crates\ndrop\n  delete /v2/crates\n"
        page = "# quillfin\n\n`DELETE /v2/crates` empties it, `PATCH /v2/crates` changes it.\n"
        self.build({"cards/quillfin.card": card}, {"quillfin.md": page})
        self.read(self.fact(1, "put /v2/crates", "endpoint", "PUT /v2/crates"))
        self.assertEqual(self.shown(), {("endpoint", "PATCH /v2/crates", "no PATCH /v2/crates")})
        hidden = [d["hidden_because"] for d in self.details(0) if d["left"]["raw"].startswith("DELETE")]
        self.assertIn("may have missed", hidden[0])

    def test_a_list_is_complete_only_when_all_of_it_was_read(self):
        card = "calls:\n  - marblewick\n  - thornby\n"
        self.build({"cards/quillfin.card": card}, {"quillfin.md": "# quillfin\n"})
        first = self.fact(2, "- marblewick", "dependency", "marblewick")

        def witnesses() -> set[str]:
            return {row[0] for row in self.conn.execute("SELECT witness FROM sysmap_fact WHERE origin = 'proposed'")}

        self.read(first)
        self.assertEqual(witnesses(), {""})
        self.read(first, self.fact(3, "- thornby", "dependency", "thornby"))
        self.assertEqual(witnesses(), {"list"})


class PageStatementsTest(AssistedCase):
    """What a reader recognised on a page, where the fixed rules recognise nothing."""

    CARDS = {"cards/quillfin.card": CARD + "tries again: 0\n", "cards/thornby.card": "minded by: birch-crew\n"}

    def prepare(self, page: str) -> None:
        self.build(self.CARDS, {"quillfin.md": page})
        self.read(self.fact(2, "minded by: ash-crew", "owner", "ash-crew"), self.fact(3, "ears on 7411", "port", "7411"),
                  self.fact(4, "patience ~ 900", "timeout", "900", unit="ms"),
                  self.fact(5, "asks marblewick", "dependency", "marblewick"),
                  self.fact(7, "tries again: 0", "retries", "0"), reader="source reader")

    def says(self, line: int, quote: str, kind: str, value: str, **more) -> dict:
        return self.fact(line, quote, kind, value, "wiki:quillfin.md", role="page", **more)

    def test_statements_in_free_wording_are_checked(self):
        page = ("# quillfin\n\nIt gives up when 2 seconds have gone by, and has another go up to three times.\n\n"
                "Knock at 7400. Ask Elder about it, whose it is.\n")
        self.prepare(page)
        self.assertEqual(self.shown(), set())
        self.read(self.says(3, "gives up when 2 seconds have gone by", "timeout", "2 seconds"),
                  self.says(3, "another go up to three times", "retries", "three"),
                  self.says(5, "Knock at 7400", "port", "7400"),
                  self.says(5, "Ask Elder about it, whose it is", "owner", "Elder"),
                  self.closing("wiki:quillfin.md"), reader="page reader")
        self.assertEqual({(d["check"], d["left"]["raw"]) for d in self.details()},
                         {("value", "2 s"), ("value", "3 retries"), ("port", "7400"), ("owner", "Elder")})
        for detail in self.details():
            self.assertEqual((detail["recognised_by"], detail["page_reader"], detail["found_by"], detail["reader"]),
                             ("assisted reader", "page reader", "assisted reader", "source reader"))
        port = next(d for d in self.details() if d["check"] == "port")
        self.assertEqual(page_text(page, port), "7400")
        alert = next(a for a in alerts.collect(self.conn)["alerts"] if "7400" in a["reason"])
        self.assertIn("the page was read by 'page reader'", alert["reason"])
        self.assertIn("read by 'source reader'", alert["reason"])
        evidence = api.evidence(self.conn, alert["finding_id"])
        self.assertEqual((evidence["page_reading"]["line"], evidence["page_reading"]["quote"], evidence["reading"]["line"]),
                         (5, '"Knock at 7400"', 3))
        self.assertIn("1 of 1 pages have one", api.status(self.conn)["assisted_reading"])

    def test_the_rules_own_statement_stands(self):
        self.prepare("# quillfin\n\n- Port: 7400\n")
        before = self.details()
        self.assertEqual(len(before), 1)
        self.read(self.says(3, "- Port: 7400", "port", "7400"))
        self.assertEqual(self.details(), before)

    def test_agreement_and_loose_owner_names_give_nothing(self):
        self.prepare("# quillfin\n\nKnock at 7411; the Ash people mind it.\n")
        self.read(self.says(3, "Knock at 7411", "port", "7411"), self.says(3, "the Ash people", "owner", "Ash"))
        self.assertEqual((self.details(), self.details(0)), ([], []))

    def test_a_named_call_is_no_complete_list(self):
        self.prepare("# quillfin\n\n| Who | Whom |\n|---|---|\n| quillfin | thornby |\n")
        self.read(self.says(5, "| quillfin | thornby |", "dependency", "thornby"))
        self.assertEqual(self.shown(), {("dependencies", "thornby", "no thornby")})     # and not "no marblewick"

    def test_a_list_that_the_reader_calls_complete(self):
        sentence = "quillfin calls thornby."
        self.prepare(f"# quillfin\n\n{sentence}\n")
        self.read(self.says(3, sentence, "dependency", "thornby"))
        self.assertNotIn("no marblewick", {here for _, here, _ in self.shown()})
        self.read(self.says(3, sentence, "dependency", "thornby", complete=True))      # read again
        self.assertEqual({(check, here) for check, here, _ in self.shown()},
                         {("dependencies", "thornby"), ("dependencies", "no marblewick")})
        missing = next(d for d in self.details() if d["left"]["raw"] == "no marblewick")
        self.assertTrue(missing["complete_by_reader"])
        reason = next(a["reason"] for a in alerts.collect(self.conn)["alerts"] if "no marblewick" in a["reason"])
        self.assertIn("who takes its list of calls for complete", reason)

    def test_a_service_that_the_list_names_is_not_missing(self):
        sentence = "quillfin calls thornby and, of late, marblewick."
        self.prepare(f"# quillfin\n\n{sentence}\n")
        self.read(self.says(3, sentence, "dependency", "thornby", complete=True))
        self.assertNotIn("no marblewick", {here for _, here, _ in self.shown()})

    def test_a_rule_that_finds_nothing_to_compare_gives_way(self):
        page = "# x\n\n| Service | Retries |\n|---|---|\n| quillfin | `quillfin.tries` = 3 |\n"
        self.prepare(page)
        self.assertEqual(self.shown(), set())
        self.read(self.says(5, "`quillfin.tries` = 3", "retries", "3"))
        self.assertEqual({(check, here) for check, here, _ in self.shown()}, {("value", "3 retries")})

    def test_a_reader_corrects_whose_value_it_is(self):
        page = "# x\n\n| Service | Port | Next to it | |\n|---|---|---|---|\n| quillfin | 7411 | thornby | 7400 |\n"
        self.prepare(page.replace("| |\n|---", "| Port |\n|---"))
        self.assertEqual({here for _, here, _ in self.shown()}, {"7400"})       # taken for quillfin's
        self.read(self.says(5, "| thornby | 7400 |", "port", "7400", service="thornby",
                            service_at={"line": 5, "quote": "| thornby |"}))
        self.assertEqual(self.shown(), set())

    def test_a_value_for_several_services_is_no_contradiction(self):
        page = "# x\n\n| Service | Owner |\n|---|---|\n| quillfin, marblewick | birch-crew |\n"
        self.prepare(page)
        self.read({**self.fact(1, "minded by: birch-crew", "owner", "birch-crew", "estate:cards/thornby.card"), "service": "thornby"})
        before = self.shown()
        self.assertEqual({here for _, here, _ in before}, {"birch-crew for quillfin"})
        self.read(self.says(5, "| quillfin, marblewick | birch-crew |", "owner", "birch-crew", service="marblewick",
                            service_at={"line": 5, "quote": "| quillfin, marblewick |"}))
        self.assertEqual(self.shown(), before)

    def test_how_to_run_it_at_home_says_nothing_of_the_service(self):
        self.prepare("# quillfin\n\n## Running it locally\n\nIt needs nobody else.\n")
        self.read(self.says(5, "It needs nobody else", "dependency", ""))
        self.assertEqual(self.shown(), set())

    def test_tables_side_by_side(self):
        self.prepare("# x\n\n| Service | Port | Service | Port |\n|---|---|---|---|\n| quillfin | 7411 | thornby | 7400 |\n"
                     "| thornby | 7400 | quillfin | 7402 |\n")
        self.assertEqual({here for _, here, _ in self.shown()}, {"7402"})

    def test_nothing_called_is_a_whole_statement(self):
        self.prepare("# quillfin\n\nIt asks nobody for anything.\n")
        self.read(self.says(3, "asks nobody", "dependency", ""))
        self.assertEqual({(check, here) for check, here, _ in self.shown()}, {("dependencies", "no marblewick")})

    def test_nothing_called_is_doubted_when_calls_are_reported_elsewhere(self):
        self.prepare("# quillfin\n\nIt asks nobody for anything.\n\nIt asks thornby.\n")
        self.read(self.says(3, "asks nobody", "dependency", ""), self.says(5, "It asks thornby", "dependency", "thornby"))
        self.assertEqual({here for _, here, _ in self.shown()}, {"thornby"})
        self.assertIn("on other lines", " ".join(d["hidden_because"] for d in self.details(0)))

    def test_a_renamed_key_is_shown_once_on_a_line(self):
        self.build({"cards/quillfin.card": "crate_answer_wait_ms ~ 650\n"},
                   {"quillfin.md": "# quillfin\n\nSet `crate_lookup_wait_ms`: 650 here, 900 there.\n"})
        quote = "`crate_lookup_wait_ms`: 650 here, 900 there"
        self.read(self.fact(1, "crate_answer_wait_ms ~ 650", "setting", "650", key="crate_answer_wait_ms"),
                  *(self.says(3, quote, "setting", value, key="crate_lookup_wait_ms") for value in ("650", "900")))
        self.assertEqual(len([d for d in self.details() if d["check"] == "config_key"]), 1)

    def test_whom_to_wake_is_no_owner(self):
        self.prepare("# x\n\n| Part | Wake |\n|---|---|\n| quillfin | birch-crew |\n")
        self.read(self.says(5, "| quillfin | birch-crew |", "owner", "birch-crew"))
        self.assertEqual(self.shown(), set())

    def test_one_value_is_shown_once(self):
        self.prepare("# quillfin\n\nIt gives up when 2 seconds (`calm_wait_long`) have gone by.\n")
        self.read(self.fact(4, "patience ~ 900", "setting", "900", key="patience"),
                  self.says(3, "2 seconds (`calm_wait_long`)", "timeout", "2 seconds"),
                  self.says(3, "2 seconds (`calm_wait_long`)", "setting", "2", key="calm_wait_long", unit="s"))
        self.assertEqual(len([d for d in self.details() if d["check"] == "value"]), 1)

    def test_words_in_quotation_marks_deny_nothing(self):
        row = '| `DELETE /v2/crates` | The "Not now" button |'
        self.assertFalse(conformance._denies(row, "DELETE", "/v2/crates"))
        self.assertTrue(conformance._denies("| `DELETE /v2/crates` | never offered |", "DELETE", "/v2/crates"))


def page_text(page: str, detail: dict) -> str:
    """What stands where a finding points, in a page whose passages begin at line starts."""
    line = page.split("\n")[detail["left_at"]["line"] - 1]
    return line[detail["left"]["start"]:detail["left"]["end"]]


class KindsOfSettingsTest(AssistedCase):
    def kinds(self, card: str, line: int, quote: str, key: str, value: str) -> set[tuple]:
        self.build({"cards/quillfin.card": card}, {"quillfin.md": "# quillfin\n"})
        self.read(self.fact(line, quote, "setting", value, key=key))
        return {tuple(row) for row in self.conn.execute(
            "SELECT kind, norm FROM sysmap_fact WHERE origin = 'proposed' AND kind <> 'setting'")}

    def test_a_setting_that_plainly_is_a_limit(self):
        self.assertEqual(self.kinds("param memory = '1Gi'\n", 1, "param memory = '1Gi'", "memory", "1Gi"),
                         {("memory_limit", str(1024**3))})

    def test_what_is_reserved_is_no_limit(self):
        self.assertEqual(self.kinds("requests:\n  memory: 1Gi\n", 2, "memory: 1Gi", "memory", "1Gi"), set())


class EstateShapesTest(AssistedCase):
    """Shapes of source files that decide what a finding may say."""

    GATE = {"rules": [
        {"path": "/a", "to": {"host": "http://marblewick.lan:80"}, "limit": {"calls": 90, "each": "1m"}},
        {"path": "/b", "to": {"host": "http://thornby.lan:80"}, "limit": {"calls": 70, "each": "1m"}}]}

    def gate(self, folder: str, page: str) -> None:
        text = json.dumps(self.GATE, indent=1)
        self.build({f"{folder}/rules.json": text}, {"marblewick.md": page})
        lines = text.split("\n")
        file = f"estate:{folder}/rules.json"
        self.read(*({**self.fact(number, line.strip(), "rate", value, file, unit="per minute"), "service": folder}
                    for number, line in enumerate(lines, start=1) for value in ("90", "70") if f'"calls": {value}' in line))

    def test_a_limit_of_a_gateway_belongs_to_the_service_behind_it(self):
        self.gate("gateway", "# marblewick\n\n- Rate limit: 40 requests per minute\n")
        self.assertEqual({(d["left"]["raw"], d["right"]["raw"]) for d in self.details()},
                         {("40 requests per minute", "90 requests per minute")})
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM map_node WHERE type = 'service' AND norm = 'gateway'")
                         .fetchone()[0], 0)

    def test_an_address_in_the_settings_of_a_service_is_one_that_it_calls(self):
        self.gate("quillfin", "# marblewick\n\n- Rate limit: 40 requests per minute\n")
        self.assertEqual(self.shown(), set())

    def test_settings_that_several_services_load_show_no_missing_call(self):
        def workload(name: str) -> str:
            return (f"apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: {name}\nspec:\n  template:\n    spec:\n"
                    f"      containers:\n        - name: {name}\n          envFrom:\n            - configMapRef:\n"
                    "                name: addresses\n---\n")

        shared = ("apiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: addresses\ndata:\n"
                  "  THORNBY_ADDR: thornby:80\n  MARBLEWICK_ADDR: marblewick:80\n")
        page = {"quillfin.md": "# quillfin\n\n- Calls: thornby\n"}
        self.build({"k8s.yaml": workload("quillfin") + workload("ostrel") + shared}, page)
        self.assertEqual(self.shown(), set())
        self.assertEqual({(d["left"]["raw"], bool(d["hidden_because"])) for d in self.details(0)}, {("no marblewick", True)})

    def test_settings_of_one_service_do_show_a_missing_call(self):
        one = ("apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: quillfin\nspec:\n  template:\n    spec:\n"
               "      containers:\n        - name: quillfin\n          envFrom:\n            - configMapRef:\n"
               "                name: addresses\n---\napiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: addresses\ndata:\n"
               "  THORNBY_ADDR: thornby:80\n  MARBLEWICK_ADDR: marblewick:80\n")
        self.build({"k8s.yaml": one}, {"quillfin.md": "# quillfin\n\n- Calls: thornby\n"})
        self.assertEqual({here for _, here, _ in self.shown()}, {"no marblewick"})

    def test_a_section_named_after_an_environment_is_no_part_of_the_key(self):
        settings = "[production]\ncrate-pack-timeout = \"90s\"\n\n[staging]\ncrate-pack-timeout = \"140s\"\n"
        self.build({"services/marblewick/settings.toml": settings},
                   {"marblewick.md": "# marblewick\n\n- Timeout in production: 55 s\n- Timeout in staging: 140 s\n"})
        self.assertEqual({here for _, here, _ in self.shown()}, {"55 s"})

    def test_a_renamed_key_with_hyphens(self):
        self.build({"cards/quillfin.card": "crate-pack-wait ~ 650\n"},
                   {"quillfin.md": "# quillfin\n\nThe wait is 650, set by `crate-fill-wait`.\n"})
        self.read(self.fact(1, "crate-pack-wait ~ 650", "setting", "650", key="crate-pack-wait"))
        self.assertEqual(self.shown(), {("config_key", "crate-fill-wait", "crate-pack-wait")})


def compose(services: dict[str, str]) -> str:
    return "services:\n" + "".join(f"  {name}:\n    image: reg.lan/{name}\n{more}" for name, more in services.items())


def k8s(name: str, *ports: int, env: str = "") -> str:
    listed = "".join(f"            - containerPort: {port}\n" for port in ports)
    return (f"apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: {name}\nspec:\n  template:\n    spec:\n      containers:\n"
            f"        - name: {name}\n          ports:\n{listed}{env}")


class RealRepositoryShapesTest(AssistedCase):
    """Shapes on which a public repository showed false differences."""

    ENV = "          env:\n            - name: THORNBY_URL\n              value: http://thornby:80\n"

    def test_a_page_beside_a_manifest_speaks_about_that_deployment(self):
        page = "# Demo\n\n| Service | Calls | Port |\n|---|---|---|\n| quillfin | marblewick | 7000 |\n"
        files = {"demo/compose.yaml": compose({"quillfin": '    ports: ["7000:7000"]\n    environment:\n'
                                                           '      MARBLEWICK_URL: http://marblewick:80\n'}),
                 "cluster/quillfin.yaml": k8s("quillfin", 7411, env=self.ENV)}
        self.build({**files, "demo/README.md": page}, {})
        self.assertEqual(self.shown(), set())
        self.build({**files, "demo/README.md": page.replace("7000", "7001")}, {"other.md": page})
        self.assertIn(("port", "7001", "7000"), self.shown())
        self.assertIn(("dependencies", "no thornby", "thornby"), self.shown())       # a page elsewhere speaks about all of them

    def test_a_port_beside_several_is_not_a_difference(self):
        page = {"quillfin.md": "# quillfin\n\n- Port: 7400\n"}
        self.build({"cluster/quillfin.yaml": k8s("quillfin", 7411, 7412)}, page)
        self.assertEqual(self.shown(), set())
        self.assertIn("several ports", self.details(0)[0]["hidden_because"])
        self.build({"cluster/quillfin.yaml": k8s("quillfin", 7411)}, page)
        self.assertEqual(self.shown(), {("port", "7400", "7411")})

    def test_a_port_that_another_source_gives_the_service(self):
        self.build({"cluster/quillfin.yaml": k8s("quillfin", 7411), "tools/probe.sh": "curl http://quillfin:7400/x\n"},
                   {"quillfin.md": "# quillfin\n\n- Port: 7400\n"})
        self.assertEqual(self.shown(), set())

    def test_names_and_values_that_are_paired_by_position(self):
        page = "# Keys\n\n| Key | Where | Value |\n|---|---|---|\n| `crateMaxTries` | quillfin, marblewick | 4, 3 |\n"
        self.build({"cards/quillfin.card": "crateMaxTries ~ 0\n"}, {"keys.md": page})
        line, quote = 5, "| `crateMaxTries` | quillfin, marblewick | 4, 3 |"
        self.read(self.fact(1, "crateMaxTries ~ 0", "setting", "0", key="crateMaxTries"),
                  *({**self.fact(line, quote, "setting", value, "wiki:keys.md", key="crateMaxTries"), "service": service,
                     "service_at": {"line": line, "quote": quote}} for service, value in (("quillfin", "4"), ("marblewick", "3"))))
        self.assertEqual({(d["service"], d["left"]["raw"]) for d in self.details()}, {("quillfin", "4")})

    def test_an_address_in_its_own_settings_outweighs_a_list_that_lacks_it(self):
        settings = "[default.services]\nmarblewick = \"http://marblewick.lan:80\"\nthornby = \"http://thornby.lan:80\"\n"
        self.build({"services/quillfin/settings.toml": settings, "infra/calls.txt": "quillfin asks thornby\n"},
                   {"quillfin.md": "# quillfin\n\n- Calls: thornby\n"})
        self.assertEqual({here for _, here, _ in self.shown()}, {"no marblewick"})


class ToldApartTest(AssistedCase):
    """Two pages that disagree about a version, one of them about something else."""

    def test_the_comparison_of_pages_listens_to_the_reader(self):
        self.build({"cards/quillfin.card": CARD}, {
            "quillfin.md": "# quillfin\n\n| | |\n|---|---|\n| Version | 21.4.3 |\n",
            "setup.md": "# Setup of quillfin\n\nUses version 4.0.1 of the shared module.\n"})
        pages = readings.PageReadings(self.conn)
        one, other = self.side("quillfin.md", "21.4.3"), self.side("setup.md", "4.0.1")
        self.assertEqual(pages.told_apart(one, other, only_by_type=True), "")
        statement = self.fact(5, "| Version | 21.4.3 |", "version", "21.4.3", "wiki:quillfin.md")
        self.read(statement, self.closing("wiki:quillfin.md"))
        self.assertEqual(readings.PageReadings(self.conn).told_apart(one, other), "")       # the other page is unread
        self.read(statement, self.closing("wiki:quillfin.md"), self.closing("wiki:setup.md"))
        self.assertIn("only one of the values", readings.PageReadings(self.conn).told_apart(one, other))
        self.read(self.fact(3, "version 4.0.1", "version", "4.0.1", "wiki:setup.md", service="thornby",
                            service_at={"line": 1, "quote": "Setup"}) | {"service": "quillfin",
                                                                          "service_at": {"line": 1, "quote": "quillfin"}})
        self.assertEqual(readings.PageReadings(self.conn).told_apart(one, other), "")       # both are its version

    def test_values_that_only_their_type_pairs(self):
        self.build({}, {"a.md": "# When\n\nWait 40 hours.\n", "b.md": "# Day\n\nIt ends 5 hours before.\n"})
        one, other = self.side("a.md", "40 hours"), self.side("b.md", "5 hours")
        self.assertEqual(readings.PageReadings(self.conn).told_apart(one, other, only_by_type=True), "")
        self.read(self.closing("wiki:a.md"), self.closing("wiki:b.md"))
        pages = readings.PageReadings(self.conn)
        self.assertEqual(pages.told_apart(one, other), "")
        self.assertIn("takes neither", pages.told_apart(one, other, only_by_type=True))

    def side(self, path: str, value: str) -> tuple:
        text = (self.roots_used[1] / path).read_text(encoding="utf-8")
        root_id = self.conn.execute("SELECT root_id FROM root WHERE label = 'wiki'").fetchone()[0]
        return root_id, path, text, 1, text.index(value), text.index(value) + len(value)


class WeighingTest(unittest.TestCase):
    @staticmethod
    def fact(norm: str, origin: str, **more) -> conformance._Fact:
        return conformance._Fact(norm, norm, 1, f"{origin or 'known'}.yaml", 1, origin=origin, **more)

    def weigh(self, *facts) -> tuple[list[str], bool]:
        kept, hidden = conformance._weigh(list(facts))
        return [fact.origin for fact in kept], bool(hidden)

    def test_order_of_origins(self):
        known, proposed, guess = (self.fact("1", origin) for origin in ("", "proposed", "generic"))
        other = self.fact("2", "proposed")
        self.assertEqual(self.weigh(known, proposed), (["", "proposed"], False))
        self.assertEqual(self.weigh(known, other), (["", "proposed"], True))
        self.assertEqual(self.weigh(proposed, other), (["proposed", "proposed"], True))
        self.assertEqual(self.weigh(proposed, guess), (["generic", "proposed"], False))
        self.assertEqual(self.weigh(other, guess), (["proposed"], True))
        self.assertEqual(self.weigh(self.fact("3", "declared"), other, known), (["declared"], False))
        self.assertEqual(self.weigh(known, self.fact("2", "proposed", doubt="a comment")), ([""], False))


class ReportTest(AssistedCase):
    def setUp(self) -> None:
        super().setUp()
        self.build({"cards/quillfin.card": CARD, "cards/other.card": "nothing\n"},
                   {"quillfin.md": "# quillfin\n\n- Port: 7400\n"})

    def outputs(self) -> dict:
        trace = self.trace()
        collected = alerts.collect(self.conn)
        return {"status": api.status(self.conn), "alerts": collected, "markdown": alerts.render(collected, "markdown"),
                "receipt": coverage.receipt(self.conn, trace, "s", ["*.md"]), "verify": verify.run(self.conn)}

    def test_without_an_import_nothing_speaks_of_readings(self):
        readings.export(self.conn, self.tmp / "out")        # creates the tables, imports nothing
        said = json.dumps([self.run_scan(), self.outputs()], ensure_ascii=False)
        for word in ("assisted", "reading", "proposed"):
            self.assertNotIn(word, said)
        self.assertEqual(len(self.outputs()["verify"]["checks"]), len(verify.CHECKS))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM sysmap_fact WHERE origin = 'proposed'").fetchone()[0], 0)

    def test_what_is_said_about_readings(self):
        self.read(self.fact(3, "ears on 7411", "port", "7411"), self.closing())
        found = self.outputs()
        self.assertIn("No page has one", found["status"]["assisted_reading"])
        sentence = "1 of 4 source files have a current reading by an assisted reader ('reader one'). 3 have none"
        for text in (found["status"]["assisted_reading"], found["receipt"]["assisted_reading"], found["markdown"]):
            self.assertIn(sentence, text)
        self.assertEqual(found["alerts"]["coverage"]["assisted_reading"]["files_without_reading"], 3)
        reason = found["alerts"]["alerts"][0]["reason"]
        self.assertIn("that line is the file's own text, read by 'reader one'", reason)
        self.assertIn('"ears on 7411"', reason)
        evidence = api.evidence(self.conn, found["alerts"]["alerts"][0]["finding_id"])["reading"]
        self.assertEqual((evidence["reader"], evidence["path"], evidence["line"], evidence["quote"]),
                         ("reader one", "cards/quillfin.card", 3, '"ears on 7411"'))
        self.assertTrue(evidence["imported_at"])
        for text in (reason, json.dumps(evidence)):
            self.assertNotIn("verified", text)

    def test_verify_notices_lost_text_and_lost_events(self):
        self.read(self.fact(3, "ears on 7411", "port", "7411"), self.closing())

        def result() -> dict:
            return next(check for check in verify.run(self.conn)["checks"] if check["name"] == "readings")

        self.assertEqual(result()["result"], "pass")
        self.conn.execute("DELETE FROM readings_import")
        self.assertEqual(result()["result"], "fail")
        self.conn.rollback()
        self.conn.execute("UPDATE doc_text SET text = replace(text, '7411', '7412')")
        self.assertIn("no longer at its line", result()["offending"][0]["problem"])
        self.conn.rollback()

    def test_a_state_from_before_readings_gets_the_column(self):
        self.conn.execute("DROP TABLE sysmap_fact")
        self.conn.execute("CREATE TABLE sysmap_fact (service_id INTEGER, kind TEXT, value TEXT, norm TEXT, target_id INTEGER,"
                          " root_id INTEGER, path TEXT, line INTEGER, key TEXT, environment TEXT, doubt TEXT, witness TEXT,"
                          " origin TEXT)")
        self.conn.commit()
        sysmap.ensure_schema(self.conn)
        self.assertIn("reading", {row[1] for row in self.conn.execute("PRAGMA table_info(sysmap_fact)")})


if __name__ == "__main__":
    unittest.main()
