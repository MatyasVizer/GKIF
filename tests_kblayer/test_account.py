"""The account of every line: what agrees, differs, is to check and was not checked (``kblayer.account``)."""

from __future__ import annotations

import contextlib
import io
import json
import unittest

from kblayer import account, api, cli, conformance, verdicts
from tests_kblayer.test_conformance import HEAD, ConformanceCase

PAGE = HEAD + """\
# Order service (shop-orders)

| Item | Value |
|---|---|
| Port | 8100 |
| Owner | Rental Desk |
| Warm-up | 4 s |
| Timeout | 30 s |

shop-ledger and shop-mail are served on port 9999.
"""
#: One value of the passage is compared and agrees; the other two are compared with nothing.
PARTIAL = HEAD + """\
# Order service (shop-orders)

| Item | Value |
|---|---|
| Port | 8100 |
| Owner | Rental Desk |
| Warm-up | 11 s |
"""


class AccountCase(ConformanceCase):
    def setUp(self) -> None:
        super().setUp()
        self.scan({"page.md": PAGE, "partial.md": PARTIAL})
        self.wiki = self.conn.execute("SELECT root_id FROM root WHERE label = 'wiki'").fetchone()[0]

    def check(self, path: str, lines: str | None = None) -> dict:
        item = {"path": path} if lines is None else {"path": path, "lines": lines}
        [entry] = api.check(self.conn, [item])["items"]
        return entry

    def states(self, path: str) -> dict[tuple[int, str], str]:
        return {(e["line"], e["value"]): e["state"] for e in account.rows_of_page(self.conn, self.wiki, path)}


class EveryLineTest(AccountCase):
    def test_every_value_has_one_state(self):
        self.assertEqual(self.states("page.md"), {
            (10, "8100"): "agrees", (11, "Rental Desk"): "not checked", (12, "4 s"): "not checked",
            (13, "30 s"): "differs", (15, "9999"): "not checked",
            (15, "shop-ledger"): "not checked", (15, "shop-mail"): "not checked"})

    def test_a_line_that_no_rule_knows_is_never_silent(self):
        """The safety net: whatever the wording, a line about other services, a team, retries or a deletion has an entry."""
        lines = {"Trouble with shop-mail and shop-ledger spreads to this service.": ["shop-ledger", "shop-mail"],
                 "The absence of retries is deliberate here.": ["The absence of retries"], "Orders can be deleted while they are open.": ["can be deleted"],
                 "- `DELETE`: orders and drafts.": ["DELETE"], "See also [shop-mail](m.md).": [],
                 "It never retries, because a letter sent twice annoys people.": ["never retries", "twice"],
                 "There is no `DELETE`; a letter is the way to undo an order.": ["DELETE", "to undo"], "The office opens early.": []}
        body = "# Order service (shop-orders)\n\n" + "\n\n".join(lines) + "\n"
        self.scan({"net.md": HEAD + body})
        entries = account.rows_of_page(self.conn, self.wiki_root(), "net.md")
        text = (HEAD + body).split("\n")
        for line, wanted in lines.items():
            with self.subTest(line):
                here = [entry for entry in entries if entry["line"] == text.index(line) + 1]
                self.assertEqual(sorted(entry["value"].strip("`") for entry in here), sorted(one.strip("`") for one in wanted))
                self.assertTrue(all(entry["state"] != "agrees" for entry in here), here)

    def wiki_root(self) -> int:
        return self.conn.execute("SELECT root_id FROM root WHERE label = 'wiki'").fetchone()[0]

    def test_a_row_in_words_is_not_silent(self):
        table = "# Faults\n\n| Fault | Who notices |\n|---|---|\n| shop-mail slow | orders wait, directly and through the till |\n"
        self.scan({"row.md": HEAD + table})
        [entry] = account.rows_of_page(self.conn, self.wiki_root(), "row.md")
        self.assertEqual((entry["value"], entry["service"], entry["state"]),
                         ("orders wait, directly and through the till", "shop-mail", "not checked"))

    def test_a_row_about_an_unknown_service(self):
        """The first name that the sources know need not be what the row is about."""
        table = "# Alarms\n\n| Alarm | Service | Look first at |\n|---|---|---|\n| late | shop-tills | shop-mail |\n| full | shop-ledger | nothing |\n"
        self.scan({"alarms.md": HEAD + table})
        entries = [(entry["value"], entry["service"], entry["state"]) for entry in account.rows_of_page(self.conn, self.wiki_root(), "alarms.md")]
        self.assertIn(("shop-mail", "", "not checked"), entries)

    def test_what_the_sources_do_not_know_is_named(self):
        """An owner, a caller or a setting that no source holds is where "not checked" is needed most."""
        body = ("# Things\n\n| Service | Squad | Is called by | Notes |\n|---|---|---|---|\n| shop-orders | Zebra | the tills | busy in May |\n\n"
                "- Owner: Zebra\n\nAll three callers wait for it.\n\nPrices come from the pricing service.\n\nRaise `order-save-patience` first.\n")
        self.scan({"unknown.md": HEAD + body})
        entries = {(entry["value"], entry["kind"]): entry["state"] for entry in account.rows_of_page(self.conn, self.wiki_root(), "unknown.md")}
        for wanted in (("Zebra", "owner"), ("the tills", "calls"), ("All three callers", "calls"), ("the pricing service", "calls"),
                       ("order-save-patience", "setting")):
            with self.subTest(wanted):
                self.assertEqual(entries.get(wanted), "not checked", entries)
        self.assertNotIn("busy in May", {value for value, _ in entries})

    def test_a_list_that_lacks_a_known_call_does_not_agree(self):
        files = {"shop-orders/settings.toml": '[default.services]\nshop-mail = "http://shop-mail:80"\nshop-ledger = "http://shop-ledger:80"\n'}
        self.scan({"list.md": HEAD + "# Order service (shop-orders)\n\nIt calls shop-mail and the outside agency.\n"}, files=files)
        states = {entry["state"] for entry in account.rows_of_page(self.conn, self.wiki_root(), "list.md") if entry["kind"] == "calls"}
        self.assertNotIn("agrees", states)
        self.assertTrue(states)

    def test_an_undecided_statement_has_its_reason(self):
        reasons = {e["value"]: e["reason"] for e in account.rows_of_page(self.conn, self.wiki, "page.md")}
        self.assertEqual(reasons["9999"], "the sentence names several services")
        self.assertEqual(reasons["Rental Desk"], "no recognisable team name")
        self.assertEqual(reasons["4 s"], account.NOT_RECOGNISED)

    def test_one_match_of_three_values_is_no_match(self):
        entry = self.check("partial.md")
        self.assertEqual(entry["verdict"], "UNVERIFIED")
        self.assertIn("1 of 3 values agree", entry["reasons"][0]["text"])
        self.assertIn("11 s", entry["not_checked"])
        self.assertEqual(entry["agree"], 1)

    def test_the_line_asked_for_was_not_compared(self):
        """The worst case: it differs from what is true, nothing compared it, the block has a match."""
        entry = self.check("partial.md", "12")
        self.assertEqual(entry["verdict"], "UNVERIFIED")
        self.assertIn("11 s", entry["not_checked"])
        self.assertNotIn("agree", entry)

    def test_a_line_is_judged_alone_and_the_rest_is_mentioned(self):
        entry = self.check("page.md", "10")
        self.assertEqual(entry["verdict"], "VALUES_MATCH_SOURCE")
        self.assertIn("docker-compose.yml:4", entry["agree"])
        self.assertIn("line 13", entry["elsewhere"])
        self.assertNotIn("30 s", json.dumps(entry["reasons"]))

    def test_the_differing_line_is_judged(self):
        entry = self.check("page.md", "13")
        self.assertEqual(entry["verdict"], "DIFFERS_FROM_SOURCE")
        self.assertNotIn("elsewhere", entry)

    def test_a_line_without_values_is_no_match(self):
        self.assertEqual(self.check("page.md", "8")["verdict"], "UNVERIFIED")

    def test_a_number_beside_compared_names_is_not_taken_along(self):
        self.scan({"calls.md": HEAD + "# Order service (shop-orders)\n\n| Item | Value |\n|---|---|\n"
                               "| Calls | shop-ledger, shop-mail (7 s) |\n"})
        states = self.states("calls.md")
        self.assertEqual(states[10, "7 s"], "not checked")
        self.assertEqual(self.check("calls.md", "10")["verdict"], "UNVERIFIED")

    def test_what_is_no_statement_is_left_out(self):
        self.scan({"more.md": HEAD + "# Order service (shop-orders)\n\n1. See section 4.2 and RFC 7231.\n"
                              "2. Changed on 2026-11-02 at 10:15.\n\n```json\n{\"port\": 9999}\n```\n"})
        self.assertEqual(self.states("more.md"), {})


class UseTest(AccountCase):
    def insert_to_check(self) -> None:
        """A probable difference as ``conformance`` stores it: ``display`` 2 with the reason in the detail."""
        [row] = self.conn.execute("SELECT * FROM finding WHERE left_hash IN (SELECT body_hash FROM account"
                                  " WHERE path = 'page.md') AND display = 1").fetchall()
        detail = json.loads(row["detail_json"])
        detail["to_check"] = "the key may be another one"
        self.conn.execute("UPDATE finding SET display = 2, detail_json = ? WHERE finding_id = ?",
                          (json.dumps(detail), row["finding_id"]))
        self.conn.commit()

    def test_to_check_is_no_difference_and_no_match(self):
        self.insert_to_check()
        entry = self.check("page.md", "13")
        self.assertEqual(entry["verdict"], "UNVERIFIED")
        self.assertIn("the key may be another one", entry["to_check"])

    def test_facts_give_the_three_lists(self):
        [block] = api.facts(self.conn, "shop-orders", "timeout")["facts"]
        self.assertEqual([p["value"] for p in block["pages_that_differ"]], ["30 s"])
        self.assertIn("4 s", [p["value"] for p in block["pages_not_checked"]])
        self.assertIn("11 s", [p["value"] for p in block["pages_not_checked"]])
        self.insert_to_check()
        [block] = api.facts(self.conn, "shop-orders", "timeout")["facts"]
        self.assertNotIn("pages_that_differ", block)
        self.assertEqual([p["value"] for p in block["pages_to_check"]], ["30 s"])

    def test_a_note_names_differences_then_what_was_not_checked(self):
        text = api.note(self.conn, {"path": "page.md"})["text"]
        self.assertLess(text.index("Line 13:"), text.index("not checked: "))
        self.assertLessEqual(len(text), 2000)
        self.insert_to_check()
        text = api.note(self.conn, {"path": "page.md"})["text"]
        self.assertLess(text.index("to check: "), text.index("not checked: "))
        self.assertIn("not checked: ", api.note(self.conn, {"path": "partial.md"})["text"])

    def test_a_search_hit_says_which_lines(self):
        hits = api.find(self.conn, "Warm-up")["hits"]
        self.assertTrue(all("not_checked" in hit for hit in hits if hit["path"].endswith(".md")), hits)

    def test_totals(self):
        self.assertEqual(api.status(self.conn)["statements"],
                         "10 statements on 2 pages: 2 agree, 1 differ, 0 to check, 7 not checked")
        self.assertEqual(len(account.listing(self.conn, "wiki/partial.md")), 2)
        self.assertEqual(len(account.listing(self.conn)), 7)

    def test_the_command_lists_what_is_open(self):
        self.conn.commit()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(cli.main(["unchecked", "partial.md", "--state", str(self.state)]), 0)
        self.assertIn("wiki/partial.md:12: not checked: '11 s'", out.getvalue())

    def test_a_long_list_is_cut_and_says_so(self):
        rows = "".join(f"| Wait {n} | {n + 100} s |\n" for n in range(400))
        self.scan({"long.md": f"{HEAD}# Order service (shop-orders)\n\n| Item | Value |\n|---|---|\n{rows}"})
        result = api.check(self.conn, [{"path": "long.md"}])
        self.assertLessEqual(len(json.dumps(result, ensure_ascii=False)), api.CHECK_CAP)
        self.assertIn("more place", result["items"][0]["not_checked"])
        self.assertLessEqual(len(api.note(self.conn, {"path": "long.md"})["text"]), api.NOTE_CAP)


if __name__ == "__main__":
    unittest.main()
