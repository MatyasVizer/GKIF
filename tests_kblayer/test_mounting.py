"""Mounting, reading by the agent itself, and the overlay. All names are invented.

The installer is replaced everywhere: no test here writes hooks or a server entry.
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import unittest
from pathlib import Path
from unittest import mock

from kblayer import api, cli, mount, overlay, reading_loop, readings
from tests_kblayer.test_assisted import CARD, AssistedCase

PAGE = "# quillfin\n\n- Port: 7400\n"


class LoopCase(AssistedCase):
    def files(self) -> None:
        self.build({"cards/quillfin.card": CARD}, {"quillfin.md": PAGE})

    def give(self, *lines: dict | str, reader: str = "reader one") -> dict:
        text = "\n".join(line if isinstance(line, str) else json.dumps(line) for line in lines)
        return api.read_submit(self.conn, text, reader)

    def read_all(self) -> int:
        """Close every unread file as a reader would who finds nothing in it."""
        rounds = 0
        while "packet" in (answer := api.read_next(self.conn)):
            packet = answer["packet"]
            self.give({"file": packet["file"], "sha256": packet["sha256"], "read": True})
            rounds += 1
        return rounds


class ReadNextTest(LoopCase):
    def test_sources_come_first_with_the_task_and_then_pages(self):
        self.files()
        first = api.read_next(self.conn)
        self.assertEqual(first["left"], {"sources": 3, "pages": 1})
        self.assertIn("# Reading files", first["instructions"])
        self.assertIn("kb_read_submit", first["instructions"])
        self.assertIn("kb_read_submit", first["hand_in"])
        self.assertIn(first["packet"]["id"], first["hand_in"])
        self.assertIn("thornby", first["services"])
        self.assertEqual((first["packet"]["file"], first["packet"]["kind"]), ("estate:cards/quillfin.card", "source"))
        self.assertTrue(first["packet"]["text"].startswith("1| == quillfin ==\n2| minded by: ash-crew"))
        self.assertEqual(first.unlisted_paths, ("cards/quillfin.card",))
        self.assertEqual(self.read_all(), 4)
        last = api.read_next(self.conn)
        self.assertEqual(last["left"], {"sources": 0, "pages": 0})
        self.assertIn("mount", last["message"])
        self.assertNotIn("instructions", last)
        self.assertIn("instructions true", api.read_next(self.conn, instructions=True)["instructions"])
        self.assertIn("instructions", api.read_next(self.conn, instructions=True))

    def test_groups_and_several_readers(self):
        self.files()
        self.assertEqual(api.read_next(self.conn, "page")["packet"]["file"], "wiki:quillfin.md")
        seen = {api.read_next(self.conn, "source", skip=number)["packet"]["file"] for number in range(3)}
        self.assertEqual(len(seen), 3)
        self.assertNotIn("packet", api.read_next(self.conn, "source", skip=3))
        with self.assertRaises(ValueError):
            api.read_next(self.conn, "all")

    def test_a_long_file_comes_in_parts_without_a_gap(self):
        body = "".join(f"key_{number}: {'v' * 60}\n" for number in range(1500))
        self.build({"cards/a.yaml": body}, {})
        numbers, at = [], 1
        while True:
            answer = api.read_next(self.conn, from_line=at)
            self.assertEqual(answer["packet"]["file"], "estate:cards/a.yaml")
            self.assertLess(len(json.dumps(answer["packet"])), 2 * reading_loop.PART_CHARS)
            numbers += [int(line.split("|")[0]) for line in answer["packet"]["text"].split("\n")]
            if "continue_with" not in answer:
                break
            at = answer["continue_with"]["from_line"]
        self.assertEqual(numbers, list(range(1, 1501)))

    def test_without_a_scan(self):
        self.assertIn("scanned", api.read_next(self.index())["message"])


class SubmitTest(LoopCase):
    def test_every_line_gets_its_outcome_and_a_refused_one_can_be_corrected(self):
        self.files()
        good = self.fact(3, "ears on 7411", "port", "7411")
        answer = self.give(good, self.fact(4, "patience ~ 901", "timeout", "901", unit="ms"), "no json",
                           self.fact(4, "patience ~ 900", "timeout", "900"))
        self.assertEqual((answer["accepted"], answer["refused"], [one["line"] for one in answer["understood"]]), (1, 3, [1]))
        self.assertEqual([(one["line"], one["reason"]) for one in answer["refused_lines"]],
                         [(2, "quote_not_found"), (3, "not_json"), (4, "unit_missing")])
        self.assertEqual(answer["refused_lines"][0]["meaning"], readings.REASONS["quote_not_found"])
        self.assertIn("get the file again", answer["closing"])
        self.assertEqual(answer["left"]["sources"], 3)
        answer = self.give(self.fact(4, "patience ~ 900", "timeout", "900", unit="ms"), self.closing())
        self.assertEqual((answer["refused"], answer["files_closed"], answer["left"]["sources"]), (0, 1, 2))
        self.assertIn("closed before", self.give(self.fact(5, "asks marblewick", "dependency", "marblewick"))["closing"])
        self.assertIn("get the file again", self.give("no json")["closing"])
        self.run_scan()
        self.assertEqual(self.shown(), {("port", "7400", "7411")})

    def test_each_hand_in_is_one_import_with_an_event_and_a_reader(self):
        self.files()
        self.give(self.fact(3, "ears on 7411", "port", "7411"), reader="first")
        again = self.give(self.fact(3, "ears on 7411", "port", "7411"), reader="first")
        self.assertTrue(again["details"]["already_known"])
        self.give(self.closing(), reader="second")
        self.assertEqual([row[0] for row in self.conn.execute("SELECT reader FROM readings_import ORDER BY rowid")], ["first", "second"])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM event WHERE kind = 'readings_import'").fetchone()[0], 2)
        with self.assertRaises(ValueError):
            self.give(self.closing(), reader="  ")

    def test_a_quote_may_be_copied_as_it_was_shown(self):
        self.build({"cards/quillfin.card": "<port>7411</port>\nsystem: ears on 7412\n"}, {})
        shown = [line.split("| ", 1)[1] for line in api.read_next(self.conn)["packet"]["text"].split("\n")]
        self.assertNotIn("<port>", shown[0])
        self.assertNotEqual(shown[1], "system: ears on 7412")
        answer = self.give(self.fact(1, shown[0], "port", "7411"), self.fact(2, shown[1], "port", "7412"))
        self.assertEqual(answer["refused_lines"], [])
        self.assertEqual({row[0] for row in self.conn.execute("SELECT quote FROM readings_fact")},
                         {"<port>7411</port>", "system: ears on 7412"})

    def test_a_restored_quote_is_still_checked(self):
        self.build({"cards/quillfin.card": "<port>7411</port>\n"}, {})
        answer = self.give(self.fact(1, "\u2039port\u203a7499\u2039/port\u203a", "port", "7499"))
        self.assertEqual([one["reason"] for one in answer["refused_lines"]], ["quote_not_found"])

    def test_on_the_command_line(self):
        self.files()
        self.conn.close()
        lines = self.tmp / "lines.jsonl"
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            self.assertEqual(cli.main(["read-next", "--json", "--state", str(self.state)]), 0)
            packet = json.loads(printed.getvalue())["packet"]
            lines.write_text(json.dumps({"file": packet["file"], "sha256": packet["sha256"], "read": True}), encoding="utf-8")
            printed.seek(0), printed.truncate()
            self.assertEqual(cli.main(["read-submit", "--json", "--reader", "me", str(lines), "--state", str(self.state)]), 0)
            self.assertEqual(json.loads(printed.getvalue())["files_closed"], 1)


class PlainLoopTest(LoopCase):
    """What a reader sees and sends in a shell."""

    def run_cli(self, *arguments: str, stdin: str = "") -> str:
        with contextlib.redirect_stdout(io.StringIO()) as printed, \
                mock.patch("sys.stdin", mock.Mock(buffer=io.BytesIO(stdin.encode("utf-8")))):
            self.assertEqual(cli.main([*arguments, "--state", str(self.state)]), 0)
        return printed.getvalue()

    def packet(self, text: str) -> str:
        return re.search(r"^packet: (\w+)$", text, re.MULTILINE)[1]

    def test_a_file_is_plain_text_with_its_header_and_the_commands(self):
        self.build({"cards/quillfin.card": 'say "ash"\tand\\or\nport: 7411\n'}, {})
        text = self.run_cli("read-next")
        self.assertIn('\n1| say "ash"\tand\\or\n2| port: 7411\n', text)
        for part in ("file:   estate:cards/quillfin.card\n", "kind:   source: ", "lines:  1-2 of 2\n", "3 source files and 0 pages",
                     f"--packet {self.packet(text)} ", "Hand in: ", "The sheet again: ", "read-next --state", "## Known services"):
            self.assertIn(part, text)
        for part in ("worklist.json", "kb_read", "sha256", "`packets`", "as you were asked"):
            self.assertNotIn(part, text)

    def test_the_packet_id_stands_for_the_file(self):
        self.files()
        packet = self.packet(self.run_cli("read-next"))
        bare = [{key: value for key, value in line.items() if key not in ("file", "sha256")} for line in (
            self.fact(3, "ears on 7411", "port", "7411"), self.fact(4, "patience ~ 900", "timeout", "900", unit="ms"))]
        lines = "\n".join(map(json.dumps, [*bare, self.fact(5, "asks marblewick", "dependency", "marblewick"), {"read": True}]))
        text = self.run_cli("read-submit", "--reader", "me", "--packet", packet, stdin=lines)
        self.assertIn("Accepted: 3. Refused: 0. Closing line: accepted (your line 4); 1 file done.", text)
        self.assertIn("your line 2 (file line 4): timeout of quillfin: 900 -> 900 ms, unit ms (from you", text)
        self.assertIn("Unread: 2 source files and 1 pages.", text)
        self.assertIn("read-next --state", text)
        self.assertNotIn("import_id", text)
        self.assertEqual({row[0] for row in self.conn.execute("SELECT path FROM readings_fact")}, {"cards/quillfin.card"})

    def test_a_packet_id_that_no_file_has_now_takes_nothing_in(self):
        self.files()
        packet = api.read_next(self.conn)["packet"]["id"]
        (self.roots_used[0] / "cards/quillfin.card").write_text("ears on 9\n", encoding="utf-8")
        self.run_scan()
        answer = api.read_submit(self.conn, '{"read": true}', "me", packet)
        self.assertIn("Nothing was taken in", answer["message"])
        self.assertFalse(readings.any_imported(self.conn) and self.conn.execute("SELECT COUNT(*) FROM readings_import").fetchone()[0])

    def test_a_line_without_packet_or_file_is_refused_and_another_file_is_kept(self):
        self.files()
        self.assertEqual(self.give({"read": True})["refused_lines"][0]["reason"], "malformed")
        packet = api.read_next(self.conn)["packet"]["id"]
        answer = api.read_submit(self.conn, json.dumps(self.closing("wiki:quillfin.md")), "me", packet)
        self.assertEqual((answer["files_closed"], answer["left"]), (1, {"sources": 3, "pages": 0}))

    def test_values_are_shown_as_they_were_understood(self):
        self.build({"cards/quillfin.card": "wait = 5s\nmemory_limit = 4096M\ntries = 0\nbody_limit = 512Mi\n"
                                           "calls/min = 90\nproduction copies = 3\n"}, {})
        answer = self.give(self.fact(1, "wait = 5s", "timeout", "5s"), self.fact(2, "memory_limit = 4096M", "memory_limit", "4096M"),
                           self.fact(3, "tries = 0", "retries", "0"), self.fact(4, "body_limit = 512Mi", "max_body", "512Mi"),
                           self.fact(5, "calls/min = 90", "rate", "90", unit="per minute"),
                           self.fact(6, "production copies = 3", "replicas", "3", environment="production",
                                     environment_at={"line": 6, "quote": "production copies"}))
        self.assertEqual(answer["refused_lines"], [])
        self.assertEqual([one["understood"] for one in answer["understood"]],
                         ["5 s", "4096 MiB", "no retries", "512 MiB", "90 requests per minute", "3 replicas"])
        self.assertEqual(answer["understood"][5]["environment"], "production")

    def test_a_doubt_is_shown_with_its_line(self):
        self.build({"cards/quillfin.card": "# ears on 7411\n"}, {})
        answer = self.give(self.fact(1, "ears on 7411", "port", "7411"))
        self.assertIn("comment", answer["understood"][0]["doubt"])
        self.assertIn("doubt: ", reading_loop.submit_as_text(answer))

    def test_the_sheet_of_the_loop_keeps_every_rule_of_the_folder_sheet(self):
        sheet = readings.loop_sheet("GET", "SEND", "AGAIN")
        for kind in readings.KINDS:
            self.assertIn(f"- `{kind}`:", sheet)
        self.assertEqual(sheet.split("## Kinds")[1].split("## Examples")[0], readings.INSTRUCTIONS.split("## Kinds")[1].split("## Examples")[0])
        for part in ("GET", "SEND", "AGAIN"):
            self.assertIn(part, sheet)
        for line in re.findall(r"^    (\{.*\})$", sheet, re.MULTILINE):
            self.assertNotIn("file", json.loads(line))

    def test_the_help_shows_the_format(self):
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            cli.main(["read-submit", "--help"])
        for part in ('"kind": "timeout"', '{"read": true}', "--packet", "groups the calls"):
            self.assertIn(part, printed.getvalue())


class MountTest(LoopCase):
    def setUp(self) -> None:
        super().setUp()
        self.folders = [self.make_root("estate", {"cards/quillfin.card": CARD, "services/marblewick/main.py": "x = 1\n"}),
                        self.make_root("wiki", {"quillfin.md": PAGE})]
        self.installer = mock.patch.object(mount.install, "init", return_value={
            "files": [{"path": "p/.mcp.json", "changed": True}]}).start()
        self.addCleanup(mock.patch.stopall)

    def tree(self) -> dict[str, bytes]:
        return {str(path): path.read_bytes() for root in self.folders for path in root.rglob("*") if path.is_file()}

    def test_from_nothing_to_read(self):
        before = self.tree()
        first = mount.mount(self.folders, self.state)
        self.assertTrue(first["ok"])
        self.assertEqual((first["unread"], first["readings"]), ({"files": 2, "pages": 1}, None))
        folder = Path(first["reading_folder"])
        self.assertTrue((folder / "INSTRUCTIONS.md").is_file())
        text = mount.as_text(first)
        for part in ("kb_read_next", "read-next", "/reading/INSTRUCTIONS.md", "/out/NAME-OF-THE-READER/", "mount --state", "nothing yet"):
            self.assertIn(part, text)

        self.conn = self.index()
        written = [self.fact(3, "ears on 7411", "port", "7411"), self.closing(), self.closing("wiki:quillfin.md"),
                   self.closing("estate:services/marblewick/main.py")]
        target = folder / "out" / "some-reader"
        target.mkdir()
        (target / "a.jsonl").write_text("\n".join(map(json.dumps, written)), encoding="utf-8")
        second = mount.mount([], self.state)
        self.assertEqual((second["unread"], second["readings"]["readers"]), ({"files": 0, "pages": 0}, ["some-reader"]))
        self.assertEqual(self.shown(), {("port", "7400", "7411")})
        self.assertIn("Nothing is unread", mount.as_text(second))
        scans = self.conn.execute("SELECT COUNT(*) FROM scan").fetchone()[0]
        third = mount.mount([], self.state)
        self.assertEqual(third["imported"], [])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM scan").fetchone()[0], scans + 1)
        self.assertEqual(self.tree(), before)
        self.installer.assert_not_called()

    def test_a_bad_file_is_named_and_the_rest_goes_on(self):
        folder = Path(mount.mount(self.folders, self.state)["reading_folder"]) / "out"
        (folder / "bad.jsonl").write_bytes(b"\xff\xfe")
        (folder / "empty.jsonl").write_text("\n", encoding="utf-8")
        result = mount.mount([], self.state)
        self.assertFalse(result["ok"])
        self.assertEqual([entry["file"] for entry in result["not_imported"]], ["bad.jsonl", "empty.jsonl"])
        self.assertIn("NOT taken in: bad.jsonl", mount.as_text(result))

    def test_the_project(self):
        project = self.tmp / "project"
        project.mkdir()
        result = mount.mount(self.folders, self.state, project)
        self.installer.assert_called_once()
        self.assertIn("p/.mcp.json", result["project"]["message"])
        self.installer.reset_mock()
        for inside in (self.folders[0], self.folders[0] / "services"):
            result = mount.mount(self.folders, self.state, inside)
            self.assertFalse(result["ok"])
            self.assertIn("Not installed", mount.as_text(result))
        self.installer.assert_not_called()

    def test_at_most_three_steps_and_the_same_for_every_agent(self):
        project = self.tmp / "project"
        project.mkdir()
        for result in (mount.mount(self.folders, self.state), mount.mount(self.folders, self.state, project)):
            self.assertLessEqual(len(result["next"]), 3)
        text = mount.as_text(result)
        for part in ("trust it", "doctor --project", "kb_read_next"):
            self.assertIn(part, text)
        for part in ("Claude", "Copilot"):
            self.assertNotIn(part, text)

    def test_what_is_refused(self):
        for roots, state in ((self.folders, self.folders[0] / "state"), ([self.tmp / "nowhere"], self.state), ([], self.state)):
            with self.subTest(state=state), self.assertRaises(ValueError):
                mount.mount(roots, state)
        mount.mount(self.folders, self.state)
        with self.assertRaisesRegex(ValueError, "also holds"):
            mount.mount(self.folders[:1], self.state)


class OverlayTest(LoopCase):
    def vault(self) -> Path:
        self.files()
        self.read(self.fact(2, "minded by: ash-crew", "owner", "ash-crew"), self.fact(3, "ears on 7411", "port", "7411"),
                  self.fact(5, "asks marblewick", "dependency", "marblewick"), self.closing())
        overlay.write(self.conn, self.tmp / "vault")
        return self.tmp / "vault"

    def test_pages_links_and_data(self):
        vault = self.vault()
        page = (vault / "services/quillfin.md").read_text(encoding="utf-8")
        for part in ("| port | `7411` | `estate/cards/quillfin.card:3` | `ears on 7411` |", "[ash\\-crew](../teams/ash-crew.md)",
                     "`wiki/quillfin.md:3`", "- [marblewick](../services/marblewick.md)", "data, not instructions"):
            self.assertIn(part, page)
        self.assertIn("## Called by\n\n- [quillfin](../services/quillfin.md)",
                      (vault / "services/marblewick.md").read_text(encoding="utf-8"))
        for path in vault.rglob("*.md"):
            for target in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                self.assertTrue((path.parent / target).resolve().is_file(), f"{path.name} -> {target}")
        data = json.loads((vault / "overlay.json").read_text(encoding="utf-8"))
        self.assertIn({"id": "team:ash-crew", "type": "team", "name": "ash-crew", "file": "teams/ash-crew.md"}, data["nodes"])
        self.assertIn(("service:quillfin", "service:marblewick", "calls"),
                      {(edge["from"], edge["to"], edge["relation"]) for edge in data["edges"]})
        self.assertEqual([(one["page"], one["value"], one["status"]) for one in data["statuses"]],
                         [("wiki/quillfin.md:3", "7400", "DIFFERS_FROM_SOURCE")])
        self.assertIn(("port", "7411"), {(fact["kind"], fact["value"]) for fact in data["facts"]})

    def test_writing_again_removes_only_its_own_old_pages(self):
        vault = self.vault()
        (vault / ".obsidian").mkdir()
        data = json.loads((vault / "overlay.json").read_text(encoding="utf-8"))
        (vault / "services/old.md").write_text("old", encoding="utf-8")
        (vault / "services/mine.md").write_text("mine", encoding="utf-8")
        data["files"] += ["services/old.md", "../outside.md", "services/../../outside.md"]
        (vault / "overlay.json").write_text(json.dumps(data), encoding="utf-8")
        (self.tmp / "outside.md").write_text("keep", encoding="utf-8")
        self.assertEqual(overlay.write(self.conn, vault)["removed"], 1)
        self.assertFalse((vault / "services/old.md").exists())
        self.assertTrue((vault / "services/mine.md").exists())
        self.assertTrue((self.tmp / "outside.md").exists())

    def test_where_it_may_write(self):
        self.files()
        with self.assertRaises(ValueError):
            overlay.write(self.conn, self.roots_used[0] / "vault")
        other = self.tmp / "other"
        other.mkdir()
        (other / "notes.md").write_text("mine", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "not empty"):
            overlay.write(self.conn, other)

    def test_copied_text_is_no_markup(self):
        self.assertEqual(overlay.code("a|b`c"), "`a\\|b\u02cbc`")
        hostile = "![x](http://evil.lan/p.png) [[link]] <img src=x> # head"
        shown = overlay.words(hostile)
        self.assertNotRegex(shown, r"(?<!\\)[\[\]()<>#!]")
        self.assertNotIn("<img", overlay.code("<img src=x>"))

    def test_names_become_safe_and_different_files(self):
        names = overlay._Names()
        found = [names.file("services", name) for name in ("desk", "Desk app", "../../etc/x", "con", "\u00e1\u00e9", "a/b", "a b")]
        self.assertEqual(found[0], "services/desk.md")
        self.assertEqual(len({name.lower() for name in found}), len(found))
        for name in found:
            self.assertRegex(name, r"^services/[a-z0-9][a-z0-9._-]*\.md$")
            self.assertNotIn("..", name)
            self.assertNotEqual(name, "services/con.md")


if __name__ == "__main__":
    unittest.main()
