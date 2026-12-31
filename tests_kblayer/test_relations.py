"""Relations between services that pages state in other shapes than "Calls: a, b"."""

from __future__ import annotations

import json

from kblayer import conformance, pipeline, verdicts
from tests_kblayer.helpers import TempCase


def compose(calls: dict[str, list[str]], extra: str = "") -> str:
    lines = ["services:"]
    for index, (name, called) in enumerate(calls.items()):
        lines += [f"  {name}:", f"    image: acme/{name}", f"    ports: ['{8000 + index}:{8000 + index}']"]
        if called:
            lines.append("    environment:")
            for one in called:
                lines.append(f"      {one.upper()}_ADDR: http://{one}:{8000 + list(calls).index(one)}")
    return "\n".join(lines) + "\n" + extra


#: ostrel calls quillfin now; thornby calls only marblewick, no longer quillfin.
CALLS = {
    "quillfin": ["osmund", "pennant"], "osmund": [], "pennant": [], "ostrel": ["quillfin"],
    "thornby": ["marblewick"], "marblewick": ["quillfin"],
}


class RelationCase(TempCase):
    def page(self, body: str, title: str = "quillfin", calls: dict | None = None, name: str = "page.md") -> dict:
        roots = [self.make_root("repos/app", {"docker-compose.yml": compose(calls or CALLS),
                                             **{f"services/{one}/README.md": "# x\n" for one in calls or CALLS}}),
                 self.make_root("wiki", {name: f"# {title}\n\n{body}\n"})]
        self.assertTrue(pipeline.run(self.state, roots)["ok"])
        self.conn = self.index()
        self.result = conformance.run(self.conn)
        self.conn.commit()
        return self.result

    def found(self) -> list[tuple[int, str, str]]:
        """(level, what the page says, what the source says), certain first."""
        found = []
        for row in self.conn.execute("SELECT * FROM finding WHERE detector = 'conformance.dependencies' AND display > 0"):
            detail = json.loads(row["detail_json"])
            self.assertEqual(row["display"] == 2, "to_check" in detail)
            found.append((row["display"], detail["left"]["raw"], detail["right"]["raw"]))
        return sorted(found)

    def shown(self, body: str, title: str = "quillfin", calls: dict | None = None) -> list[tuple[int, str]]:
        self.page(body, title, calls)
        return [(level, here) for level, here, _ in self.found()]

    def nothing(self, *bodies: str, title: str = "quillfin") -> None:
        for body in bodies:
            with self.subTest(body):
                self.assertEqual(self.shown(body, title), [])


MISSING_OSTREL = (1, "no caller ostrel")


class CalledByTest(RelationCase):
    def test_column_heads(self):
        for head in ("Called by", "Callers", "Used by", "Who calls it"):
            with self.subTest(head):
                self.assertEqual(self.shown(f"| Service | {head} |\n|---|---|\n| quillfin | marblewick |", "Services"),
                                 [MISSING_OSTREL])

    def test_upstream_is_ambiguous(self):
        self.assertEqual(self.shown("| Service | Upstream |\n|---|---|\n| quillfin | marblewick |", "Services"),
                         [(2, "no caller ostrel")])
        self.assertEqual(self.shown("| Service | Upstream | Downstream |\n|---|---|---|\n| quillfin | marblewick | osmund, pennant |", "Services"),
                         [MISSING_OSTREL])
        self.nothing("| Service | Upstream |\n|---|---|\n| quillfin | osmund, pennant |", title="Services")

    def test_a_caller_that_no_longer_calls(self):
        self.assertEqual(self.shown("- Called by [marblewick](m.md), [ostrel](o.md) and [thornby](t.md)."),
                         [(1, "caller thornby")])
        # Nothing shows what osmund calls, so its place in the list cannot be decided for certain.
        self.assertEqual(self.shown("- Called by marblewick, ostrel and osmund."), [(2, "caller osmund")])

    def test_wordings(self):
        for body in ("- Called by [marblewick](m.md).", "It is called by marblewick.", "Called by: marblewick",
                     "quillfin is called by marblewick.", "Its callers are marblewick.", "Callers of quillfin: marblewick.",
                     "Only marblewick calls quillfin.", "## Called by\n\n- [marblewick](m.md)",
                     "## Callers\n\n| Service | Why |\n|---|---|\n| marblewick | orders |",
                     "It is called by:\n\n- marblewick", "One service calls quillfin: marblewick.",
                     "It has one caller: marblewick."):
            with self.subTest(body):
                self.assertEqual(self.shown(body)[-1:], [MISSING_OSTREL])

    def test_all_call_it_and_counts(self):
        self.assertEqual(self.shown("thornby, marblewick and osmund all call it."),
                         [(1, "caller thornby"), (1, "no caller ostrel"), (2, "caller osmund")])
        self.assertEqual(self.shown("Three services call quillfin: marblewick, ostrel and thornby."), [(1, "caller thornby")])
        self.assertEqual(self.shown("One service calls quillfin."), [(2, "no caller marblewick, ostrel")])

    def test_no_service_calls_it(self):
        for body in ("No service calls it.", "Nothing calls quillfin.", "It has no callers.", "It is not called by any service."):
            with self.subTest(body):
                self.assertEqual(self.shown(body), [(1, "no caller marblewick, ostrel")])

    def test_running_text(self):
        self.assertEqual(self.shown("marblewick and osmund call it."), [(2, "caller osmund"), (2, "no caller ostrel")])

    def test_nothing_to_show(self):
        self.nothing("- Called by marblewick and ostrel.", "Called by: marblewick, ostrel",
                     "It is called by services such as marblewick.", "Called by (among others) marblewick.",
                     "It is mainly called by marblewick.", "For example, marblewick calls it.",
                     "It was called by thornby.", "It is no longer called by thornby.",
                     "It must not be called by thornby.", "thornby must never call it.",
                     "## Not allowed\n\nCalled by thornby.", "## History\n\nCalled by thornby.",
                     "## Main callers\n\n- marblewick", "When it is called by marblewick, it answers.",
                     "ostrel calls it.", "| Service | Must not be called by |\n|---|---|\n| quillfin | thornby |")

    def test_undecided_is_recorded_with_its_line(self):
        self.page("Intro.\n\nCalled by the batch people.\n\n| Service | Called by |\n|---|---|\n| quillfin | the batch people |")
        self.assertEqual([one["line"] for one in self.result["undecided"] if one["check"] == "dependencies"], [5, 9])

    def test_level_two_is_not_counted_as_shown(self):
        result = self.page("marblewick and osmund call it.")
        self.assertEqual((result["shown"], result["to_check"]), (0, 2))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM finding WHERE display = 1").fetchone()[0], 0)


class OwnListTest(RelationCase):
    def test_first_sentence_of_a_section_is_the_list(self):
        for heading in ("Dependencies", "Calls", "Neighbours"):
            with self.subTest(heading):
                self.assertEqual(self.shown(f"## {heading}\n\nIt calls [osmund](o.md)."), [(1, "no pennant")])

    def test_elsewhere_to_check(self):
        self.assertEqual(self.shown("quillfin calls osmund."), [(2, "no pennant")])

    def test_bulleted_list(self):
        self.assertEqual(self.shown("## Dependencies\n\n- [osmund](o.md) keeps the books\n- PostgreSQL"), [(1, "no pennant")])
        self.assertEqual(self.shown("It calls:\n\n- osmund"), [(1, "no pennant")])

    def test_empty_lists(self):
        for body in ("It makes no calls.", "It calls nobody.", "It has no dependencies.", "quillfin calls no other service.",
                     "It does not call any other service."):
            with self.subTest(body):
                self.assertEqual(self.shown(body), [(1, "no osmund, pennant")])

    def test_nothing_to_show(self):
        self.nothing("It calls osmund to keep the books.", "It calls osmund and pennant.", "It also calls osmund.",
                     "It calls services such as osmund.", "It makes no calls to the database.",
                     "It does not call thornby.", "It called osmund.",
                     "## Dependencies\n\n- mainly osmund", "## Main dependencies\n\n- osmund",
                     "## Dependencies\n\n- osmund\n- pennant",
                     "It calls osmund.\n\n| Item | Value |\n|---|---|\n| Calls | osmund, pennant |")

    def test_a_service_without_calls(self):
        self.nothing("It calls nobody.", title="osmund")


class NeighbourTest(RelationCase):
    def test_column(self):
        table = "| Service | Symptom | Then check |\n|---|---|---|\n| quillfin | slow | {} |"
        self.assertEqual(self.shown(table.format("osmund"), "On call"), [(2, "no pennant")])
        self.assertEqual(self.shown(table.format("osmund, pennant"), "On call"), [])
        # thornby is no neighbour, neither in the sources nor elsewhere on the page.
        self.assertEqual(self.shown(table.format("thornby"), "On call"), [])
        self.assertTrue(self.result["undecided"])

    def test_a_name_that_is_no_longer_called(self):
        self.assertEqual(self.shown("It calls quillfin and marblewick.\n\nCheck quillfin and marblewick.", "thornby"),
                         [(1, "quillfin"), (2, "quillfin")])

    def test_check_sentence(self):
        self.assertEqual(self.shown("Check that osmund and marblewick are healthy.",
                                    calls={**CALLS, "quillfin": ["osmund", "pennant", "marblewick"]}), [(2, "no pennant")])
        self.nothing("Check that osmund and pennant are healthy.", "Check osmund.", "Do not check osmund and thornby.")


class ByContentTest(RelationCase):
    """A column of services is what it holds, whatever its head says."""
    CALLS = {"quillfin": ["osmund", "pennant", "marblewick"], "ostrel": ["quillfin", "osmund"], "marblewick": ["quillfin"],
             "osmund": [], "pennant": []}

    def test_a_column_of_callees(self):
        table = "| Alarm | Service | {} |\n|---|---|---|\n| A1 | quillfin | osmund, pennant |\n| A2 | ostrel | quillfin, osmund |"
        for head in ("Start with", "Suspects", "Then"):
            with self.subTest(head):
                self.assertEqual(self.shown(table.format(head), "Night sheet", self.CALLS), [(2, "no marblewick")])
        for head in ("Must not call", "Before the move", "Never"):
            with self.subTest(head):
                self.assertEqual(self.shown(table.format(head), "Night sheet", self.CALLS), [])

    def test_a_column_of_callers(self):
        table = "| Down | Directly affected |\n|---|---|\n| quillfin | ostrel |\n| osmund | quillfin, ostrel |"
        self.assertEqual(self.shown(table, "When something is down", self.CALLS), [(2, "no caller marblewick")])

    def test_a_list_of_what_is_forbidden(self):
        for lead, wanted in (("Two calls are forbidden:", []), ("It must never call:", []), ("It calls:", [(1, "osmund, pennant")])):
            with self.subTest(lead):
                body = f"## Dependencies\n\n{lead}\n\n- [osmund](osmund.md), because of the price;\n- [pennant](pennant.md)."
                self.assertEqual([one for one in self.shown(body, "marblewick", self.CALLS) if "osmund" in one[1]], wanted)

    def test_too_little_says_nothing(self):
        self.assertEqual(self.shown("| Service | Friends |\n|---|---|\n| quillfin | osmund, pennant |", "People", self.CALLS), [])
        self.assertEqual(self.shown("| Service | Twin |\n|---|---|\n| quillfin | ostrel |\n| osmund | pennant |\n| pennant | osmund |",
                                    "Pairs", self.CALLS), [])


class UnwrittenCallsTest(RelationCase):
    def test_no_call_is_news_only_where_calls_are_written(self):
        """Many repositories keep the calls in code: then a service without a call says nothing."""
        body = "| Service | Calls |\n|---|---|\n| osmund | pennant |"
        few = {"quillfin": [], "ostrel": [], "marblewick": [], "osmund": [], "pennant": []}
        self.assertEqual(self.shown(body, "Services", few), [])
        self.assertEqual(self.shown(body, "Services", {**few, "quillfin": ["osmund"], "ostrel": ["osmund"]}), [(2, "pennant")])


class ConfigTest(RelationCase):
    def test_keys_of_addresses(self):
        table = "| Service | Settings |\n|---|---|\n| quillfin | {} |"
        self.assertEqual(self.shown(table.format("`OSMUND_ADDR`"), "Settings"), [(1, "no a key for pennant")])
        self.assertEqual(self.shown(table.format("`OSMUND_ADDR`, `PENNANT_ADDR`, `THORNBY_ADDR`"), "Settings"),
                         [(2, "a key for thornby")])
        self.assertEqual(self.shown(table.format("`OSMUND_ADDR`, `PENNANT_ADDR`, `MARBLEWICK_ADDR`"), "Settings"),
                         [(1, "a key for marblewick")])
        self.assertEqual(self.shown(table.format("`OSMUND_ADDR`, `PENNANT_ADDR`"), "Settings"), [])
        self.assertEqual(self.shown(table.format("`OSMUND_ADDR` and others"), "Settings"), [])

    def test_several_services_in_a_row(self):
        self.assertEqual(self.shown("| Services | Settings |\n|---|---|\n| ostrel, marblewick | `THORNBY_ADDR` |", "Settings"),
                         [(1, "no a key for quillfin"), (1, "no a key for quillfin"),
                          (2, "a key for thornby"), (2, "a key for thornby")])


class TableShapeTest(RelationCase):
    def test_rows_that_continue(self):
        table = "| Service | Calls |\n|---|---|\n| quillfin | osmund |\n| | pennant |\n| ostrel | quillfin |"
        self.assertEqual(self.shown(table, "Calls"), [])
        self.assertEqual(self.shown(table.replace("| | pennant |\n", "| | thornby |\n"), "Calls"),
                         [(1, "no pennant"), (1, "thornby")])

    def test_several_services_in_a_cell(self):
        self.assertEqual(self.shown("| Service | Calls |\n|---|---|\n| ostrel, marblewick | quillfin, thornby |", "Calls"),
                         [(2, "thornby"), (2, "thornby")])

    def test_caller_and_callee(self):
        rows = "| Caller | Callee |\n|---|---|\n| quillfin | osmund |\n| | pennant |\n| ostrel | quillfin |\n| thornby | quillfin |"
        # An estate map: thornby is drawn, and its call of marblewick is not.
        self.assertEqual(self.shown(rows, "Calls"), [(1, "quillfin"), (2, "no marblewick")])


class DiagramTest(RelationCase):
    def fence(self, body: str, language: str = "mermaid") -> str:
        return f"```{language}\n{body}\n```"

    def test_mermaid(self):
        for body in ("graph TD\n  quillfin --> osmund\n  quillfin --> thornby\n  pennant",
                     "flowchart LR\n  Q[quillfin] -->|http| O[\"osmund\"]\n  Q --> T(thornby)\n  P[pennant]",
                     "graph TD\n  subgraph app\n    quillfin --> osmund & thornby\n  end\n  pennant",
                     "graph LR\n  quillfin -- books --> osmund\n  quillfin ==> thornby\n  pennant"):
            with self.subTest(body):
                self.assertEqual(self.shown(self.fence(body)), [(1, "no pennant"), (1, "thornby")])

    def test_chain_and_an_estate_map(self):
        body = "graph LR\n  ostrel --> quillfin --> osmund\n  marblewick --> quillfin\n  quillfin --> pennant\n  thornby --> marblewick"
        self.assertEqual(self.shown(f"## Call map\n\n{self.fence(body)}", "Estate"), [])
        self.assertEqual(self.shown(f"## Call map\n\n{self.fence(body.replace('quillfin --> pennant', 'pennant'))}", "Estate"),
                         [(1, "no pennant")])

    def test_callee_not_drawn(self):
        self.assertEqual(self.shown(self.fence("graph TD\n  quillfin --> osmund\n  quillfin --> thornby")),
                         [(1, "thornby"), (2, "no pennant")])

    def test_callers_of_the_page(self):
        body = "graph TD\n  marblewick --> quillfin\n  thornby --> quillfin\n  ostrel"
        self.assertEqual(self.shown(self.fence(body)), [(1, "no caller ostrel"), (1, "quillfin")])

    def test_dot_plantuml_and_arrows(self):
        for body in (self.fence('digraph G {\n  q [label="quillfin"];\n  q -> osmund -> pennant;\n  q -> thornby [label="http"];\n  pennant;\n}', "dot"),
                     self.fence('@startuml\ncomponent "quillfin" as Q\nQ --> [osmund]\n[thornby] <-- Q : http\n[pennant]\n@enduml', "plantuml"),
                     "quillfin \u2192 osmund, thornby\n\npennant",
                     self.fence("quillfin -> osmund\nquillfin -> thornby", "text")):
            with self.subTest(body):
                self.assertIn((1, "thornby"), self.shown(body))

    def test_nothing_to_show(self):
        self.nothing(self.fence("graph TD\n  quillfin --> osmund\n  quillfin --> pennant\n  quillfin --x thornby"),
                     self.fence("graph TD\n  quillfin --> osmund\n  quillfin --> pennant\n  quillfin -->|must not call| thornby"),
                     "## Not allowed\n\n" + self.fence("graph TD\n  quillfin --> thornby"),
                     "## Target state\n\n" + self.fence("graph TD\n  quillfin --> thornby"),
                     self.fence("graph TD\n  quillfin --- thornby"),
                     self.fence("let x = quillfin -> thornby;", "rust"),
                     "quillfin was renamed: quillfin \u2192 thornby.")

    def test_reply_and_dashed(self):
        self.assertEqual(self.shown(self.fence("sequenceDiagram\n  ostrel->>quillfin: get\n  quillfin-->>ostrel: done\n  thornby->>quillfin: get")),
                         [(2, "quillfin")])
        self.assertEqual(self.shown(self.fence("graph TD\n  quillfin -.-> thornby")), [(2, "thornby")])
        self.assertEqual(self.shown(self.fence("graph TD\n  osmund --> quillfin")), [(2, "quillfin")])


class EnvironmentTest(RelationCase):
    def test_calls_of_one_environment(self):
        files = {"deploy/production/docker-compose.yml": compose({"quillfin": [], "osmund": [], "ostrel": ["quillfin"]}),
                 "deploy/staging/docker-compose.yml": compose({"quillfin": [], "osmund": ["quillfin"], "ostrel": []})}
        roots = [self.make_root("repos/app", files),
                 self.make_root("wiki", {"page.md": "# quillfin\n\n## Production\n\nCalled by ostrel.\n"})]
        self.assertTrue(pipeline.run(self.state, roots)["ok"])
        self.conn = self.index()
        conformance.run(self.conn)
        self.assertEqual(self.found(), [])


class VerdictTest(RelationCase):
    def test_reason_text(self):
        self.page("Called by marblewick.")
        row = self.conn.execute("SELECT * FROM finding WHERE detector = 'conformance.dependencies'").fetchone()
        self.assertIn("no caller ostrel", verdicts._reason_text(self.conn, row["type"], json.loads(row["detail_json"]), False))


class OrdinaryWordTest(RelationCase):
    """A service may be named like an ordinary word."""

    CALLS = {"orders": [], "payments": ["orders"], "search": []}

    def test_words_in_running_text_are_no_callers(self):
        for body in ("Ask the team before you call it: search the logs first.",
                     "Customers call about payments.", "Check payments and search."):
            with self.subTest(body):
                self.assertEqual(self.shown(body, "orders", self.CALLS), [])

    def test_a_list_still_counts(self):
        self.assertEqual(self.shown("- Called by search.", "orders", self.CALLS),
                         [(1, "no caller payments"), (2, "caller search")])

    def test_a_column_of_keys_named_key(self):
        self.assertEqual(self.shown("| Service | Key |\n|---|---|\n| quillfin | `OSMUND_ADDR` |", "Settings"),
                         [(1, "no a key for pennant")])
