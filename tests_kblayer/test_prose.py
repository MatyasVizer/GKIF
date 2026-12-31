"""Who must not call a service, its error codes, the search about a service and ``under``. All names are invented."""

from __future__ import annotations

import json
import unittest

from kblayer import api, facts, prose
from tests_kblayer.test_facts import FactsCase

NAMES = ("quillfin", "thornby", "ostrel", "marblewick")
FILES = {f"services/{name}/settings.toml": f"[default]\nport = {7300 + number}\n" for number, name in enumerate(NAMES)}


class ProseCase(FactsCase):
    def estate(self, files: dict[str, str] | None = None, pages: dict[str, str] | None = None) -> None:
        self.build({**FILES, **(files or {})}, pages or {"a.md": "# A\n"})

    def barred(self, service: str) -> dict[str, dict]:
        result = self.ask(service, "forbidden_callers")
        return {entry["value"]: entry for block in result["facts"] for entry in block["sources"]}


class ForbiddenTest(ProseCase):
    def test_ways_of_saying_it(self):
        self.estate()
        sheet = facts.Sheet(self.conn)
        for sentence in (
                "thornby must not call quillfin.",
                "thornby may not call quillfin directly.",
                "thornby is not allowed to call quillfin.",
                "thornby never calls quillfin directly.",
                "quillfin is off limits for thornby.",
                "No direct calls from thornby to quillfin.",
                "thornby must go through ostrel to reach quillfin.",
                "thornby is barred from calling quillfin.",
                "Keep thornby away from quillfin.",
                "quillfin must not be called by thornby.",
                "- thornby must not\n  call quillfin."):
            with self.subTest(sentence):
                [ban] = prose.prohibitions(f"# A decision\n\n{sentence}".split("\n"), True, sheet.known.names.find, None)
                self.assertEqual((sheet.name(ban.caller), sheet.name(ban.callee), ban.line), ("thornby", "quillfin", 3))

    def test_a_page_is_marked(self):
        self.estate(pages={"decisions/adr.md": "# A decision\n\nthornby must not call quillfin.\n"})
        entry = self.barred("quillfin")["thornby"]
        self.assertTrue(entry["only_a_page_says_so"])
        self.assertIn("wiki/decisions/adr.md:3", entry["at"])
        self.assertIn("quillfin", entry["text"])

    def test_what_is_no_prohibition(self):
        self.estate(pages={"a.md": "# A\n\nthornby calls quillfin. quillfin must not call ostrel.\n"})
        self.assertEqual(self.barred("quillfin"), {})
        sheet = facts.Sheet(self.conn)
        for sentence in ("thornby calls quillfin.", "thornby does not call quillfin yet.",
                         "thornby is no longer barred from calling quillfin.", "quillfin must not call thornby."):
            with self.subTest(sentence):
                found = prose.prohibitions([sentence], True, sheet.known.names.find, None)
                self.assertNotIn("thornby", [sheet.name(ban.caller) for ban in found])

    def test_a_condition_is_a_doubt(self):
        self.estate(pages={"a.md": "# A\n\nthornby may not call quillfin during the night window.\n"})
        self.assertIn("condition", self.barred("quillfin")["thornby"]["unsure"])

    def test_tables_lists_comments_and_policies(self):
        policy = ("apiVersion: cilium.io/v2\nkind: CiliumNetworkPolicy\nmetadata:\n  name: shut\nspec:\n"
                  "  endpointSelector:\n    matchLabels:\n      app: quillfin\n  ingressDeny:\n    - fromEndpoints:\n"
                  "        - matchLabels:\n            app: marblewick\n")
        self.estate({"net/deny.yaml": policy, "services/ostrel/client.py": "# never call quillfin directly\nX = 1\n"},
                    {"rules.md": "# Rules\n\n## Forbidden calls\n\n| From | To |\n|---|---|\n| thornby | quillfin |\n"})
        found = self.barred("quillfin")
        self.assertEqual(sorted(found), ["marblewick", "ostrel", "thornby"])
        self.assertNotIn("only_a_page_says_so", found["ostrel"])
        self.assertIn("words of the line", found["ostrel"]["rests_on"])
        self.assertEqual([e["value"] for e in self.kind("ostrel", "forbidden")["sources"]], ["quillfin"])

    def test_questions_in_words(self):
        self.estate(pages={"a.md": "# A\n\nthornby must not call quillfin.\n"})
        for query in ("Who must not call quillfin?", "Which services are barred from calling quillfin?",
                      "who may not call quillfin", "Who is not allowed to call quillfin?",
                      "Who has to keep away from quillfin?", "quillfin is off limits for whom?",
                      "Which services are prohibited from calling quillfin?", "forbidden callers of quillfin"):
            with self.subTest(query):
                [block] = api.find(self.conn, query)["service_facts"]["facts"]
                self.assertEqual((block["kind"], block["sources"][0]["value"]), ("must not be called by", "thornby"))
        for query in ("What must thornby not call?", "What is thornby barred from calling?"):
            with self.subTest(query):
                [block] = api.find(self.conn, query)["service_facts"]["facts"]
                self.assertEqual((block["kind"], block["sources"][0]["value"]), ("must not call", "quillfin"))
        self.assertIn("who must not call it", self.ask("ostrel", "forbidden_callers")["no_source"])


class SettingKeysTest(ProseCase):
    def test_the_keys_of_limits_are_settings_too(self):
        self.estate({"services/quillfin/application.conf": "desk {\n  saveTimeoutSeconds = 9\n  save-retries = 2\n}\n",
                     "services/quillfin/application.properties": "desk.drop-timeout=1600ms\n"})
        keys = [entry["label"] for entry in self.kind("quillfin", "setting")["sources"]]
        for key in ("saveTimeoutSeconds", "save-retries", "desk.drop-timeout"):
            self.assertEqual(keys.count(key), 1, keys)
        self.assertNotIn("drop-timeout", keys)
        entry = next(e for e in self.kind("quillfin", "setting")["sources"] if e["label"] == "saveTimeoutSeconds")
        self.assertEqual(entry["value"], "9 s")
        self.assertIn("application.conf:2", entry["at"])


class ErrorCodeTest(ProseCase):
    CODE = ('class QuillError(Enum):\n    TOO_LARGE = "QF-413"\n    SLOW = "QF-504"\n\n'
            'LOG_LEVEL = "info"\nRETRY_URL = "http://x"\n\ndef f():\n    log.error("request timed out code=QUILL_TIMEOUT_EXCEEDED")\n'
            '    raise LetterTimedOut()\n')

    def test_codes_of_code_pages_and_descriptions(self):
        api_text = "openapi: 3.0.0\ninfo:\n  title: quillfin\n  version: 1.0.0\npaths: {}\nx-error-codes:\n  - letter_not_found\n"
        self.estate({"services/quillfin/errors.py": self.CODE, "services/quillfin/openapi.yaml": api_text},
                    {"quillfin.md": "# quillfin\n\n## Error codes\n\n| Code | Meaning |\n|---|---|\n| QFN2001 | token expired |\n"})
        codes = [entry["value"] for entry in self.kind("quillfin", "errors")["sources"]]
        for code in ("QF-413", "QF-504", "QUILL_TIMEOUT_EXCEEDED", "LetterTimedOut", "letter_not_found", "QFN2001"):
            self.assertIn(code, codes)
        for other in ("LOG_LEVEL", "RETRY_URL", "UTF-8", "QuillError", "TOO_LARGE"):
            self.assertNotIn(other, codes)

    def test_the_code_for_the_thing_asked_comes_first(self):
        self.estate({"services/quillfin/errors.py": self.CODE})
        for query in ("Which error code does quillfin log for a time limit?", "what code in the log of quillfin means timeout",
                      "which error does quillfin give when it times out"):
            with self.subTest(query):
                [block] = api.find(self.conn, query)["service_facts"]["facts"]
                self.assertEqual(block["kind"], "error codes")
                self.assertIn(block["sources"][0]["value"], ("QF-504", "QUILL_TIMEOUT_EXCEEDED", "LetterTimedOut"))
        [block] = api.find(self.conn, "which error code for a body that is too large in quillfin")["service_facts"]["facts"]
        self.assertEqual(block["sources"][0]["value"], "QF-413")

    def test_the_cap_and_no_code(self):
        rows = "".join(f'E{n} = "QF-{1000 + n}"  # error {"x" * 90}\n' for n in range(80))
        self.estate({"services/quillfin/errors.py": rows})
        result = self.ask("quillfin", "errors")
        self.assertLessEqual(api.rendered_size(result), api.FACTS_CAP)
        [block] = result["facts"]
        self.assertEqual(len(block["sources"]) + block["values_left_out"], 80)
        self.assertIn("an error code", self.ask("thornby", "errors")["no_source"])


class AboutTest(ProseCase):
    def test_a_passage_about_the_service_that_holds_the_subject_comes_first(self):
        general = "".join(f"# quillfin note {n}\n\nquillfin quillfin is a service of quillfin.\n\n" for n in range(14))
        self.estate({"services/quillfin/notes.txt": "Old letters are shredded after the retention period.\n"},
                    {"general.md": general})
        for query in ("How long is the retention of letters in quillfin?", "when does quillfin shred letters",
                      "quillfin retention period"):
            with self.subTest(query):
                first = api.find(self.conn, query)["hits"][0]
                self.assertEqual(first["path"], "services/quillfin/notes.txt")
                self.assertEqual(first["found_by"]["about"], "quillfin")

    def test_a_literal_is_searched_as_before(self):
        self.estate({"services/quillfin/errors.py": 'CODE = "QF-504"\n'})
        self.assertNotIn("about", api.find(self.conn, "QF-504")["hits"][0]["found_by"])


class UnderTest(ProseCase):
    def setUp(self):
        super().setUp()
        self.estate({"services/quillfin/timeout.md": "The grace window is nine seconds.\n"},
                    {"other/window.md": "# Window\n\nThe grace window is five seconds.\n"})

    def test_only_files_below_are_searched(self):
        for under in ("wiki", "other", "wiki/other"):
            with self.subTest(under):
                self.assertEqual({hit["path"] for hit in api.find(self.conn, "grace window", under=under)["hits"]},
                                 {"other/window.md"})
        self.assertEqual({hit["root"] for hit in api.find(self.conn, "grace window", under="estate")["hits"]}, {"estate"})

    def test_hits_from_several_roots_are_said_and_an_unknown_folder_is_not_searched(self):
        result = api.find(self.conn, "grace window seconds")
        self.assertIn("pass under", json.dumps(result))
        unknown = api.find(self.conn, "grace window", under="nowhere")
        self.assertEqual((unknown["hits"], unknown["roots"]), ([], ["estate", "wiki"]))
        unknown = api.facts(self.conn, "quillfin", under="nowhere")
        self.assertNotIn("facts", unknown)
        self.assertEqual(unknown["roots"], ["estate", "wiki"])

    def test_facts_under_a_folder(self):
        self.assertEqual(self.values("quillfin", "port", under="services/quillfin"), [("7300", "")])
        result = api.facts(self.conn, "quillfin", "port", under="wiki")
        self.assertEqual(result["facts"], [])


if __name__ == "__main__":
    unittest.main()
