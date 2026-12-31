"""One kind of fact across all services. All names are invented."""

from __future__ import annotations

import time
import unittest

from kblayer import api
from tests_kblayer.test_facts import FactsCase


def settings(copies: int, port: int, wait: str) -> str:
    return (f'[production]\nport = {port}\nreplicas = {copies}\nrequest-timeout = "{wait}"\n\n'
            f'[staging]\nrequest-timeout = "90s"\n')


class AcrossCase(FactsCase):
    def estate(self) -> None:
        self.build({"services/quillfin/settings.toml": settings(8, 8080, "45s"),
                    "services/ostrel/settings.toml": settings(2, 7001, "2 minutes"),
                    "services/thornby/settings.toml": settings(6, 8080, "500ms") + '\n[default.services]\nquillfin = "http://quillfin.lan:80"\n',
                    "CODEOWNERS": "services/quillfin/ @acme/ash-crew\nservices/ostrel/ @acme/elm-crew\n"},
                   {"a.md": "# A\n"})

    def table(self, query: str) -> dict:
        found = api.find(self.conn, query)
        self.assertIn("service_facts", found, query)
        self.assertLessEqual(api.rendered_size(found["service_facts"]), api.FIND_FACTS_CAP)
        return found["service_facts"]

    @staticmethod
    def names(rows: list[str]) -> list[str]:
        return sorted({row.split(" | ")[0] for row in rows})


class TableTest(AcrossCase):
    def test_one_row_for_each_value_with_its_place(self):
        self.estate()
        result = self.ask("*", "replicas")
        self.assertEqual([row.split(" | ")[:2] for row in result["rows"]],
                         [["ostrel", "2 replicas"], ["quillfin", "8 replicas"], ["thornby", "6 replicas"]])
        place = result["rows"][0].split(" | ")[3]
        letter, line = place.split(":")
        self.assertEqual((result["files"][letter], line), ("estate/services/*/settings.toml", "3"))
        self.assertIn("marblewick", result["not_stated_or_not_read_for"])
        self.assertEqual(self.ask("all services", "owner")["rows"][0].split(" | ")[1], "elm-crew")
        self.assertIn("give one kind", self.ask("*")["message"])
        self.assertIn("give one kind", self.ask("*", "setting")["message"])

    def test_environment_and_several_folders(self):
        self.estate()
        self.assertEqual({row.split(" | ")[2] for row in self.ask("*", "timeout", "staging")["rows"]}, {"staging"})
        rows = api.facts(self.conn, "*", "port", under=["services/quillfin", "services/ostrel"])["rows"]
        self.assertEqual(self.names(rows), ["ostrel", "quillfin"])
        unknown = api.facts(self.conn, "*", "port", under=["services/quillfin", "nowhere"])
        self.assertIn("nowhere", unknown["message"])
        hits = api.find(self.conn, "request timeout", under=["services/quillfin", "services/ostrel"])["hits"]
        self.assertEqual({hit["path"].split("/")[1] for hit in hits}, {"quillfin", "ostrel"})

    def test_a_team_of_one_word_inside_a_sentence(self):
        self.build({"services/quillfin/settings.toml": settings(8, 8080, "45s"), "services/ostrel/settings.toml": settings(2, 7001, "9s"),
                    "CODEOWNERS": "services/quillfin/ @acme/ash\nservices/ostrel/ @acme/elm\n"}, {"a.md": "# A\n"})
        for query in ("Which services does the team ash own at present? Give the complete list.", "What does ash own?",
                      "Which services are owned by ash?"):
            with self.subTest(query):
                self.assertEqual([one["service"] for one in self.table(query)["services"]], ["quillfin"])
        self.assertIn("No known service or owner", self.table("Which services does the team oak own?")["message"])

    def test_parts(self):
        names = [f"part-{number:03}" for number in range(110)]
        self.build({f"services/{name}/settings.toml": "[default]\nport = 7300\n" for name in names}, {"a.md": "# A\n"})
        first = api.facts(self.conn, "*", "port")
        self.assertLessEqual(api.rendered_size(first), api.FACTS_CAP)
        self.assertGreaterEqual(len(first["rows"]), 80)
        rest = api.facts(self.conn, "*", "port", skip=len(first["rows"]))
        self.assertEqual(len(first["rows"]) + len(rest["rows"]), 110)
        self.assertNotIn("rows_left", rest)
        started = time.perf_counter()
        self.table("Which services listen on port 7300?")
        self.assertLess(time.perf_counter() - started, 2.0)


class QuestionTest(AcrossCase):
    def test_a_plain_comparison_is_evaluated(self):
        self.estate()
        for query, expected in (
                ("Which services run with 6 or more copies in production?", ["quillfin", "thornby"]),
                ("Which of our programs have more than 6 instances?", ["quillfin"]),
                ("which services have fewer than 6 replicas", ["ostrel"]),
                ("How many services listen on port 8080?", ["quillfin", "thornby"]),
                ("Which services have a time limit of at least 45 seconds in production?", ["ostrel", "quillfin"]),
                ("Which services have a timeout under 1 second in production?", ["thornby"])):
            with self.subTest(query):
                result = self.table(query)
                self.assertEqual(self.names(result["matching"]), expected)
                self.assertIn("normalised value", result["rule"])

    def test_the_longest_is_left_to_the_reader(self):
        self.estate()
        for query in ("Which service has the longest time limit in production?",
                      "what is the highest timeout of a service in production"):
            with self.subTest(query):
                result = self.table(query)
                self.assertNotIn("matching", result)
                self.assertIn("compare", result)
                self.assertEqual(result["rows"][0].split(" | ")[0], "ostrel")

    def test_owners_calls_and_names_that_are_not_known(self):
        self.estate()
        result = self.table("Which services have no owner stated?")
        self.assertIn("thornby", result["not_stated_or_not_read_for"])
        self.assertNotIn("quillfin", result["not_stated_or_not_read_for"])
        self.assertEqual([e["service"] for e in self.table("Which services does ash-crew own?")["services"]], ["quillfin"])
        [block] = self.table("Which services call quillfin?")["facts"]
        self.assertEqual([e["value"] for e in block["sources"]], ["thornby"])
        for query in ("Which services does oak-crew own?", "Which services call harbour?"):
            with self.subTest(query):
                self.assertIn("Nothing was guessed", self.table(query)["message"])
        for query in ("Which services are slow?", "services and ports", "What is a replica?"):
            with self.subTest(query):
                self.assertNotIn("service_facts", api.find(self.conn, query))


if __name__ == "__main__":
    unittest.main()
