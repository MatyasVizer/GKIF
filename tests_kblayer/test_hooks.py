"""Tests for kblayer.hooks, with stand-ins for the note and trace modules."""

from __future__ import annotations

import contextlib
import io
import json
import unittest
from pathlib import Path

from kblayer import hooks, store, trace, verdicts
from tests_kblayer.helpers import TempCase


def add_trace_row(conn, **row):
    """Stand-in for trace.record: writes the row without a real chain."""
    conn.execute(
        "INSERT INTO trace(session_id, ts, agent, surface, tool, paths_json, verdicts_json, "
        "bytes_served, outcome, coverage_level, prev_hash, hash) "
        "VALUES (?, 't', ?, ?, ?, ?, ?, ?, ?, ?, '', '')",
        (row["session_id"], row["agent"], row["surface"], row["tool"], json.dumps(row["paths"]),
         json.dumps(row["verdicts"]), row["bytes_served"], row.get("outcome", "ok"), row["coverage_level"]),
    )


class HooksTest(TempCase):
    def setUp(self) -> None:
        super().setUp()
        self.root = self.make_root("app", {"a.md": "x", "docs/b.md": "y"})
        store.open_index(self.state).close()
        self.requests: list[dict] = []
        self.text = "Differs from its probable source."
        self.short = ""

    def note(self, conn, request):
        self.requests.append(request)
        return {"text": self.text, "verdicts": ["STALE"], "passages": ["h1"], "paths": [], "short": self.short}

    def payload(self, tool, tool_input, response=None, **extra):
        return {
            "session_id": "s1", "transcript_path": "t", "cwd": str(self.root),
            "permission_mode": "default", "hook_event_name": "PostToolUse", "tool_name": tool,
            "tool_input": tool_input, "tool_response": response or {}, "tool_use_id": "u",
            "duration_ms": 3, **extra,
        }

    def handle(self, payload, **options):
        options = {"note": self.note, "record": add_trace_row, **options}
        return hooks.handle(payload, self.state, **options)

    def rows(self):
        conn = self.trace()
        return conn.execute("SELECT * FROM trace ORDER BY seq").fetchall()

    def test_read_returns_the_documented_output_and_records_a_row(self):
        path = str(self.root / "a.md")
        output = self.handle(self.payload("Read", {"file_path": path}))
        self.assertEqual(output, {"hookSpecificOutput": {
            "hookEventName": "PostToolUse", "additionalContext": self.text}})
        self.assertEqual(self.requests, [
            {"tool": "Read", "session_id": "s1", "first_in_session": True, "path": path}])
        (row,) = self.rows()
        self.assertEqual((row["surface"], row["tool"], row["agent"], row["coverage_level"]),
                         ("hook", "Read", "claude-code", "mcp_and_file_hooks"))
        self.assertEqual(json.loads(row["paths_json"]), [path])
        self.assertEqual(row["bytes_served"], len(self.text))

    def test_relative_path_uses_the_payload_working_directory(self):
        self.handle(self.payload("Read", {"file_path": "docs/b.md"}))
        self.assertEqual(Path(self.requests[0]["path"]), self.root / "docs" / "b.md")

    def test_grep_on_one_file(self):
        path = str(self.root / "a.md")
        self.handle(self.payload("Grep", {"pattern": "x", "path": path}))
        self.assertEqual(self.requests[0]["path"], path)

    def test_grep_with_a_single_result(self):
        self.handle(self.payload("Grep", {"pattern": "y"}, {"numFiles": 1, "filenames": ["docs/b.md"]}))
        self.assertEqual(Path(self.requests[0]["path"]), self.root / "docs" / "b.md")

    def test_glob_with_several_results_has_no_single_path_but_is_traced(self):
        names = [str(self.root / "a.md"), str(self.root / "docs/b.md")]
        self.handle(self.payload("Glob", {"pattern": "**/*.md"}, {"numFiles": 2, "filenames": names}))
        self.assertNotIn("path", self.requests[0])
        self.assertEqual(json.loads(self.rows()[0]["paths_json"]), names)

    def test_search_response_of_unknown_shape(self):
        for response in ("some text", {"other": 1}, {"filenames": "a.md"}):
            self.handle(self.payload("Grep", {"pattern": "x"}, response))
        self.assertTrue(all("path" not in request for request in self.requests))

    def test_the_notice_about_quoted_text_is_given_once_per_result(self):
        self.text = f"kblayer: x.\n{verdicts.QUOTED_NOTICE}\nMore."
        output = self.handle(self.payload("Bash", {"command": "cat a.md docs/b.md"}))
        self.assertEqual(output["hookSpecificOutput"]["additionalContext"], f"{self.text}\nkblayer: x.\nMore.")
        self.assertEqual([row["truncated"] for row in self.rows()], [0, 0])

    def test_other_tools_and_events_give_no_output_and_no_row(self):
        self.assertEqual(self.handle(self.payload("Edit", {"file_path": "a.md"})), {})
        self.assertEqual(self.handle(self.payload("Bash", {"command": "git status"})), {})
        before = self.payload("Read", {"file_path": "a.md"}, hook_event_name="PreToolUse")
        self.assertEqual(self.handle(before), {})
        self.assertEqual((self.requests, self.rows()), ([], []))

    def test_empty_note_gives_no_output_but_is_recorded(self):
        self.text = ""
        self.assertEqual(self.handle(self.payload("Read", {"file_path": "a.md"})), {})
        self.assertEqual(self.rows()[0]["bytes_served"], 0)

    def first_flags(self):
        return [request["first_in_session"] for request in self.requests]

    def test_first_note_is_tracked_per_session(self):
        for session in ("s1", "s1", "s2"):
            self.handle(self.payload("Read", {"file_path": "a.md"}, session_id=session))
        self.assertEqual(self.first_flags(), [True, False, True])

    def test_subagent_gets_its_own_first_note(self):
        for agent in ({}, {"agent_id": "a1"}, {"agent_id": "a1"}, {}):
            self.handle(self.payload("Read", {"file_path": "a.md"}, **agent))
        self.assertEqual(self.first_flags(), [True, True, False, False])

    def test_earlier_trace_row_of_the_session_counts(self):
        conn = self.trace()
        add_trace_row(conn, session_id="s1", agent="claude-code", surface="hook", tool="Read",
                      paths=[], verdicts=[], bytes_served=5, coverage_level="mcp_and_file_hooks")
        conn.commit()
        self.handle(self.payload("Read", {"file_path": "a.md"}))
        self.assertEqual(self.first_flags(), [False])

    def test_first_note_is_kept_for_later_when_none_was_shown(self):
        def broken(conn, **row):
            raise OSError("disk full")

        payload = self.payload("Read", {"file_path": "a.md"})
        with self.assertRaises(OSError):
            self.handle(payload, record=broken)
        self.text = ""
        self.handle(payload)
        self.text = "Coverage."
        self.handle(payload)
        self.assertEqual(self.first_flags(), [True, True, True])

    def test_long_note_is_cut(self):
        self.text = "x" * 5000
        output = self.handle(self.payload("Read", {"file_path": "a.md"}))
        self.assertEqual(len(output["hookSpecificOutput"]["additionalContext"]), hooks.MAX_NOTE_CHARS)

    # ---- shell reads

    def bash(self, command, tool="Bash", response=None, **extra):
        """The payload of a completed shell call in the documented shape."""
        shape = {"stdout": "x", "stderr": "", "interrupted": False, "isImage": False}
        return self.payload(tool, {"command": command, "description": "d", **extra},
                            {**shape, **(response or {})})

    def test_shell_read_gets_a_note_and_a_row_per_file(self):
        output = self.handle(self.bash("cat a.md docs/b.md | head -3"))
        text = output["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(text, f"{self.text}\n{self.text}")
        self.assertEqual(self.first_flags(), [True, False])
        self.assertEqual([Path(r["path"]) for r in self.requests],
                         [self.root / "a.md", self.root / "docs" / "b.md"])
        rows = self.rows()
        self.assertEqual([(r["tool"], r["outcome"], r["coverage_level"]) for r in rows],
                         [("Bash", "ok", "mcp_file_and_shell_hooks")] * 2)
        self.assertEqual([len(json.loads(r["paths_json"])) for r in rows], [1, 1])

    def test_the_command_is_kept_with_each_row(self):
        seen = []
        hooks.handle(self.bash("cat a.md"), self.state, record=lambda conn, **row: seen.append(row))
        self.assertEqual([(row["query_text"], row["store_query"]) for row in seen], [("cat a.md", True)])

    def test_powershell_tool(self):
        self.handle(self.bash("Get-Content docs\\b.md -TotalCount 3", tool="PowerShell"))
        self.assertEqual(Path(self.requests[0]["path"]), self.root / "docs" / "b.md")

    def test_unresolved_shell_read_is_recorded_without_a_note(self):
        self.assertEqual(self.handle(self.bash("cat docs/*.md")), {})
        self.assertEqual(self.requests, [])
        (row,) = self.rows()
        self.assertEqual((row["outcome"], row["paths_json"], row["bytes_served"]),
                         ("unresolved_shell_read", "[]", 0))
        self.handle(self.bash("cat a.md"))
        self.assertEqual(self.first_flags(), [True])

    def test_partly_resolved_shell_read(self):
        self.handle(self.bash("cat a.md docs/*.md"))
        self.assertEqual([r["outcome"] for r in self.rows()], ["ok", "unresolved_shell_read"])

    def test_background_command_is_a_gap(self):
        self.assertEqual(self.handle(self.bash("cat a.md", run_in_background=True)), {})
        self.assertEqual(self.handle(self.bash("cat a.md", response={"backgroundTaskId": "b1"})), {})
        self.assertEqual([r["outcome"] for r in self.rows()], ["unresolved_shell_read"] * 2)

    def test_notes_of_one_command_share_the_cap_and_are_not_cut(self):
        self.make_root("app", {f"n{i}.md": "x" for i in range(14)})
        self.text = "y" * 400
        output = self.handle(self.bash("cat " + " ".join(f"n{i}.md" for i in range(14))))
        text = output["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(text, "\n".join(["y" * 400] * 4))
        rows = self.rows()
        self.assertEqual(sum(len(json.loads(r["paths_json"])) for r in rows), 14)
        self.assertEqual(len(self.requests), hooks.MAX_SHELL_NOTES)

    def test_a_file_without_room_is_named_with_what_to_ask_for(self):
        self.make_root("app", {f"n{i}.md": "x" for i in range(5)})
        self.text = "y" * 900
        self.short = "short line"
        text = self.handle(self.bash("cat " + " ".join(f"n{i}.md" for i in range(5))))["hookSpecificOutput"]["additionalContext"]
        self.assertLessEqual(len(text), hooks.MAX_NOTE_CHARS)
        self.assertEqual(text.split("\n"), ["y" * 900] * 2 + ["short line"] * 3)

    def test_shell_payload_with_missing_parts(self):
        for payload in (self.payload("Bash", {}), self.payload("Bash", None), self.payload("Bash", {"command": None})):
            self.assertEqual(self.handle(payload), {})

    def test_level_and_names_only_rows(self):
        self.handle(self.payload("Read", {"file_path": "a.md"}), shell_hooks=True)
        self.handle(self.payload("Glob", {"pattern": "*.md"}, {"filenames": ["a.md"]}))
        self.handle(self.payload("Grep", {"pattern": "x"}, {"filenames": ["a.md"], "mode": "content"}))
        self.handle(self.payload("Grep", {"pattern": "x", "output_mode": "count"}))
        self.assertEqual([(r["coverage_level"], r["outcome"]) for r in self.rows()], [
            ("mcp_file_and_shell_hooks", "ok"), ("mcp_and_file_hooks", "names_only"),
            ("mcp_and_file_hooks", "ok"), ("mcp_and_file_hooks", "names_only")])

    def test_real_trace_chain_stays_consistent(self):
        self.handle(self.bash("cat a.md docs/b.md docs/*.md"), record=trace.record)
        self.assertEqual(trace.verify_chain(self.trace()), (True, 3, None))

    # ---- the summary for the person

    def stop(self, **result):
        summary = {"text": "", "files_shown": 0, "unresolved_shell_reads": 0, **result}
        payload = {"session_id": "s1", "cwd": str(self.root), "hook_event_name": "Stop",
                   "stop_hook_active": False, "last_assistant_message": "done"}
        return self.handle(payload, summary=lambda conn, trace_conn, session: summary)

    def test_stop_shows_the_person_a_message_and_never_continues_the_agent(self):
        self.assertEqual(self.stop(text="2 files.", files_shown=2), {"systemMessage": "2 files."})

    def test_stop_is_silent_without_news(self):
        self.assertEqual(self.stop(), {})
        self.assertNotEqual(self.stop(text="a", files_shown=1, unresolved_shell_reads=1), {})
        self.assertEqual(self.stop(text="a", files_shown=1, unresolved_shell_reads=1), {})
        self.assertEqual(self.stop(text="b", files_shown=1, unresolved_shell_reads=5), {})
        self.assertNotEqual(self.stop(text="c", files_shown=2, unresolved_shell_reads=5), {})

    def test_session_end_has_no_output(self):
        self.assertEqual(self.handle({"hook_event_name": "SessionEnd", "session_id": "s1"}), {})

    def run_contained(self, data: bytes, state=None):
        written: list[str] = []
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            code = hooks.run(lambda: data, lambda: state or self.state, written.append)
        return code, written, errors.getvalue()

    def test_errors_exit_zero_with_one_line_on_stderr(self):
        read = json.dumps(self.payload("Read", {"file_path": "a.md"})).encode()
        cases = {
            "not json": (b"{", None),
            "not an object": (b"[]", None),
            "empty": (b"", None),
            "no index": (read, self.tmp / "absent"),
        }
        for name, (data, state) in cases.items():
            with self.subTest(name):
                code, written, errors = self.run_contained(data, state)
                self.assertEqual((code, written, errors.count("\n")), (0, [], 1))
        self.assertFalse((self.tmp / "absent").exists())

    def test_nothing_is_printed_for_an_unhandled_tool(self):
        data = json.dumps(self.payload("Bash", {"command": "ls"})).encode()
        self.assertEqual(self.run_contained(data), (0, [], ""))


if __name__ == "__main__":
    unittest.main()
