"""What differs between Windows, macOS and Linux.

A file system that ignores letter case is stood in for by patching ``store.ignores_case`` (and
``store.same_file`` for two spellings of one folder), so that these tests also run on a file
system that does not.
"""

from __future__ import annotations

import json
import os
import shlex
import stat
import subprocess
import sys
import unicodedata
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from kblayer import api, coverage, install, mcp_server, mount, pairing, pipeline, revisions, scan, store, sysmap
from tests_kblayer.helpers import TempCase

PACKAGE = Path(__file__).resolve().parents[1] / "kblayer"
POSIX = unittest.skipIf(os.name == "nt", "POSIX rules")
WINDOWS = os.name == "nt"


def same_ignoring_case(first, second) -> bool:
    a, b = str(first), str(second)
    return a.casefold() == b.casefold() and (os.path.exists(a) or os.path.exists(b))


class SeparatorTest(TempCase):
    def setUp(self) -> None:
        super().setUp()
        self.root = self.make_root("app", {"docs/sub/c.md": "x", "a.py": "x"})
        self.file = self.root / "docs" / "sub" / "c.md"

    def paths(self, command: str, dialect: str = "powershell") -> list[Path]:
        return [Path(path) for path in coverage.shell_reads(command, str(self.root), dialect).paths]

    def test_powershell_takes_a_backslash_on_every_system(self):
        for command in ("Get-Content docs\\sub\\c.md", "gc -Path .\\docs\\sub\\c.md",
                        "Set-Location docs\\sub; Get-Content c.md", "cd docs; Get-Content sub\\c.md",
                        "Select-String -Pattern x -Path docs\\sub\\c.md", "cmd /c type docs\\sub\\c.md",
                        "powershell -Command 'Get-Content docs\\sub\\c.md'"):
            with self.subTest(command):
                self.assertEqual(self.paths(command), [self.file])

    @POSIX
    def test_bash_and_python_keep_a_backslash_as_part_of_a_name(self):
        self.assertEqual(self.paths("cat 'docs\\sub\\c.md'", "bash"), [])
        code = "python3 -c \"open('docs\\\\sub\\\\c.md').read()\""
        for dialect in ("bash", "powershell"):
            with self.subTest(dialect):
                self.assertEqual(self.paths(code, dialect), [])

    @POSIX
    def test_bash_inside_powershell_is_bash_again(self):
        self.assertEqual(self.paths("bash -c \"cat 'docs\\sub\\c.md'\""), [])


class CommandTextTest(unittest.TestCase):
    def test_no_scan_message_names_a_program_of_this_system(self):
        if WINDOWS:
            self.assertIn("py -3.12 -m kblayer scan ROOT", mcp_server.NO_SCAN_MESSAGE)
            return
        self.assertNotIn("py -3", mcp_server.NO_SCAN_MESSAGE)
        command = shlex.split(mcp_server.NO_SCAN_MESSAGE.partition("with: ")[2])
        self.assertEqual(command[-2:], ["scan", "ROOT"])
        done = subprocess.run([*command[:-2], "--help"], capture_output=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)

    @POSIX
    def test_printed_commands_survive_the_shell(self):
        for path in ("/a b/state", "/a$HOME/`id`", "/it's \"here\"", "/back\\slash"):
            with self.subTest(path):
                done = subprocess.run(["/bin/sh", "-c", f"printf %s {store.quoted(path)}"], capture_output=True)
                self.assertEqual(done.stdout.decode(), path)

    def test_plain_paths_stand_in_double_quotes(self):
        self.assertEqual(store.quoted("/a b/state"), '"/a b/state"')


class HookCommandTest(TempCase):
    def test_hook_entry_runs_from_a_state_folder_with_spaces_and_quotes(self):
        state = self.tmp / ("it's a state" if WINDOWS else "it's a \"state\" $x")
        root = self.make_root("app", {"a.md": "# a\n"})
        pipeline.run(state, [root])
        handler = install._hook_handler(state)
        payload = {"session_id": "s", "cwd": str(root), "hook_event_name": "PostToolUse", "tool_name": "Read",
                   "tool_input": {"file_path": str(root / "a.md")}}
        done = subprocess.run([handler["command"], *handler["args"]], input=json.dumps(payload).encode(),
                              capture_output=True, cwd=root, timeout=60)
        self.assertEqual(done.returncode, 0)
        self.assertIn(b"additionalContext", done.stdout, done.stderr)


class CaseTest(TempCase):
    def test_a_folder_says_whether_its_file_system_ignores_case(self):
        root = self.make_root("Mixed", {"File.md": "x"})
        self.assertEqual(store.ignores_case(str(root)), WINDOWS or (root / "fILE.MD").exists())

    @POSIX
    def test_two_names_that_differ_in_case_are_two_files(self):
        root = self.make_root("app", {"a.md": "lower"})
        if (root / "A.md").exists():
            self.skipTest("this file system ignores case")
        self.make_root("app", {"A.md": "upper"})
        pipeline.run(self.state, [root])
        conn = self.index()
        self.assertEqual(api._resolve(conn, "A.md").path, "A.md")
        self.assertEqual(api._resolve(conn, "a.md").path, "a.md")
        self.assertTrue(api._resolve(conn, "a.MD").problem)
        self.assertTrue(api._resolve(conn, str(self.roots / "APP" / "a.md")).problem)

    def scanned(self, files: dict) -> Path:
        root = self.make_root("Estate", files)
        pipeline.run(self.state, [root])
        return root

    def test_where_case_is_ignored_any_spelling_finds_the_entry(self):
        root = self.scanned({"Docs/Guide.md": "x"})
        conn = self.index()
        spellings = [root.as_posix().replace("Estate", "ESTATE") + "/docs/guide.md", "DOCS/GUIDE.MD"]
        with mock.patch.object(store, "ignores_case", lambda folder: True):
            for spelling in spellings:
                with self.subTest(spelling):
                    self.assertEqual(api._resolve(conn, spelling).path, "Docs/Guide.md")
                    self.assertEqual(scan.resolve_path(conn, spelling)[1], "Docs/Guide.md")

    @POSIX
    def test_composed_and_decomposed_names_are_one_where_case_is_ignored(self):
        composed = unicodedata.normalize("NFC", "Übersicht.md")
        decomposed = unicodedata.normalize("NFD", composed)
        root = self.scanned({decomposed: "x"})
        conn = self.index()
        for spelling in (composed, root.as_posix() + "/" + composed):
            with self.subTest(spelling):
                with mock.patch.object(store, "ignores_case", lambda folder: True):
                    self.assertEqual(api._resolve(conn, spelling).path, decomposed)
                if not store.ignores_case(str(root)):     # here the two are different names
                    target = api._resolve(conn, spelling)
                    self.assertNotEqual(target.path, decomposed)

    @POSIX
    def test_a_search_for_a_file_path_keeps_roots_that_differ_in_case_apart(self):
        first = self.make_root("x/Shop", {"a.md": "x"})
        second = self.make_root("x/shop", {"b.md": "y"})
        if (first / "b.md").exists():
            self.skipTest("this file system ignores case")
        self.assertIsNone(store.relative_under(second.as_posix() + "/b.md", first.as_posix()))
        self.assertEqual(store.relative_under(second.as_posix() + "/b.md", second.as_posix()), "b.md")

    @POSIX
    def test_documents_whose_paths_differ_in_case_are_told_apart(self):
        root = self.make_root("app", {f"A/guide_v{n}.md": f"# Upper {n}\n\nThe upper one waits {n}0 ms.\n" for n in (1, 2)})
        if (root / "a").exists():
            self.skipTest("this file system ignores case")
        self.make_root("app", {f"a/guide_v{n}.md": f"# Lower {n}\n\nThe lower one keeps {n}7 files.\n" for n in (1, 2)})
        pipeline.run(self.state, [root])
        conn = self.index()
        for spelled in ("A/guide_v1.md", "a/guide_v1.md", f"{root.as_posix()}/a/guide_v1.md"):
            with self.subTest(spelled):
                found = [entry["path"] for entry in revisions.versions(conn, spelled)]
                self.assertEqual({path[:2] for path in found}, {spelled[-13:-11]})

    @POSIX
    def test_a_declared_absolute_source_stays_in_its_root(self):
        first, second = self.make_root("x/Shop", {"a.md": "x"}), self.make_root("x/shop", {})
        if (second / "a.md").exists():
            self.skipTest("this file system ignores case")
        item = {"state": "captured", "root_id": 2}
        estate = SimpleNamespace(roots={1: {"root_id": 1, "path": first.as_posix()}, 2: {"root_id": 2, "path": second.as_posix()}},
                                 items={(2, "a.md"): item})
        found, how = pairing._resolve_source(estate, 1, "b.md", f"{second.as_posix()}/a.md")
        self.assertEqual((found, how), (item, "absolute path"))

    def test_state_folder_under_another_spelling_of_a_root_is_refused(self):
        root = self.make_root("Estate", {"a.md": "x"})
        other = self.roots / "estate" / "state"
        with mock.patch.object(store, "same_file", same_ignoring_case):
            with self.assertRaises(ValueError):
                store.assert_outside_roots(other, [root])
            self.assertTrue(store.is_within(self.roots / "ESTATE", root))
        store.assert_outside_roots(self.state, [root])

    def test_another_spelling_of_a_project_is_the_same_project(self):
        project = self.make_root("Project", {"README.md": "x"})
        install.init(project, self.state, [project])
        other = self.roots / "PROJECT"
        real = os.path.samefile
        with mock.patch.object(store, "same_file", same_ignoring_case):
            if not other.exists():
                other.symlink_to(project, target_is_directory=True)
                self.assertTrue(real(other, project))
            self.assertTrue(install.is_installed(other, self.state))
            self.assertTrue(install.uninstall(other, self.state)["ok"])
        self.assertFalse(install.is_installed(project, self.state))

    @POSIX
    def test_a_second_spelling_of_a_root_is_the_same_root(self):
        root = self.scanned({"a.md": "x"})
        other = self.roots / "ESTATE"
        if not other.exists():
            other.mkdir()          # stands for the same folder under the patched rule
            (other / "a.md").write_text("x", encoding="utf-8")
        with mock.patch.object(store, "same_file", same_ignoring_case):
            done = mount.mount([other], self.state)
        self.assertTrue(done["ok"])
        self.assertEqual([row["path"] for row in self.index().execute("SELECT path FROM root")], [store.posix(root)])


class LinkedFolderTest(TempCase):
    """macOS reaches /tmp and /var through links; a given path and a resolved one then differ."""

    def setUp(self) -> None:
        super().setUp()
        self.root = self.make_root("real", {"docs/a.md": "x"})
        self.link = self.tmp / "link"
        try:
            self.link.symlink_to(self.roots, target_is_directory=True)
        except OSError:
            self.skipTest("links cannot be made here")
        pipeline.run(self.state, [self.link / "real"])

    def test_paths_through_the_link_and_past_it_find_the_entry(self):
        conn = self.index()
        for base in (self.link / "real", self.root):
            with self.subTest(base):
                self.assertEqual(api._resolve(conn, str(base / "docs" / "a.md")).path, "docs/a.md")

    def test_a_document_is_named_through_the_link(self):
        self.make_root("real", {f"docs/guide_v{n}.md": f"# Guide\n\nThe service waits {n}0 ms.\n" for n in (1, 2)})
        pipeline.run(self.state, [self.link / "real"])
        found = revisions.versions(self.index(), str(self.link / "real" / "docs" / "guide_v1.md"))
        self.assertEqual(len(found), 2)

    def test_a_search_for_a_file_path_through_the_link_is_the_same_search(self):
        self.make_root("real", {"services/ledger/app.yaml": "port: 1\n", "services/mail/app.yaml": "port: 2\n"})
        pipeline.run(self.state, [self.link / "real"])
        conn = self.index()
        nodes = {row["node_id"]: row for row in conn.execute("SELECT * FROM map_node")}
        direct, linked = (sysmap._match_file_path(conn, nodes, f"{base.as_posix()}/real/services/ledger/app.yaml")
                          for base in (self.roots, self.link))
        self.assertTrue(direct)
        self.assertEqual(set(linked), set(direct))

    def test_project_is_installed_under_either_name(self):
        project = self.make_root("project", {"README.md": "x"})
        install.init(self.link / "project", self.state, [self.root])
        self.assertTrue(install.is_installed(project, self.state))
        self.assertTrue(install.is_installed(self.link / "project", self.state))


class ShortNameTest(TempCase):
    """Windows knows a folder by a second, short name (RUNNER~1); temporary folders are often given that way."""

    def test_a_search_for_a_file_path_under_the_short_name_is_the_same_search(self):
        if os.name != "nt":
            self.skipTest("only Windows has short names")
        import ctypes

        self.make_root("a long folder name", {"services/ledger/app.yaml": "port: 1\n", "services/mail/app.yaml": "port: 2\n"})
        root = self.roots / "a long folder name"
        given = ctypes.create_unicode_buffer(1000)
        ctypes.windll.kernel32.GetShortPathNameW(str(root), given, 1000)
        if "~" not in given.value:
            self.skipTest("this drive makes no short names")
        pipeline.run(self.state, [root])
        conn = self.index()
        nodes = {row["node_id"]: row for row in conn.execute("SELECT * FROM map_node")}
        direct, short = (sysmap._match_file_path(conn, nodes, f"{Path(base).as_posix()}/services/ledger/app.yaml")
                         for base in (root.resolve(), given.value))
        self.assertTrue(direct)
        self.assertEqual(set(short), set(direct))


@POSIX
class PrivateStateTest(TempCase):
    def setUp(self) -> None:
        super().setUp()
        probe = self.tmp / "probe"
        probe.write_bytes(b"")
        probe.chmod(0o600)
        if stat.S_IMODE(probe.stat().st_mode) != 0o600:
            self.skipTest("this file system does not keep permissions, such as a Windows drive mounted into Linux")

    def test_the_state_and_its_copies_are_for_the_owner_alone(self):
        previous = os.umask(0o022)
        self.addCleanup(os.umask, previous)
        root = self.make_root("app", {"a.md": "# a\n\nx\n", "c.yaml": "port: 1\n"})
        project = self.make_root("project", {".mcp.json": "{}\n"})
        for state in (self.tmp / "new" / "state", self.state):     # one made here, one empty before
            with self.subTest(state):
                mount.mount([root], state, project)
                install.uninstall(project, state)
                install.init(project, state, [root])     # keeps a backup of .mcp.json
                seen = [state, *state.rglob("*")]
                open_to_others = [str(path) for path in seen if stat.S_IMODE(path.stat().st_mode) & 0o077
                                  and not any(stat.S_IMODE(parent.stat().st_mode) & 0o077 == 0
                                              for parent in path.parents if state in (parent, *parent.parents))]
                self.assertEqual(open_to_others, [])
                for name in ("index.sqlite", "trace.sqlite"):
                    if (state / name).exists():
                        self.assertEqual(stat.S_IMODE((state / name).stat().st_mode), 0o600)
                install.uninstall(project, state)
        self.assertEqual(stat.S_IMODE((self.tmp / "new").stat().st_mode), 0o700)

    def test_a_folder_with_other_things_keeps_its_own_mode(self):
        shared = self.tmp / "shared"
        shared.mkdir(mode=0o755)
        os.chmod(shared, 0o755)
        (shared / "keep.txt").write_text("x", encoding="utf-8")
        store.open_index(shared).close()
        self.assertEqual(stat.S_IMODE(shared.stat().st_mode), 0o755)
        self.assertEqual(stat.S_IMODE((shared / "index.sqlite").stat().st_mode), 0o600)


class ClosedPipeTest(TempCase):
    @POSIX      # Windows ends with code 120 and the same message; left as it is
    def test_server_ends_quietly_when_the_client_goes(self):
        root = self.make_root("app", {"a.md": "x"})
        pipeline.run(self.state, [root])
        process = subprocess.Popen(
            [sys.executable, str(PACKAGE / "__main__.py"), "serve", "--state", str(self.state)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        process.stdout.close()
        try:
            process.stdin.write(b'{"jsonrpc":"2.0","id":1,"method":"ping"}\n')
            process.stdin.close()
        except OSError:
            pass
        errors = process.stderr.read()
        process.stderr.close()
        self.assertEqual(process.wait(timeout=60), 0, errors)
        self.assertNotIn(b"Exception ignored", errors)


class BadNameTest(TempCase):
    @unittest.skipUnless(sys.platform.startswith("linux"), "other systems refuse such a name")
    def test_a_name_that_is_not_utf8_is_listed_and_the_scan_finishes(self):
        root = self.make_root("app", {"a.md": "x"})
        with open(os.path.join(os.fsencode(root), b"bad\xff.md"), "wb") as handle:
            handle.write(b"x")
        if b"bad\xff.md" not in os.listdir(os.fsencode(root)):
            self.skipTest("this file system rewrites such a name")
        done = pipeline.run(self.state, [root])
        self.assertTrue(done["ok"])
        states = dict(self.index().execute("SELECT path, state FROM item"))
        self.assertEqual(states, {"a.md": "captured", "bad\\udcff.md": "undecodable"})


if __name__ == "__main__":
    unittest.main()
