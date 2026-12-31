"""Tests for kblayer.coverage: shell commands, and the processing coverage receipt."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from kblayer import coverage, store, trace
from tests_kblayer.helpers import TempCase

FILES = {"a.md": "a\n", "b.md": "b\n", "docs/c.md": "c\n", "docs/d e.md": "d\n", "data.json": "{}",
         "run.sh": "cat a.md\n", "run.py": "print(1)\n"}

#: command, files read, whether something stays unresolved
BASH = [
    # plain readers
    ("cat a.md", "a.md", False),
    ("cat a.md b.md", "a.md b.md", False),
    ("cat -n 'docs/d e.md'", "docs/d e.md", False),
    ("cat docs/d\\ e.md", "docs/d e.md", False),
    ("/usr/bin/cat ./a.md", "a.md", False),
    ("head -20 a.md", "a.md", False),
    ("head -n 20 a.md b.md", "a.md b.md", False),
    ("tail -n +5 docs/c.md", "docs/c.md", False),
    ("tail -c 100 a.md", "a.md", False),
    ("less +G a.md", "a.md", False),
    ("more a.md", "a.md", False),
    ("sed -n '1,20p' a.md", "a.md", False),
    ("sed -n -e 5p -e 7p a.md", "a.md", False),
    ("awk -F: '{print $1}' a.md", "a.md", False),
    ("awk -v n=3 'NR==n' a.md b.md", "a.md b.md", False),
    ("nl -b a a.md", "a.md", False),
    ("jq '.name' data.json", "data.json", False),
    ("diff a.md b.md", "a.md b.md", False),
    # searches
    ("grep timeout a.md", "a.md", False),
    ("grep -n -A 3 'x|y$' a.md docs/c.md", "a.md docs/c.md", False),
    ("grep -e one -e two a.md", "a.md", False),
    ("grep -rn timeout a.md", "a.md", False),
    ("rg -n --glob '*.md' timeout docs/c.md", "docs/c.md", False),
    ("grep -l timeout a.md", "", False),
    ("grep -q timeout a.md", "", False),
    ("grep -rn timeout docs", "", True),
    ("grep -rn timeout .", "", True),
    ("rg timeout", "", True),
    ("rg -l timeout docs", "", False),
    # pipelines, lists, redirection
    ("cat a.md | head -5", "a.md", False),
    ("cat a.md | grep x | sort -k 2 | uniq -c", "a.md", False),
    ("cat a.md 2>/dev/null", "a.md", False),
    ("cat a.md 2>&1 | tail -3", "a.md", False),
    ("cat a.md && cat b.md; tail docs/c.md", "a.md b.md docs/c.md", False),
    ("sort < a.md", "a.md", False),
    ("while read line; do echo \"$line\"; done < a.md", "a.md", False),
    ("cd docs && cat c.md", "docs/c.md", False),
    ("(cd docs; cat c.md); cat a.md", "docs/c.md a.md", False),
    ("echo $(cat a.md)", "a.md", False),
    ("echo `cat a.md`", "a.md", False),
    ("diff <(sort a.md) <(sort b.md)", "a.md b.md", False),
    ("LC_ALL=C sudo -n timeout 5 cat a.md", "a.md", False),
    ("cat a.md # and b.md", "a.md", False),
    ("cat a.md \\\n  b.md", "a.md b.md", False),
    # read, but not shown
    ("cat a.md > copy.md", "", False),
    ("cat a.md | wc -l", "", False),
    ("cat a.md | grep -c x", "", False),
    ("sed -i 's/a/b/' a.md", "", False),
    # nested shells and inline code
    ("bash -c 'cat a.md'", "a.md", False),
    ("bash -lc \"cd docs && cat c.md\"", "docs/c.md", False),
    ("powershell -NoProfile -Command \"Get-Content a.md\"", "a.md", False),
    ("cmd /c type a.md", "a.md", False),
    ("python -c \"print(open('a.md').read())\"", "a.md", False),
    ("python3 -c \"from pathlib import Path; print(Path('docs/c.md').read_text())\"", "docs/c.md", False),
    ("py -3.12 - <<'EOF'\nwith open('a.md', encoding='utf-8') as f:\n    print(f.read())\nEOF", "a.md", False),
    ("python -c \"open('new.md', 'w').write('x')\"", "", False),
    ("python -m json.tool data.json", "data.json", False),
    ("perl -ne 'print if 1..5' a.md", "a.md", False),
    # nothing is read
    ("ls -la docs", "", False),
    ("git status && git log --oneline", "", False),
    ("echo 'cat a.md'", "", False),
    ("cat <<'EOF' > new.md\ncat a.md\nEOF", "", False),
    ("find . -name '*.md'", "", False),
    ("python -c \"print(1 + 1)\"", "", False),
    ("cp a.md z.md", "", False),
    # cannot be resolved
    ("cat *.md", "", True),
    ("cat docs/{c,x}.md", "", True),
    ("cat a.md docs/*.md", "a.md", True),
    ("cat \"$FILE\"", "", True),
    ("cat $(git ls-files)", "", True),
    ("for f in a.md b.md; do cat \"$f\"; done", "", True),
    ("find . -name '*.md' -exec cat {} \\;", "", True),
    ("find . -name '*.md' | xargs cat", "", True),
    ("ls | xargs -n 1 grep -n timeout", "", True),
    ("bash run.sh", "", True),
    ("./run.sh", "", True),
    ("python run.py", "", True),
    ("python -c \"import sys; print(open(sys.argv[1]).read())\" a.md", "", True),
    ("node -e \"console.log(require('fs').readFileSync('a.md','utf8'))\"", "", True),
    ("cat missing.md", "", True),
    ("cd \"$DIR\" && cat a.md", "", True),
    ("cat 'a.md", "", True),
    ("git show HEAD:a.md", "", True),
    ("git diff", "", True),
    ("git diff --stat", "", False),
    ("powershell -EncodedCommand ZwBjAA==", "", True),
    ("cat //server/share/a.md", "", True),
]

POWERSHELL = [
    ("Get-Content a.md", "a.md", False),
    ("gc a.md, b.md", "a.md b.md", False),
    ("cat a.md", "a.md", False),
    ("type a.md", "a.md", False),
    ("Get-Content -Path 'docs\\d e.md' -Raw", "docs/d e.md", False),
    ("Get-Content -LiteralPath a.md -TotalCount 5", "a.md", False),
    ("Get-Content a.md -Tail 20 -Encoding utf8", "a.md", False),
    ("Get-Content -Path:a.md", "a.md", False),
    ("(Get-Content a.md)[0..5]", "a.md", False),
    ("$text = Get-Content a.md -Raw; $text.Length", "a.md", False),
    ("Get-Content a.md | Select-Object -First 5", "a.md", False),
    ("Get-Content a.md | Select-String timeout", "a.md", False),
    ("Select-String -Path a.md,b.md -Pattern 'timeout'", "a.md b.md", False),
    ("Select-String timeout docs\\c.md -Context 2,3", "docs/c.md", False),
    ("sls -Pattern x -Path a.md -SimpleMatch", "a.md", False),
    ("findstr /n /c:\"time out\" a.md", "a.md", False),
    ("findstr timeout a.md b.md", "a.md b.md", False),
    ("rg -n timeout a.md", "a.md", False),
    ("Set-Location docs; Get-Content c.md", "docs/c.md", False),
    ("if (Test-Path a.md) { Get-Content a.md }", "a.md", False),
    ("[System.IO.File]::ReadAllText('a.md')", "a.md", False),
    ("Get-Content a.md 2>$null", "a.md", False),
    ("python -c \"print(open('a.md').read())\"", "a.md", False),
    # read, but not shown; or nothing read
    ("Get-Content a.md | Set-Content copy.md", "", False),
    ("Get-Content a.md | Measure-Object -Line", "", False),
    ("Select-String timeout a.md -Quiet", "", False),
    ("Get-ChildItem -Recurse -Filter *.md", "", False),
    ("Write-Output 'Get-Content a.md'", "", False),
    # cannot be resolved
    ("Get-Content *.md", "", True),
    ("Get-Content $path", "", True),
    ("Get-Content (Join-Path docs c.md)", "", True),
    ("Get-ChildItem *.md | Get-Content", "", True),
    ("Get-ChildItem docs | Select-String timeout", "", True),
    ("Get-ChildItem | ForEach-Object { Get-Content $_.FullName }", "", True),
    ("foreach ($f in 'a.md','b.md') { gc $f }", "", True),
    ("findstr /s timeout *.md", "", True),
    ("[IO.File]::ReadAllText($path)", "", True),
    ("powershell -File run.ps1", "", True),
    ("pwsh -enc ZwBjAA==", "", True),
    (".\\run.ps1", "", True),
    ("Get-Content 'a.md", "", True),
]


class ShellReadsTest(TempCase):
    def setUp(self) -> None:
        super().setUp()
        self.root = self.make_root("app", FILES)

    def check_table(self, table, dialect: str) -> None:
        for command, expected, unresolved in table:
            with self.subTest(command):
                got = coverage.shell_reads(command, str(self.root), dialect)
                names = {Path(p).relative_to(self.root).as_posix() for p in got.paths}
                wanted = {name for name in FILES if name in expected} if expected else set()
                self.assertEqual((names, bool(got.unresolved)), (wanted, unresolved), got)

    def test_bash(self):
        self.check_table(BASH, "bash")

    def test_powershell(self):
        self.check_table(POWERSHELL, "powershell")

    def test_the_tables_are_large_enough(self):
        self.assertGreaterEqual(len(BASH) + len(POWERSHELL), 60)

    def test_absolute_and_git_bash_drive_paths(self):
        path = (self.root / "a.md").as_posix()
        forms = [path]
        if os.name == "nt":
            forms.append(f"/{path[0].lower()}{path[2:]}")
        for form in forms:
            with self.subTest(form):
                got = coverage.shell_reads(f'cat "{form}"', str(self.tmp))
                self.assertEqual([Path(p) for p in got.paths], [self.root / "a.md"])

    def test_working_folder_that_already_moved(self):
        """After 'cd docs && cat c.md' the hook may be told that the folder is docs."""
        got = coverage.shell_reads("cd docs && cat c.md", str(self.root / "docs"))
        self.assertEqual([Path(p) for p in got.paths], [self.root / "docs" / "c.md"])

    def test_very_long_command(self):
        self.assertTrue(coverage.shell_reads("cat a.md " + "x" * 30_000, str(self.root)).unresolved)

    def test_random_text_never_raises(self):
        pieces = ["cat", " ", "'", '"', "$(", ")", "`", "{", "}", "|", "<", "<<", ">", "&", "a.md",
                  "\\", "\n", ";", "@(", "$", "-e", "python", "-c", "[", "*", ","]
        import random

        chooser = random.Random(7)
        for _ in range(3000):
            command = "".join(chooser.choice(pieces) for _ in range(chooser.randint(1, 14)))
            for dialect in ("bash", "powershell"):
                coverage.shell_reads(command, str(self.root), dialect)


class ReceiptTest(TempCase):
    """Rows are written directly for the scan and through trace.record for the exposure."""

    def setUp(self) -> None:
        super().setUp()
        self.conn, self.trace_conn = self.index(), self.trace()
        self.sha: dict[tuple, str] = {}
        for number, label in enumerate(("app", "wiki"), start=1):
            path = store.posix(self.make_root(label, {}))
            self.conn.execute("INSERT INTO root VALUES (?, ?, ?)", (number, path, label))
        self.add_scan(1, {(1, "docs/a.md"): "a", (1, "docs/b.md"): "b", (1, "docs/c.md"): "c",
                          (1, "README.md"): "app readme", (2, "README.md"): "wiki readme"})

    def add_scan(self, scan_id, files):
        self.conn.execute("INSERT INTO scan VALUES (?, 't', 't', 'm', '0')", (scan_id,))
        for (root_id, path), text in files.items():
            sha = store.put_blob(self.conn, text.encode())
            self.conn.execute("INSERT INTO item VALUES (?, ?, ?, 'captured', '', 'doc', ?, 1, 0)",
                              (scan_id, root_id, path, sha))
            doc = self.conn.execute("INSERT OR IGNORE INTO doc_text(sha256, canon_version, text) "
                                    "VALUES (?, 'c', ?)", (sha, text))
            if doc.rowcount:
                self.conn.execute(
                    "INSERT INTO passage(doc_text_id, ord, start_char, end_char, start_line, end_line, "
                    "kind, body_hash) VALUES (?, 0, 0, ?, 1, 1, 'para', ?)",
                    (doc.lastrowid, len(text), store.put_body(self.conn, text)))
        self.conn.execute("INSERT INTO item VALUES (?, 1, 'docs/x.pdf', 'unsupported_type', '.pdf', "
                          "'other', NULL, 1, 0)", (scan_id,))
        self.conn.commit()

    def add(self, tool, paths=(), surface="hook", outcome="ok", session="s1", scan_id=1, **more):
        trace.record(self.trace_conn, session_id=session, agent="claude-code", surface=surface,
                     tool=tool, paths=paths, outcome=outcome, scan_id=scan_id,
                     coverage_level="mcp_file_and_shell_hooks", **more)

    def path(self, name, root="app"):
        return str(self.roots / root / name)

    def receipt(self, *expect, session="s1"):
        return coverage.receipt(self.conn, self.trace_conn, session, list(expect or ["docs/**"]))

    def names(self, entries):
        return [entry["path"] for entry in entries]

    def test_exposed_named_only_and_not_exposed(self):
        self.add("Read", [self.path("docs/a.md")])
        self.add("Bash", [self.path("docs/a.md")])
        self.add("Glob", [self.path("docs/a.md"), self.path("docs/b.md")], outcome="names_only")
        self.add("Read", [self.path("docs/c.md")], session="other")
        got = self.receipt()
        self.assertEqual(self.names(got["exposed"]), ["docs/a.md"])
        self.assertEqual(got["exposed"][0]["surfaces"], ["hook:Read", "hook:Bash"])
        self.assertEqual(self.names(got["named_only"]), ["docs/b.md"])
        self.assertEqual(self.names(got["not_exposed"]), ["docs/c.md"])
        self.assertEqual(self.names(got["matched_but_not_captured"]), ["docs/x.pdf"])
        self.assertEqual(got["message"], "1 of 3 expected files were exposed to the agent.")

    def test_unresolved_reads_make_the_absence_uncertain(self):
        self.add("Bash", outcome="unresolved_shell_read")
        self.add("Grep")
        got = self.receipt()
        self.assertEqual((got["uncertain"]["unresolved_shell_reads"],
                          got["uncertain"]["searches_without_file_names"]), (1, 1))
        self.assertIn("may still have been shown", got["message"])

    def test_same_relative_path_in_two_roots(self):
        self.add("kb_find", ["README.md"], surface="mcp", passages=[store.body_hash("wiki readme")])
        got = self.receipt("README.md")
        self.assertEqual([entry["root"] for entry in got["exposed"]], ["wiki"])
        self.add("kb_find", ["README.md"], surface="mcp", session="s2")
        self.assertEqual(self.receipt("README.md", session="s2")["uncertain"]["paths_in_several_roots"],
                         ["README.md"])

    def test_status_tools_do_not_expose_content(self):
        self.add("kb_check", ["docs/a.md"], surface="mcp")
        self.assertEqual(self.receipt()["exposed"], [])

    def test_older_version(self):
        self.add("Read", [self.path("docs/a.md")])
        self.add("Read", [self.path("docs/b.md")])
        self.add_scan(2, {(1, "docs/a.md"): "a changed", (1, "docs/b.md"): "b"})
        flags = {e["path"]: e["older_version_shown"] for e in self.receipt()["exposed"]}
        self.assertEqual(flags, {"docs/a.md": True, "docs/b.md": False})

    def test_empty_session_label_glob_and_glob_without_match(self):
        got = self.receipt("app/docs/a.md", "nothing/*", session="none")
        self.assertIn("Nothing was recorded", got["message"])
        self.assertEqual(self.names(got["not_exposed"]), ["docs/a.md"])
        self.assertEqual(got["globs_without_match"], ["nothing/*"])

    def test_wording(self):
        text = str(self.receipt()).lower()
        self.assertIn("processing coverage receipt", text)
        for phrase in ("proof of reading", "guaranteed", "verified"):
            self.assertNotIn(phrase, text)

    def test_wrong_use(self):
        with self.assertRaises(ValueError):
            coverage.receipt(self.conn, self.trace_conn, "s1", [])


if __name__ == "__main__":
    unittest.main()
