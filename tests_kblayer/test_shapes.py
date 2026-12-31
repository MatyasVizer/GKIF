"""Shapes in which pages state owners, values, endpoints and settings (``kblayer.shapes``).

The names are invented for these tests. Every shape has cases beside it where nothing may be shown.
"""

from __future__ import annotations

import json
import unittest

from tests_kblayer.test_conformance_shapes import ShapesCase, harbour


def estate(staging: bool = False) -> dict[str, str]:
    """``harbour`` where quillfin now belongs to north, marblewick to south and osmund to east."""
    files = harbour()
    files[".github/CODEOWNERS"] = ("/quillfin/ @norvane/north\n/marblewick/ @norvane/south-eng\n"
                                   "/osmund/ @norvane/east\n")
    if not staging:
        files["deploy/staging/quillfin-settings.yaml"] = files["deploy/production/quillfin-settings.yaml"].replace(
            "harbour-production", "harbour-staging")
    files["osmund/app.py"] = "x = 1\n"
    files["deploy/production/osmund.yaml"] = files["deploy/production/marblewick.yaml"].replace(
        "marblewick", "osmund").replace("7020", "7030")
    return files


class Case(ShapesCase):
    def page(self, body: str, path: str = "page.md", files: dict[str, str] | None = None) -> None:
        self.scan(body + "\n", files or estate(), path)

    def sure(self) -> list[tuple[str, str, str]]:
        return self._brief(1)

    def check(self) -> list[tuple[str, str, str]]:
        return self._brief(2)

    def _brief(self, display: int) -> list[tuple[str, str, str]]:
        rows = self.conn.execute("SELECT detail_json FROM finding WHERE display = ?"
                                 " AND detector LIKE 'conformance.%'", (display,))
        details = [json.loads(row[0]) for row in rows]
        self.assertTrue(all(("to_check" in d) == (display == 2) for d in details))
        return sorted((d["service"], d["left"]["raw"], d["right"]["raw"]) for d in details)

    def silent(self, *bodies: str) -> None:
        for body in bodies:
            with self.subTest(body=body):
                self.page(body)
                self.assertEqual((self.sure(), self.check()), ([], []))


class OwnersTest(Case):
    def test_lists_of_services_per_team(self):
        for body in (
            "| Team | Handle | What they do | Services |\n|---|---|---|---|\n"
            "| South | `team-south` | berths | [quillfin](q.md), [marblewick](m.md) |",
            "South looks after quillfin and marblewick.",
            "## South\n\n- quillfin: the register\n- marblewick",
        ):
            with self.subTest(body=body):
                self.page(body)
                self.assertEqual([(s, there) for s, _, there in self.sure()], [("quillfin", "north")])

    def test_a_list_under_on_duty_and_a_label_that_says_whom_to_call(self):
        self.page("| on duty: South | quillfin, marblewick |\n|---|---|\n| on duty: East | osmund |")
        self.assertEqual([s for s, _, _ in self.sure()], ["quillfin"])
        self.page("# quillfin\n\n| Item | Value |\n|---|---|\n| Call | South Engineering |")
        self.assertEqual((self.sure(), [s for s, _, _ in self.check()]), ([], ["quillfin"]))

    def test_forms_of_a_team_name(self):
        for form in ("south-eng", "South Engineering", "South", "@norvane/south", "#south", "#south-help",
                     "south-eng@norvane.example"):
            with self.subTest(form=form):
                self.page(f"# quillfin\n\nIt belongs to {form}.")
                self.assertEqual([(s, there) for s, _, there in self.sure()], [("quillfin", "north")])

    def test_other_sentences(self):
        for body in ("South's quillfin is slow.", "quillfin and marblewick belong to South.",
                     "Among the South services: quillfin."):
            with self.subTest(body=body):
                self.page(body)
                self.assertEqual([s for s, _, _ in self.sure()], ["quillfin"])

    def test_a_team_that_only_a_page_names(self):
        self.page("# quillfin\n\n| | |\n|---|---|\n| Owner | West |", files=estate())
        self.assertEqual(self.check(), [("quillfin", "West", "north")])

    def test_whom_to_call_is_to_check(self):
        for body in ("# quillfin\n\nIf it fails, page South.", "Wake South Engineering when quillfin stops.",
                     "| Service | On call |\n|---|---|\n| quillfin | south-eng |",
                     "| Service | Escalate to |\n|---|---|\n| quillfin | South |"):
            with self.subTest(body=body):
                self.page(body)
                self.assertEqual((self.sure(), [s for s, _, _ in self.check()]), ([], ["quillfin"]))
                row = self.conn.execute("SELECT detail_json FROM finding WHERE display = 2").fetchone()
                self.assertEqual(json.loads(row[0])["to_check"],
                                 "the page says whom to call; the owner is north now")

    def test_nothing_to_show(self):
        self.silent("North looks after quillfin.", "South looks after marblewick.",
                    "South used to look after quillfin.", "Do not page South for quillfin.",
                    "| Team | Services |\n|---|---|\n| North | quillfin |\n| South | marblewick |",
                    "| Team | Calls |\n|---|---|\n| South | quillfin |",
                    "quillfin calls marblewick in the south of the harbour.", "| | |\n|---|---|\n| Owner | Jane Doe |")


class ValuesTest(Case):
    def test_caller_and_callee_columns(self):
        self.page("| Caller | Callee | Caller's limit | Callee's limit |\n|---|---|---|---|\n"
                  "| marblewick | quillfin | 10 s | 9 s |")
        self.assertEqual([s for s, _, _ in self.sure() + self.check()], ["quillfin"])

    def test_columns_with_unusual_heads(self):
        self.page("| Service | Budget |\n|---|---|\n| quillfin | 750ms |\n| marblewick | 5 s |")
        self.assertEqual((self.sure(), self.check()), ([], []))
        self.page("| Service | Wait |\n|---|---|\n| quillfin | 9 s |")
        self.assertEqual((self.sure(), [s for s, _, _ in self.check()]), ([], ["quillfin"]))
        self.page("| Service | Gives up |\n|---|---|\n| quillfin | 750ms |\n| osmund | 1 s |\n| marblewick | 2 s |")
        self.assertEqual(self.sure(), [])
        self.page("| Service | Where |\n|---|---|\n| quillfin | 7010 |\n| marblewick | 7020 |\n| osmund | 7099 |")
        self.assertEqual(self.sure(), [("osmund", "7099", "7030")])

    def test_columns_that_are_no_limits(self):
        self.silent("| Service | p99 latency |\n|---|---|\n| quillfin | 9 s |",
                    "| Service | Retention |\n|---|---|\n| quillfin | 90 s |",
                    "| Service | Stock |\n|---|---|\n| quillfin | 12 |")

    def test_on_call_sheet(self):
        rows = "| Code | Service | After | Remedy |\n|---|---|---|---|\n| E1 | quillfin | 750ms | restart |\n"
        self.page(rows + "| E2 | quillfin | 750ms | wait |\n| E3 | quillfin | 9 s | look |")
        self.assertEqual(self.sure(), [("quillfin", "9 s", "750ms")])
        self.silent(rows.replace("750ms", "9 s"))

    def test_values_in_brackets(self):
        self.page("quillfin (24 s) calls marblewick (4 s).")
        self.assertEqual(self.sure(), [("quillfin", "24 s", "750ms")])
        self.page("quillfin (8124) and marblewick (7020) listen on a port.")
        self.assertEqual(self.sure(), [("quillfin", "8124", "7010")])
        self.silent("quillfin (took 24 s) answered.", "quillfin (750ms) calls marblewick.")

    def test_two_environments(self):
        self.page("| Service | Prod / Staging |\n|---|---|\n| quillfin | 750ms / 9 s |", files=estate(staging=True))
        self.assertEqual([(s, a) for s, a, _ in self.sure() + self.check()], [("quillfin", "9 s")])
        self.page("| Service | Prod / Staging |\n|---|---|\n| quillfin | 750ms / 2 s |", files=estate(staging=True))
        self.assertEqual((self.sure(), self.check()), ([], []))

    def test_retries_in_words(self):
        for body in ("quillfin never retries a transfer.", "**Why does quillfin never retry?**",
                     "Why does quillfin not retry?", "Two services never retry: quillfin and marblewick.",
                     "# quillfin\n\nThe absence of retries is deliberate.",
                     "# quillfin\n\nIt makes no retries for the same reason.",
                     "| Service | Retries |\n|---|---|\n| quillfin | makes no calls |"):
            with self.subTest(body=body):
                self.page(body)
                self.assertIn(("quillfin", "no retries", "4 retries"), self.sure())
        self.page("# quillfin\n\nFailed calls are retried up to 6 times.")
        self.assertEqual(self.sure(), [("quillfin", "6 retries", "4 retries")])
        self.silent("quillfin does not retry failed writes.", "Callers never retry quillfin.",
                    "quillfin never retried in May.", "Why does marblewick not restart?",
                    "# quillfin\n\nFailed calls are retried up to 4 times.")

    def test_values_in_a_remedy(self):
        self.page("| Symptom | Remedy |\n|---|---|\n| quillfin is killed | Probably the 256Mi memory limit |")
        self.assertEqual(self.sure(), [("quillfin", "256Mi", "384 MiB")])
        self.page("quillfin stays within its 10-second budget.")
        self.assertEqual([(s, a) for s, a, _ in self.sure()], [("quillfin", "10-second")])
        self.page("The quillfin portal gives up after 14 s, while marblewick may work for 65 s.")
        self.assertEqual([(s, a) for s, a, _ in self.sure()], [("quillfin", "14 s")])


class EndpointsAndKeysTest(Case):
    def test_endpoints_in_tables(self):
        self.page("| Service | Endpoint | Success |\n|---|---|---|\n"
                  "| quillfin | `GET /api/v2/berths` | 200 |\n| | `GET /api/v2/berths/{berth_id}` | 200 |\n"
                  "| | `GET /api/v2/moorings` | 200 |")
        self.assertEqual([a for _, a, _ in self.sure() + self.check()], ["GET /api/v2/moorings"])

    def test_an_endpoint_in_a_table_about_all_services(self):
        self.page("# All services\n\n| Service | Endpoint |\n|---|---|\n| quillfin | `GET /api/v2/moorings` |")
        self.assertEqual([a for _, a, _ in self.sure() + self.check()], ["GET /api/v2/moorings"])

    def test_implied_endpoints_are_to_check(self):
        for body in ("# quillfin\n\n- `DELETE`: berths", "# quillfin\n\nOnly berths can be deleted.",
                     "# quillfin\n\nCancelling is a `POST` to a sub-path."):
            with self.subTest(body=body):
                self.page(body)
                self.assertEqual((self.sure(), [s for s, _, _ in self.check()]), ([], ["quillfin"]))
        self.silent("# quillfin\n\nOnly drafts can be deleted.", "# quillfin\n\nBerths cannot be deleted.")

    def test_a_setting_under_an_old_name(self):
        self.page("| Service | Symptom | Remedy |\n|---|---|---|\n| quillfin | slow | raise `HTTP_SEARCH_TIMEOUT` |")
        self.assertEqual(self.sure(), [("quillfin", "HTTP_SEARCH_TIMEOUT", "BERTH_SEARCH_TIMEOUT")])
        self.silent("| Service | Remedy |\n|---|---|\n| quillfin | raise `BERTH_SEARCH_TIMEOUT` |")


if __name__ == "__main__":
    unittest.main()
