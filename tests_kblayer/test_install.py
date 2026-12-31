"""Tests for kblayer.install. Only temporary project folders are touched."""

from __future__ import annotations

import json
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from kblayer import agents, install, pipeline, store
from tests_kblayer.helpers import TempCase

SETTINGS = [
    b'{\r\n    "permissions": {"allow": ["Bash(ls)", "Read"]},\r\n    "model": "x"\r\n}\r\n',
    b'{"hooks":{"PostToolUse":[{"matcher":"Edit","hooks":[]}],"Stop":[]},"z":1}',
    b'{\n\t"hooks": {\n\t\t"PostToolUse": []\n\t}\n}',
    b'{\n  "hooks": {\n    "Stop": []\n  },\n  "name": "caf\xc3\xa9 } ] \\" "\n}\n\n',
    b"\xef\xbb\xbf{ }",
    b"{}",
]
MCP = [
    b'{"mcpServers": {"other": {"type": "http", "url": "https://example.com/mcp"}}}\n',
    b'{\n  "mcpServers": {}\n}\n',
    b'{\n  "unrelated": [1, 2]\n}',
]


class InstallTest(TempCase):
    def setUp(self) -> None:
        super().setUp()
        self.project = self.make_root("project", {"README.md": "x"})
        self.settings = self.project / ".claude" / "settings.json"
        self.mcp = self.project / ".mcp.json"

    def init(self, **options):
        return install.init(self.project, self.state, [self.project], **options)

    def uninstall(self, **options):
        return install.uninstall(self.project, self.state, **options)

    def write(self, settings: bytes | None = None, mcp: bytes | None = None) -> None:
        if settings is not None:
            self.settings.parent.mkdir(exist_ok=True)
            self.settings.write_bytes(settings)
        if mcp is not None:
            self.mcp.write_bytes(mcp)

    def snapshot(self) -> dict:
        return {p.relative_to(self.project).as_posix(): p.read_bytes() if p.is_file() else None
                for p in self.project.rglob("*")}

    # ---- init

    def test_init_creates_both_files_in_the_documented_format(self):
        result = self.init()
        self.assertEqual([f["before"] for f in result["files"]], [None, None, None])
        hooks = json.loads(self.settings.read_bytes())["hooks"]
        self.assertEqual(sorted(hooks), ["PostToolUse", "PreToolUse", "Stop"])
        (join,) = hooks["PreToolUse"]
        self.assertEqual((join["matcher"], join["hooks"]), ("mcp__kblayer__.*", hooks["PostToolUse"][0]["hooks"]))
        (group,), (stop,) = hooks["PostToolUse"], hooks["Stop"]
        self.assertEqual(group["matcher"], "Read|Grep|Glob|Bash|PowerShell")
        self.assertEqual(stop, {"hooks": group["hooks"]})
        (handler,) = group["hooks"]
        self.assertEqual((handler["type"], handler["command"]), ("command", sys.executable))
        self.assertEqual(handler["args"][-4:],
                         ["hook", "--state", str(self.state.resolve()), "--shell-hooks"])
        self.assertTrue(Path(handler["args"][-5]).is_file())
        server = json.loads(self.mcp.read_bytes())["mcpServers"]["kblayer"]
        self.assertEqual((server["type"], server["args"][-3]), ("stdio", "serve"))
        self.assertTrue((self.state / "hooks_installed").is_file())

    def test_init_keeps_existing_content(self):
        for number, before in enumerate(SETTINGS):
            with self.subTest(settings=number):
                self.write(settings=before, mcp=MCP[number % len(MCP)])
                self.init()
                old, new = json.loads(before.decode("utf-8-sig")), json.loads(self.settings.read_bytes().decode("utf-8-sig"))
                groups = new["hooks"]["PostToolUse"]
                self.assertEqual(groups[:-1], old.get("hooks", {}).get("PostToolUse", []))
                self.assertEqual(new["hooks"]["Stop"][:-1], old.get("hooks", {}).get("Stop", []))
                for key in old.keys() - {"hooks"}:
                    self.assertEqual(new[key], old[key])
                self.uninstall()

    def test_init_twice_changes_nothing_more(self):
        self.write(settings=SETTINGS[0], mcp=MCP[0])
        self.init()
        once = self.snapshot()
        second = self.init()
        self.assertEqual(self.snapshot(), once)
        self.assertEqual([f["changed"] for f in second["files"]], [False, False, False])
        self.uninstall()
        self.assertEqual((self.settings.read_bytes(), self.mcp.read_bytes()), (SETTINGS[0], MCP[0]))

    def test_backups_hold_the_original_bytes(self):
        self.write(settings=SETTINGS[0], mcp=MCP[0])
        self.init()
        backups = {p.read_bytes() for p in (self.state / "backups").rglob("*.bak")}
        self.assertEqual(backups, {SETTINGS[0], MCP[0]})

    def test_dry_run_changes_nothing_and_shows_the_result(self):
        self.write(settings=SETTINGS[0])
        before, state_before = self.snapshot(), list(self.state.iterdir())
        result = self.init(dry_run=True)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(list(self.state.iterdir()), state_before)
        self.assertEqual([f["changed"] for f in result["files"]], [True, True, True])
        self.init()
        self.assertEqual(result["files"][0]["after"].encode(), self.settings.read_bytes())

    def test_files_that_cannot_be_edited_safely_are_left_alone(self):
        cases = [
            (b"{ // comment\n}", None), (b"", None), (b"[]", None),
            (b'{"hooks": []}', None), (b'{"hooks": {"PostToolUse": {}}}', None),
            (b"{}", b'{"mcpServers": {"kblayer": {"command": "mine"}}}'), (b"{}", b"nonsense"),
        ]
        for settings, mcp in cases:
            with self.subTest(settings=settings, mcp=mcp):
                self.mcp.unlink(missing_ok=True)
                self.write(settings, mcp)
                before = self.snapshot()
                with self.assertRaises(install.InstallError):
                    self.init()
                self.assertEqual(self.snapshot(), before)
                self.assertFalse((self.state / "hooks_installed").exists())

    def test_state_inside_project_or_root_and_unknown_agent_are_refused(self):
        with self.assertRaises(ValueError):
            install.init(self.project, self.project / "state", [])
        with self.assertRaises(ValueError):
            install.init(self.project, self.state, [self.tmp])
        with self.assertRaises(ValueError):
            self.init(agent="other")

    # ---- uninstall

    def test_uninstall_restores_the_exact_bytes(self):
        for number, before in enumerate(SETTINGS):
            with self.subTest(settings=number):
                mcp = MCP[number % len(MCP)]
                self.write(settings=before, mcp=mcp)
                self.init()
                self.assertNotEqual(self.settings.read_bytes(), before)
                result = self.uninstall()
                self.assertTrue(result["ok"])
                self.assertEqual((self.settings.read_bytes(), self.mcp.read_bytes()), (before, mcp))
        self.assertFalse((self.state / "hooks_installed").exists())

    def test_uninstall_removes_files_and_folder_that_init_created(self):
        before = self.snapshot()
        self.init()
        self.uninstall()
        self.assertEqual(self.snapshot(), before)

    def test_uninstall_keeps_edits_made_after_init(self):
        self.write(settings=SETTINGS[0])
        self.init()
        self.settings.write_bytes(self.settings.read_bytes().replace(b'"model": "x"', b'"model": "y"'))
        self.uninstall()
        self.assertEqual(self.settings.read_bytes(), SETTINGS[0].replace(b'"x"', b'"y"'))

    def test_uninstall_after_the_file_was_reformatted(self):
        self.write(settings=SETTINGS[1])
        self.init()
        self.settings.write_text(json.dumps(json.loads(self.settings.read_bytes()), indent=7))
        result = self.uninstall()
        self.assertEqual(json.loads(self.settings.read_bytes()), json.loads(SETTINGS[1]))
        self.assertIn("rewritten", [f["action"] for f in result["files"]])

    def test_uninstall_keeps_a_created_file_that_gained_content(self):
        self.init()
        value = json.loads(self.mcp.read_bytes())
        value["mcpServers"]["other"] = {"type": "http", "url": "https://example.com"}
        self.mcp.write_text(json.dumps(value))
        self.uninstall()
        self.assertEqual(list(json.loads(self.mcp.read_bytes())["mcpServers"]), ["other"])

    def test_uninstall_leaves_a_hand_edited_entry_alone_and_says_so(self):
        self.write(mcp=MCP[0])
        self.init()
        self.mcp.write_bytes(self.mcp.read_bytes().replace(b'"serve"', b'"serve2"'))
        edited = self.mcp.read_bytes()
        result = self.uninstall()
        self.assertFalse(result["ok"])
        self.assertEqual(self.mcp.read_bytes(), edited)

    def test_uninstall_after_one_of_two_hooks_was_removed_by_hand(self):
        self.write(settings=SETTINGS[0])
        self.init()
        value = json.loads(self.settings.read_bytes())
        del value["hooks"]["Stop"]
        self.settings.write_text(json.dumps(value))
        result = self.uninstall()
        self.assertFalse(result["ok"])
        self.assertEqual(json.loads(self.settings.read_bytes()), json.loads(SETTINGS[0]))

    def test_init_restores_a_hook_removed_by_hand_and_uninstall_still_cleans_up(self):
        self.write(settings=SETTINGS[0])
        self.init()
        value = json.loads(self.settings.read_bytes())
        del value["hooks"]["Stop"]
        self.settings.write_text(json.dumps(value))
        self.init()
        self.assertIn("Stop", json.loads(self.settings.read_bytes())["hooks"])
        self.assertTrue(self.uninstall()["ok"])
        self.assertEqual(json.loads(self.settings.read_bytes()), json.loads(SETTINGS[0]))

    def test_record_and_entry_of_the_first_version_can_be_replaced(self):
        """An installation made before the shell hooks: init refuses, uninstall restores, init works."""
        before = SETTINGS[0]
        text = before.decode()
        group = {"matcher": "Read|Grep|Glob", "hooks": []}
        after, snippet = install._insert(text, [], {"hooks": {"PostToolUse": [group]}})
        self.write(settings=after.encode())
        record = {"projects": {store.posix(self.project): {"agent": "claude-code", "roots": [], "files": {
            "settings": {"path": str(self.settings), "entry": group, "snippet": snippet,
                         "created": False, "created_folder": False, "backup": None,
                         "before_sha256": store.sha256_hex(before),
                         "after_sha256": store.sha256_hex(after.encode())}}}}}
        (self.state / "install.json").write_text(json.dumps(record))
        with self.assertRaisesRegex(install.InstallError, "uninstall"):
            self.init()
        self.assertTrue(self.uninstall()["ok"])
        self.assertEqual(self.settings.read_bytes(), before)
        self.init()

    def test_an_installation_without_the_joining_hook_is_reported_and_upgraded(self):
        for before in (None, SETTINGS[0]):
            with self.subTest(before=before is not None):
                self.write(settings=before)
                join = install._join_group
                only_old = lambda state_dir: tuple(
                    install.Target(t.name, t.path, t.entries[:2]) if t.name == "settings" else t
                    for t in targets(self.project.resolve(), state_dir))
                targets = install._targets
                with mock.patch.object(install, "_targets", lambda project, state: only_old(state)):
                    self.init()
                self.assertNotIn("PreToolUse", json.loads(self.settings.read_bytes())["hooks"])
                check = next(c for c in install.doctor(self.project, self.state)["checks"] if c["name"] == "settings")
                self.assertEqual(check["status"], "warning")
                self.assertIn("from an earlier init", check["message"])
                self.assertTrue(self.init()["ok"])
                groups = json.loads(self.settings.read_bytes())["hooks"]["PreToolUse"]
                self.assertEqual(groups, [join(self.state.resolve())])
                self.assertTrue(self.uninstall()["ok"])
                if before is None:
                    self.assertFalse(self.settings.exists())
                else:
                    self.assertEqual(self.settings.read_bytes(), before)

    def test_uninstall_dry_run_and_without_init(self):
        self.assertEqual(self.uninstall()["files"], [])
        self.init()
        before = self.snapshot()
        self.assertEqual([f["action"] for f in self.uninstall(dry_run=True)["files"]], ["deleted"] * 3)
        self.assertEqual(self.snapshot(), before)

    def test_marker_stays_while_another_project_is_installed(self):
        other = self.make_root("other", {})
        self.init()
        install.init(other, self.state, [other])
        self.uninstall()
        self.assertTrue((self.state / "hooks_installed").exists())
        install.uninstall(other, self.state)
        self.assertFalse((self.state / "hooks_installed").exists())

    # ---- one set of files for every agent

    def test_server_entry_and_instructions_for_every_agent(self):
        self.init()
        server = json.loads(self.mcp.read_bytes())["mcpServers"]["kblayer"]
        self.assertEqual((sorted(server), server["tools"]), (["args", "command", "tools", "type"], ["*"]))
        block = (self.project / "AGENTS.md").read_text("utf-8")
        self.assertEqual(block, agents.BLOCK + "\n")
        self.assertLessEqual(len(block.splitlines()), 15)
        self.assertFalse((self.project / ".vscode").exists() or (self.project / ".github").exists())

    def test_other_instructions_and_servers_stay_byte_identical(self):
        rules = self.project / "AGENTS.md"
        for before in (b"# Rules\n", b"# Rules\r\n\r\n- one", b"\xef\xbb\xbf# R\n\n", b""):
            with self.subTest(before=before):
                rules.write_bytes(before)
                self.write(mcp=MCP[0])
                self.init()
                once = self.snapshot()
                self.init()
                self.assertEqual(self.snapshot(), once)
                self.assertTrue(rules.read_bytes().startswith(before))
                self.assertEqual(rules.read_bytes().count(b"kblayer:start"), 1)
                self.assertTrue(self.uninstall()["ok"])
                self.assertEqual((rules.read_bytes(), self.mcp.read_bytes()), (before, MCP[0]))

    def test_a_project_with_its_own_claude_file_is_told_to_import_the_instructions(self):
        """Claude Code reads AGENTS.md only where no CLAUDE.md stands. The file belongs to the project: nothing is changed."""
        rules = self.project / "CLAUDE.md"
        rules.write_bytes(b"# Ours\n")
        self.assertIn("Add the line @AGENTS.md", " ".join(self.init()["notes"]))
        self.assertEqual(rules.read_bytes(), b"# Ours\n")
        found = {check["name"]: check for check in install.doctor(self.project, self.state)["checks"]}
        self.assertEqual(found["instructions"]["status"], "warning")
        rules.write_bytes(b"@AGENTS.md\n")
        self.assertEqual(self.init()["notes"], [])

    def test_text_added_around_the_block_is_kept(self):
        rules = self.project / "AGENTS.md"
        rules.write_bytes(b"# Rules")
        self.init()
        rules.write_bytes(rules.read_bytes() + b"- later\n")
        self.assertTrue(self.uninstall()["ok"])
        self.assertEqual(rules.read_bytes(), b"# Rules\n- later\n")

    def test_an_edited_block_is_left_alone(self):
        self.init()
        rules = self.project / "AGENTS.md"
        rules.write_bytes(rules.read_bytes().replace(b"never 'none'", b"or none"))
        edited = rules.read_bytes()
        self.assertTrue(self.init()["notes"])
        self.assertFalse(self.uninstall()["ok"])
        self.assertEqual(rules.read_bytes(), edited)

    def test_an_installation_without_tools_is_brought_up_to_date(self):
        new_entry = install._server_entry
        old_entry = lambda state: {k: v for k, v in new_entry(state).items() if k != "tools"}
        for before in (None, MCP[0]):
            with self.subTest(before=before):
                self.write(mcp=before)
                with mock.patch.object(install, "_server_entry", old_entry):
                    self.init()
                self.init()
                self.assertEqual(json.loads(self.mcp.read_bytes())["mcpServers"]["kblayer"]["tools"], ["*"])
                self.assertTrue(self.uninstall()["ok"])
                self.assertEqual(self.mcp.read_bytes() if self.mcp.exists() else None, before)

    def test_a_path_with_spaces_and_the_server_answers(self):
        self.project = self.make_root("a project", {})
        self.state = self.tmp / "a state"
        source = self.make_root("the sources", {"cards/a.yaml": "port: 7411\n"})
        pipeline.run(self.state, [source])
        install.init(self.project, self.state, [source])
        result = install.doctor(self.project, self.state)
        checks = {check["name"]: check for check in result["checks"]}
        self.assertEqual(checks["server"]["status"], "ok", checks["server"]["message"])
        self.assertIn("2025-06-18", checks["server"]["message"])
        self.assertTrue(result["ok"], result)

    # ---- doctor

    def doctor(self, state=None, chain=(True, 2, None)):
        result = install.doctor(self.project, state or self.state, verify_chain=lambda conn: chain)
        return result["ok"], {check["name"]: check["status"] for check in result["checks"]}

    def add_scan(self, hours_ago: int) -> None:
        finished = datetime.now(timezone.utc) - timedelta(hours=hours_ago)
        conn = self.index()
        conn.execute("INSERT INTO scan(started_at, finished_at, tool_version) VALUES ('t', ?, '0')",
                     (finished.strftime("%Y-%m-%dT%H:%M:%SZ"),))
        conn.commit()

    def test_doctor_on_a_healthy_installation(self):
        self.init()
        self.add_scan(1)
        self.trace()
        ok, statuses = self.doctor()
        self.assertTrue(ok)
        self.assertEqual(set(statuses.values()), {"ok"})
        self.assertEqual(set(statuses),
                         {"python", "sqlite", "fts5", "state_dir", "scan", "settings", "mcp", "instructions", "server", "trace"})

    def test_doctor_reports_what_is_missing_and_creates_nothing(self):
        absent = self.tmp / "absent"
        ok, statuses = self.doctor(state=absent)
        self.assertFalse(ok)
        self.assertEqual((statuses["state_dir"], statuses["scan"]), ("problem", "problem"))
        self.assertEqual((statuses["settings"], statuses["mcp"], statuses["trace"]), ("warning",) * 3)
        self.assertFalse(absent.exists())

    def test_doctor_old_scan_broken_chain_and_disabled_hooks(self):
        self.write(settings=b'{"disableAllHooks": true}')
        self.init()
        self.add_scan(100)
        self.trace()
        ok, statuses = self.doctor(chain=(False, 1, 2))
        self.assertFalse(ok)
        self.assertEqual((statuses["scan"], statuses["trace"], statuses["settings"]),
                         ("warning", "problem", "problem"))


if __name__ == "__main__":
    unittest.main()
