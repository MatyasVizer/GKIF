"""Tests for kblayer.cli, with stand-ins for the other teams' modules."""

from __future__ import annotations

import contextlib
import importlib
import io
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from kblayer import cli, store
from tests_kblayer.helpers import TempCase

MAIN = Path(cli.__file__).resolve().parent / "__main__.py"


class CliTest(TempCase):
    def setUp(self) -> None:
        super().setUp()
        self.root = self.make_root("app", {"a.md": "x"})
        self.home = self.tmp / "home"
        self.calls: list[tuple] = []
        self.recorded: list[dict] = []
        self.fakes = {
            "api": SimpleNamespace(
                status=lambda conn: self.call("status", {"coverage": "all"}),
                find=lambda conn, query, limit: self.call("find", {"hits": [
                    {"path": "a.md", "body_hash": "h1", "verdict": "STALE", "text": "caf\u00e9"}]}, query, limit),
                check=lambda conn, items: self.call("check", {"results": []}, items),
                evidence=lambda conn, ref: self.call("evidence", {"ref": ref}, ref),
            ),
            "trace": SimpleNamespace(
                record=lambda conn, **row: self.recorded.append(row),
                queries_kept=lambda: True,
                summarize=lambda conn, session: self.call("trace", {"rows": 0}, session),
            ),
            "mcp_server": SimpleNamespace(serve=lambda state: self.call("serve", None, state)),
        }
        patches = [
            mock.patch.object(cli, "_load", self.load),
            mock.patch.object(cli, "_default_base", lambda: self.home / ".kblayer"),
            mock.patch.dict(os.environ),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        os.environ.pop(cli.STATE_VARIABLE, None)

    def load(self, name):
        return self.fakes.get(name) or importlib.import_module(f"kblayer.{name}")

    def call(self, name, result, *arguments):
        self.calls.append((name, *arguments))
        return result

    def main(self, *argv):
        """Run a command; return exit code, parsed stdout and stderr text."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main([str(argument) for argument in argv])
        return code, json.loads(out.getvalue()) if out.getvalue() else None, err.getvalue()

    def with_index(self):
        self.index()
        return ("--state", self.state)

    # ---- status commands

    def test_status_commands_print_and_record(self):
        state = self.with_index()
        ref = "f1"
        cases = {
            ("status",): ("status",),
            ("find", "payment", "--limit", "3"): ("find", "payment", 3),
            ("check", "a.md", r"C:\x\b.md:4-9", "c.md:7"): ("check", [
                {"path": "a.md"}, {"path": r"C:\x\b.md", "lines": "4-9"}, {"path": "c.md", "lines": "7"}]),
            ("evidence", ref): ("evidence", ref),
        }
        for argv, expected in cases.items():
            with self.subTest(argv[0]):
                code, out, err = self.main(*argv, *state, "--session", "s9")
                self.assertEqual((code, err), (0, ""))
                self.assertIsInstance(out, dict)
                self.assertEqual(self.calls[-1], expected)
                row = self.recorded[-1]
                self.assertEqual((row["surface"], row["tool"], row["session_id"], row["coverage_level"]),
                                 ("cli", argv[0], "s9", "cli_only"))
        found = self.recorded[1]
        self.assertEqual((found["paths"], found["passages"], found["verdicts"], found["query_text"]),
                         (["a.md"], ["h1"], ["STALE"], "payment"))
        self.assertTrue(all(row["store_query"] for row in self.recorded))

    def test_reading_commands_do_not_create_an_index(self):
        for argv in (("status",), ("find", "x"), ("verify",), ("trace",)):
            code, out, err = self.main(*argv, "--state", self.state)
            self.assertEqual((code, out), (1, None))
            self.assertIn("error", json.loads(err))
        self.assertEqual(list(self.state.iterdir()), [])

    def test_status_that_cannot_be_recorded_is_not_served(self):
        def broken(conn, **row):
            raise OSError("disk full")

        self.fakes["trace"].record = broken
        code, out, err = self.main("status", *self.with_index())
        self.assertEqual((code, out), (1, None))
        self.assertEqual(json.loads(err)["error"], "disk full")

    # ---- versions and changes, which another part of the package provides

    def test_version_commands_pass_their_arguments(self):
        api = self.fakes["api"]
        api.versions = lambda conn, document: self.call("versions", {"versions": []}, document)
        api.changes = lambda conn, document, from_version=None, to_version=None: self.call(
            "changes", {"changes": []}, document, from_version, to_version)
        api.find = lambda conn, query, limit=10, *, version=None: self.call("find", {}, query, version)
        state = self.with_index()
        cases = {
            ("versions", "docs/a.md"): ("versions", "docs/a.md"),
            ("changes", "a.md"): ("changes", "a.md", None, None),
            ("changes", "a.md", "--from", "v1", "--to", "v2"): ("changes", "a.md", "v1", "v2"),
            ("find", "x", "--version", "latest"): ("find", "x", "latest"),
        }
        for argv, expected in cases.items():
            with self.subTest(argv):
                self.assertEqual(self.main(*argv, *state)[0], 0)
                self.assertEqual(self.calls[-1], expected)
                self.assertEqual(self.recorded[-1]["tool"], argv[0])

    def test_version_commands_without_that_part(self):
        """The stand-in api of this test has none of the three."""
        for argv in (("versions", "a.md"), ("changes", "a.md"), ("find", "x", "--version", "v1")):
            with self.subTest(argv):
                code, out, err = self.main(*argv, *self.with_index())
                self.assertEqual((code, out), (1, None))
                self.assertIn("not available in this build", json.loads(err)["error"])
        self.assertEqual(self.recorded, [])

    # ---- alerts, report and coverage, on a real scan

    def scanned(self):
        """Scan a page that differs from its declared source, with the real modules."""
        self.fakes.clear()
        self.source = "---\norigin: original\n---\n# Pay\n\nThe request timeout is 30 seconds.\n"
        page = "---\nderived_from: spec.md\n---\n# Pay\n\nThe request timeout is 60 seconds.\n"
        self.make_root("app", {"spec.md": self.source, "page.md": page})
        self.assertEqual(self.main("scan", self.root, "--state", self.state)[0], 0)
        return ("--state", self.state)

    def test_alert_exit_codes(self):
        state = self.scanned()
        self.assertEqual(self.main("alerts", *state)[0], 0)
        self.assertEqual(self.main("alerts", *state, "--fail-on", "none")[0], 0)
        code, out, _ = self.main("alerts", *state, "--fail-on", "any")
        self.assertEqual((code, out["total"]), (3, 1))
        self.assertEqual(self.main("alerts", *state, "--fail-on", "new")[0], 2)
        self.assertEqual(self.main("alerts", *state, "--fail-on", "new", "--since-scan", "7")[0], 1)
        # The same alert in the next scan is not new; one in a further page is.
        self.main("scan", self.root, *state)
        new = ("--fail-on", "new", "--since-scan", "1")
        self.assertEqual(self.main("alerts", *state, *new)[0], 0)
        self.make_root("app", {"other.md": "---\nderived_from: spec.md\n---\n# Pay two\n\n"
                                           "The request timeout is 90 seconds.\n"})
        self.main("scan", self.root, *state)
        code, out, _ = self.main("alerts", *state, *new)
        self.assertEqual((code, out["new"], out["total"]), (3, 1, 2))

    def test_alert_gate_refuses_a_scan_without_comparison(self):
        state = self.scanned()
        conn = self.index()
        conn.execute("DELETE FROM meta WHERE key = 'compare_scan_id'")
        conn.execute("DELETE FROM finding")
        conn.commit()
        self.assertEqual(self.main("alerts", *state)[0], 0)
        self.assertEqual(self.main("alerts", *state, "--fail-on", "any")[0], 1)

    def test_alert_formats_and_output_file(self):
        state = self.scanned()
        for fmt, start in (("md", "## "), ("html", "<!DOCTYPE"), ("json", "{"), ("sarif", "{")):
            with self.subTest(fmt):
                target = self.tmp / f"out.{fmt}"
                code, out, _ = self.main("alerts", *state, "--format", fmt, "--out", target, "--fail-on", "any")
                self.assertEqual((code, out["total"]), (3, 1))
                self.assertTrue(target.read_text("utf-8").startswith(start))
        self.assertEqual(self.main("alerts", *state, "--format", "pdf")[0], 2)

    def test_nothing_is_written_into_a_scanned_folder(self):
        state = self.scanned()
        for command in ("alerts", "report"):
            code, _, err = self.main(command, *state, "--out", self.root / "x.html")
            self.assertEqual(code, 1)
            self.assertIn("inside a scanned folder", json.loads(err)["error"])
        self.assertFalse((self.root / "x.html").exists())

    def test_report(self):
        state = self.scanned()
        self.assertEqual(self.main("report", *state)[0], 2)
        code, out, _ = self.main("report", *state, "--out", self.tmp / "r.html")
        text = (self.tmp / "r.html").read_text("utf-8")
        self.assertEqual((code, out["total"]), (0, 1))
        for heading in ("Coverage", "Alerts", "Versions", "System map"):
            self.assertIn(f"<h2>{heading}</h2>", text)

    def test_report_without_the_revisions_module(self):
        state = self.scanned()
        self.fakes["revisions"] = SimpleNamespace()
        out = self.main("report", *state, "--out", self.tmp / "r.html")[1]
        self.assertFalse(out["versions_available"])
        self.assertIn("not available in this build", (self.tmp / "r.html").read_text("utf-8"))

    def test_coverage(self):
        state = self.scanned()
        options = ("--session", "s9", "--expect", "*.md")
        self.assertEqual(self.main("coverage", *state, *options)[0], 1)   # no trace yet
        self.main("find", "timeout", "--limit", "1", *state, "--session", "s9")
        code, out, _ = self.main("coverage", *state, *options)
        self.assertEqual((code, out["title"]), (0, "Processing coverage receipt"))
        self.assertEqual((len(out["exposed"]), len(out["not_exposed"])), (1, 2))
        self.assertEqual(self.main("coverage", *state, "--session", "s9")[0], 2)

    # ---- the other commands

    def test_scan(self):
        self.fakes["pipeline"] = SimpleNamespace(
            run=lambda state, roots: self.call("scan", {"ok": len(roots) == 1}, state, roots))
        code, out, _ = self.main("scan", self.root, "--state", self.state)
        self.assertEqual((code, out["ok"]), (0, True))
        self.assertEqual(self.calls, [("scan", self.state.resolve(), [self.root])])
        self.assertEqual(self.main("scan", self.root, self.root, "--state", self.state)[0], 1)

    def test_scan_refuses_a_state_directory_inside_the_root(self):
        code, _, err = self.main("scan", self.root, "--state", self.root / "s")
        self.assertEqual(code, 1)
        self.assertIn("inside scanned root", json.loads(err)["error"])

    def test_verify(self):
        state = self.with_index()
        code, out, _ = self.main("verify", *state)
        self.assertEqual((code, out["ok"], out["recomputed"]), (0, True, False))
        conn = self.index()
        store.append_event(conn, "x", {})
        conn.execute("UPDATE event SET payload = '[]'")
        conn.commit()
        self.assertEqual(self.main("verify", *state)[0], 1)

    def test_serve_prints_nothing_itself(self):
        self.assertEqual(self.main("serve", "--state", self.state), (0, None, ""))
        self.assertEqual(self.calls, [("serve", self.state.resolve())])

    def test_trace(self):
        self.trace()
        self.assertEqual(self.main("trace", "--state", self.state, "--session", "s1")[0], 0)
        self.assertEqual(self.calls, [("trace", "s1")])

    def test_init_doctor_uninstall(self):
        options = ("--project", self.root, "--state", self.state)
        self.assertTrue(self.main("init", *options, "--dry-run")[1]["dry_run"])
        self.assertFalse((self.root / ".mcp.json").exists())
        self.assertEqual(self.main("init", *options)[0], 0)
        self.assertTrue((self.root / ".mcp.json").exists())
        code, out, _ = self.main("doctor", *options)
        self.assertEqual(code, 1)  # no scan yet
        self.assertEqual({c["name"]: c["status"] for c in out["checks"]}["mcp"], "ok")
        self.assertEqual(self.main("uninstall", *options)[0], 0)
        self.assertFalse((self.root / ".mcp.json").exists())

    def test_uninstall_finds_the_default_state_before_the_first_scan(self):
        self.assertEqual(self.main("init", "--project", self.root)[0], 0)
        self.assertEqual(self.main("uninstall", "--project", self.root)[0], 0)
        self.assertFalse((self.root / ".mcp.json").exists())

    def test_wrong_usage_is_json_with_exit_code_two(self):
        for argv in ((), ("nonsense",), ("find",), ("find", "x", "--limit", "many")):
            code, out, err = self.main(*argv)
            self.assertEqual((code, out), (2, None))
            self.assertIn("error", json.loads(err))

    def test_hook_command_covers_the_shell_and_the_summary(self):
        self.scanned()
        payload = {"hook_event_name": "PostToolUse", "tool_name": "Bash", "session_id": "s", "cwd":
                   str(self.root), "tool_input": {"command": "cat page.md"}, "tool_response": {"stdout": "x"}}
        arguments = [MAIN, "hook", "--state", self.state, "--shell-hooks"]
        note = json.loads(self.run_hook(arguments, json.dumps(payload).encode()).stdout)
        self.assertIn("the page says 60 seconds; the source says 30 seconds", note["hookSpecificOutput"]["additionalContext"])
        done = self.run_hook(arguments, json.dumps({"hook_event_name": "Stop", "session_id": "s"}).encode())
        message = json.loads(done.stdout)
        self.assertEqual(list(message), ["systemMessage"])
        self.assertIn("page.md: DIFFERS_FROM_SOURCE", message["systemMessage"])

    # ---- the state directory rule

    def test_state_directory_precedence(self):
        os.environ[cli.STATE_VARIABLE] = str(self.tmp / "env")
        self.assertEqual(cli.resolve_state_dir(str(self.state), [self.root]), self.state.resolve())
        self.assertEqual(cli.resolve_state_dir(None, [self.root]), (self.tmp / "env").resolve())
        del os.environ[cli.STATE_VARIABLE]
        other = self.make_root("other", {})
        expected = store.digest(sorted([store.posix(self.root), store.posix(other)]))[:16]
        self.assertEqual(cli.resolve_state_dir(None, [other, self.root]),
                         self.home / ".kblayer" / expected)

    def test_default_state_is_found_from_a_folder_inside_a_root(self):
        folder = self.root / "deep"
        folder.mkdir()
        with self.assertRaisesRegex(cli.UsageError, "no state directory"):
            cli.resolve_state_dir(None, folder=folder)
        for number, name in enumerate(("one", "two")):
            conn = store.open_index(self.home / ".kblayer" / name)
            conn.execute("INSERT INTO root(path, label) VALUES (?, 'app')", (store.posix(self.root),))
            conn.commit()
            conn.close()
            if number == 0:
                self.assertEqual(cli.resolve_state_dir(None, folder=folder).name, "one")
        with self.assertRaisesRegex(cli.UsageError, "several"):
            cli.resolve_state_dir(None, folder=folder)

    # ---- the hook command, in real processes

    def run_hook(self, arguments, payload: bytes, cwd=None):
        return subprocess.run(
            [sys.executable, *map(str, arguments)], input=payload, capture_output=True, cwd=cwd, timeout=60)

    def test_hook_command_never_fails(self):
        payload = json.dumps({"hook_event_name": "PostToolUse", "tool_name": "Read", "session_id": "s",
                              "tool_input": {"file_path": "a.md"}}).encode()
        for data, state in ((payload, self.tmp / "absent"), (b"{", self.state)):
            done = self.run_hook([MAIN, "hook", "--state", state], data)
            self.assertEqual((done.returncode, done.stdout), (0, b""))
            self.assertEqual(done.stderr.count(b"\n"), 1)

    def test_installed_launch_ignores_modules_planted_in_the_project(self):
        self.make_root("app", {"json.py": "raise SystemExit(7)", "kblayer/__init__.py": "raise SystemExit(8)"})
        payload = b'{"hook_event_name": "PostToolUse", "tool_name": "Edit"}'
        done = self.run_hook(["-I", "-S", "-X", "utf8", MAIN, "hook", "--state", self.state], payload, self.root)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, b"", b""))


if __name__ == "__main__":
    unittest.main()
