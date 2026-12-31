"""Tests for the rules that keep statements about different things apart (kblayer.subjects).

Every service, team and key here is invented for this file.
"""

from __future__ import annotations

import json
import unittest

from kblayer import compare, pipeline, revisions, subjects
from tests_kblayer.helpers import TempCase

SERVICES = {"plover-intake": (6301, "3.1.0"), "gorse-router": (6302, "8.4.2"), "sedge-archive": (6303, "1.9.7")}


def manifest(name: str, port: int) -> str:
    return (f"apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: {name}\nspec:\n  template:\n    spec:\n"
            f"      containers:\n        - name: {name}\n          ports:\n            - containerPort: {port}\n")


def service_page(name: str, port: int, release: str) -> str:
    return (f"# {name}\n\n| Fact | Value |\n|---|---|\n| Owner | `@brook/squad-moss` |\n| Port | {port} |\n"
            f"| Release | {release} |\n")


def repository() -> dict[str, str]:
    files = {f"services/{name}/deploy/production/deployment.yaml": manifest(name, port)
             for name, (port, _) in SERVICES.items()}
    files["CODEOWNERS"] = "".join(f"/services/{name}/ @brook/squad-moss\n" for name in SERVICES)
    return files


class SubjectCase(TempCase):
    def scan(self, wiki: dict[str, str], code: dict[str, str] | None = None) -> None:
        roots = [self.make_root("pages", wiki), self.make_root("programs", code or repository())]
        result = pipeline.run(self.state, roots)
        self.assertTrue(result["ok"], result)
        self.conn = self.index()

    def findings(self, shown: bool = True, *detectors: str) -> list[dict]:
        rows = self.conn.execute("SELECT * FROM finding ORDER BY finding_id").fetchall()
        return [{**dict(row), "detail": json.loads(row["detail_json"])} for row in rows
                if bool(row["display"]) == shown and row["type"] in ("value_differs", "contested")
                and (not detectors or row["detector"] in detectors)]


class TemplatePageTests(SubjectCase):
    def test_pages_from_one_template_do_not_contradict_each_other(self):
        self.scan({f"services/{name}.md": service_page(name, *facts) for name, facts in SERVICES.items()})
        self.assertEqual(self.findings(), [])
        hidden = self.findings(False, compare.CONTESTED_DETECTOR)
        self.assertTrue(hidden)     # still recorded
        self.assertEqual({f["detail"]["hidden_because"] for f in hidden},
                         {"the statements are about different services"})

    def test_two_pages_about_one_service_do_contradict_each_other(self):
        text = "# {}\n\nplover-intake keeps a parcel for a retention period of {} days.\n"
        self.scan({"plover-intake.md": text.format("plover-intake", 30),
                   "retention.md": text.format("How long we keep things", 45)})
        self.assertEqual(len(self.findings(True, compare.CONTESTED_DETECTOR)), 1)

    def test_runbooks_of_two_services(self):
        text = ("# Runbook\n\nProduction has {} copies with a memory limit of {} MiB each, "
                "and a restart takes about a minute.\n")
        code = repository()
        code["services/plover-intake/RUNBOOK.md"] = text.format(4, 512)
        code["services/gorse-router/RUNBOOK.md"] = text.format(7, 1024)
        self.scan({"start.md": "# Start\n\nHello.\n"}, code)
        self.assertEqual(self.findings(), [])
        [hidden] = self.findings(False, revisions.SPAN_DETECTOR)
        self.assertEqual(hidden["detail"]["hidden_because"], "different subjects")


class SharedLabelTests(SubjectCase):
    def relate(self, left: tuple[str, str], right: tuple[str, str]) -> str:
        """The relation of the first numbers of two documents, each given as (path, text)."""
        self.scan(dict((left, right)))
        reader = compare._Reader(self.conn, 1, "strict")
        found = []
        for path, _ in (left, right):
            for row in self.conn.execute(
                    "SELECT p.body_hash FROM passage p JOIN doc_text d USING (doc_text_id) JOIN item i"
                    " ON i.sha256 = d.sha256 WHERE i.path = ? ORDER BY p.ord", (path,)).fetchall():
                values = [v for v in reader.values(row[0]) if v.atom.type in ("port", "number", "duration")]
                if values:
                    place = reader.places(row[0])[0]
                    found.append(reader.subject(place, reader.text(row[0]), values[0]))
                    break
        self.assertEqual(len(found), 2)
        return reader.subjects.relation(*found)

    def test_the_sentence_names_the_subject_on_a_page_about_many(self):
        self.assertEqual(self.relate(
            ("faq.md", "# Questions\n\nUse port 6301 of plover-intake for this.\n"),
            ("gorse-router.md", "# gorse-router\n\nIt listens on port 6302.\n")), subjects.DIFFERENT)

    def test_the_same_service_named_by_sentence_and_by_title(self):
        self.assertEqual(self.relate(
            ("faq.md", "# Questions\n\nUse port 6399 of gorse-router for this.\n"),
            ("gorse-router.md", "# gorse-router\n\nIt listens on port 6302.\n")), subjects.SAME)

    def test_a_neighbour_named_on_a_page_is_neither_the_same_nor_different(self):
        self.assertEqual(self.relate(
            ("plover-intake.md", "# plover-intake\n\nIt calls gorse-router with a timeout of 5 s.\n"),
            ("gorse-router.md", "# gorse-router\n\nThe timeout is 9 s.\n")), subjects.OVERLAP)

    def test_nothing_named(self):
        self.assertEqual(self.relate(("a.md", "# Rules\n\nThe timeout is 5 s.\n"),
                                     ("b.md", "# Habits\n\nThe timeout is 9 s.\n")), subjects.UNNAMED)

    def test_a_longer_form_of_a_name_is_no_proof_of_a_difference(self):
        code = repository()
        code["services/plover-intake-api/deploy/production/deployment.yaml"] = manifest("plover-intake-api", 6310)
        self.scan({"a.md": "# A\n\nHello.\n"}, code)
        known = subjects.Subjects(self.conn)
        one, two, other = (subjects.Subject(s, s) for s in map(
            known._names, ("plover-intake", "plover-intake-api", "gorse-router")))
        self.assertEqual(known.relation(one, two), subjects.OVERLAP)
        self.assertEqual(known.relation(one, other), subjects.DIFFERENT)


class PathTests(unittest.TestCase):
    def test_a_path_and_a_part_of_it(self):
        for left, right, expected in (
                ("schema/", "shop/schema/order.xsd", True), ("schema/order.xsd", "./schema/order.xsd", True),
                ("schema/v1/", "schema/v2/", False), ("schema", "shop/schema/order.xsd", False),
                ("GET /a/b", "GET /a/b/c", False), ("http://a/b", "http://a/b/c", False),
                ("sch/", "schema/order.xsd", False)):
            with self.subTest(left=left, right=right):
                self.assertIs(subjects.one_path_in_other(left, right), expected)
                self.assertIs(subjects.one_path_in_other(right, left), expected)


class DocumentNameTests(SubjectCase):
    """Two documents without a front matter title and without a service in the map."""

    TEXT = "# {heading}\n\nThe night guard of the depot is {name}, who has held the only key to the gate for years.\n"

    def shown(self, files: dict[str, tuple[str, str]]) -> int:
        self.scan({path: self.TEXT.format(heading=heading, name=name) for path, (heading, name) in files.items()})
        return len(self.findings(True, revisions.SPAN_DETECTOR))

    def test_a_heading_that_repeats_the_file_name_in_parallel_folders(self):
        self.assertEqual(self.shown({"sites/north/guide.md": ("Guide", "Ada Finch"),
                                     "sites/south/guide.md": ("Guide", "Tom Wren")}), 0)

    def test_a_heading_that_says_more(self):
        self.assertEqual(self.shown({"sites/north/guide.md": ("Depot at the quay", "Ada Finch"),
                                     "sites/south/guide.md": ("Depot at the quay", "Tom Wren")}), 1)

    def test_different_headings_outweigh_an_equal_file_name(self):
        self.assertEqual(self.shown({"north/guide.md": ("Depot at the quay", "Ada Finch"),
                                     "b/south/guide.md": ("Depot in the hills", "Tom Wren")}), 0)

    def test_one_copy_elsewhere_is_the_same_document(self):
        self.assertEqual(self.shown({"guide.md": ("Guide", "Ada Finch"),
                                     "old/copies/guide.md": ("Guide", "Tom Wren")}), 1)


class SameNumberTests(unittest.TestCase):
    def test_words_and_digits(self):
        for left, right, expected in (
                ("three in the afternoon", "15:00", True), ("three days", "3 days", True),
                ("three in the afternoon", "16:00", False), ("three days", "4 days", False),
                ("three days", "3 weeks", False), ("not three days", "3 days", False),
                ("3 days", "4 days", False), ("", "3 days", False)):
            with self.subTest(left=left, right=right):
                self.assertIs(revisions._same_numbers(left, right), expected)


class RetoldTests(SubjectCase):
    def test_a_checklist_and_a_paragraph(self):
        front = "---\ntitle: Shipping\n---\n\n"
        self.scan({
            "a/shipping.md": front + "1. The gate is open, before 11:00 on a weekday.\n"
                                     "2. Change the label in all three places:\n   - the crate,\n   - the lid,\n   - the list.\n"
                                     "3. The clerk checks all three.\n",
            "b/shipping.md": front + "A shipment changes the label in three places: the crate, the lid and the list. "
                                     "The clerk checks all three.\n"})
        self.assertEqual(self.findings(True, revisions.SPAN_DETECTOR), [])
        [hidden] = self.findings(False, revisions.SPAN_DETECTOR)
        self.assertIn("retells", hidden["detail"]["hidden_because"])


class DenialTests(SubjectCase):
    SPEC = ("openapi: 3.0.0\ninfo:\n  title: plover-intake\n  version: 3.1.0\npaths:\n  /v1/crates:\n    post:\n"
            "      responses:\n        '201': {description: made}\n  /v1/crates/{crateId}:\n    get:\n"
            "      responses:\n        '200': {description: one}\n")

    def shown(self, sentence: str) -> int:
        code = {**repository(), "services/plover-intake/openapi.yaml": self.SPEC}
        self.scan({"faq.md": f"# Questions\n\n{sentence}\n"}, code)
        return len(self.findings(True, "conformance.endpoint"))

    def test_denying_another_call_does_not_excuse_this_one(self):
        self.assertEqual(self.shown("Call `POST /v1/crates/{crateId}/recall` on plover-intake. There is no `DELETE`."), 1)

    def test_denying_the_call_itself_does(self):
        self.assertEqual(self.shown("There is no `POST /v1/crates/{crateId}/recall` on plover-intake."), 0)


if __name__ == "__main__":
    unittest.main()
