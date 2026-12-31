"""Tests for the inventory and capture step."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

from kblayer import redact, scan, store
from tests_kblayer.helpers import TempCase


def manifest(folder: Path) -> dict:
    """Size, mtime and hash of every file under a folder."""
    return {
        path.relative_to(folder).as_posix(): (
            path.stat().st_size, path.stat().st_mtime_ns,
            hashlib.sha256(path.read_bytes()).hexdigest(),
        )
        for path in folder.rglob("*") if path.is_file()
    }


def make_old(folder: Path, seconds: int = 3600) -> None:
    """Move mtimes into the past, so that the unchanged-file shortcut applies."""
    then = time.time() - seconds
    for path in folder.rglob("*"):
        os.utime(path, (then, then))


class ScanCase(TempCase):
    def items(self, conn, scan_id: int) -> dict:
        rows = conn.execute("SELECT * FROM item WHERE scan_id = ?", (scan_id,))
        return {row["path"]: row for row in rows}

    def scan_files(self, files: dict, **options) -> tuple:
        root = self.make_root("kb", files)
        conn = self.index()
        result = scan.scan(conn, [root], **options)
        return conn, root, result, self.items(conn, result["scan_id"])


class InventoryTests(ScanCase):
    MIXED = {
        "readme.md": "# Hi\n\ntext\n",
        "manual.pdf": b"%PDF-1.7\x00\xff",
        "noextension": "x",
        ".env": "SECRET=1",
        ".obsidian/app.json": "{}",
        "big.md": "x" * 2000,
        "empty.md": b"",
        "latin.txt": "caf\xe9".encode("latin-1"),
        "nul.md": b"a\x00b",
        "wide.md": "hi".encode("utf-16"),
        "bom.md": b"\xef\xbb\xbf# Title\r\n",
        ".git/config": "[core]",
        ".git/objects/aa": b"\x00",
        "sub/node_modules/p/readme.md": "x",
        "env39/pyvenv.cfg": "home = x",
        ".github/CODEOWNERS": "* @team\n",
        ".github/workflows/ci.yml": "on: push\n",
        "api/openapi.yaml": "openapi: 3.0.0\n",
        "package.json": "{}\n",
        "package-lock.json": "{}\n",
        "requirements.txt": "x==1\n",
        "Dockerfile": "FROM x\n",
        "src/app.py": "print(1)\n",
    }
    EXPECTED = {
        "readme.md": ("captured", "doc"),
        "manual.pdf": ("unsupported_type", "other"),
        "noextension": ("captured", "other"),
        ".env": ("hidden", "other"),
        ".obsidian": ("hidden", "other"),
        "big.md": ("oversize", "doc"),
        "empty.md": ("empty", "doc"),
        "latin.txt": ("undecodable", "doc"),
        "nul.md": ("undecodable", "doc"),
        "wide.md": ("undecodable", "doc"),
        "bom.md": ("captured", "doc"),
        ".git": ("dir_not_entered", "other"),
        "sub/node_modules": ("dir_not_entered", "other"),
        "env39": ("dir_not_entered", "other"),
        "nothing": ("empty", "other"),
        ".github/CODEOWNERS": ("captured", "source"),
        ".github/workflows/ci.yml": ("captured", "source"),
        "api/openapi.yaml": ("captured", "source"),
        "package.json": ("captured", "source"),
        "package-lock.json": ("excluded_by_rule", "source"),
        "requirements.txt": ("captured", "source"),
        "Dockerfile": ("captured", "source"),
        "src/app.py": ("captured", "code"),
    }

    def test_every_entry_has_one_state(self):
        (self.make_root("kb", self.MIXED) / "nothing").mkdir()
        conn, _, result, items = self.scan_files({}, max_bytes=1000)
        self.assertEqual(
            {path: (row["state"], row["kind"]) for path, row in items.items()}, self.EXPECTED
        )
        self.assertEqual(result["entries"], len(self.EXPECTED))
        self.assertEqual(sum(result["by_state"].values()), result["entries"])
        self.assertEqual(sum(result["by_kind"].values()), result["entries"])
        for path, row in items.items():
            if row["state"] != "captured":
                self.assertTrue(row["reason"], path)
            self.assertEqual(row["sha256"] is not None, row["state"] == "captured", path)
        self.assertIn("UTF-16", items["wide.md"]["reason"])
        self.assertIn(".pdf", items["manual.pdf"]["reason"])
        self.assertIn("contents not counted", items[".git"]["reason"])

    def test_server_configuration_is_a_source(self):
        files = {"nginx/a.conf": "x 1;\n", "units/a.service": "[Unit]\n", "hosts": "h port=1\n", "Caddyfile": "a {\n}\n",
                 "jobs/a.nomad": "a = 1\n", "b.cfg.j2": "a 1\n", "services.csv": "service,team\na,b\n",
                 "measurements.csv": "a,b\n1,2\n", "page.html.j2": "x\n"}
        items = self.scan_files(files)[3]
        states = {path: row["state"] for path, row in items.items()}
        self.assertEqual(states, {path: "captured" for path in files})
        self.assertEqual({path for path, row in items.items() if row["kind"] == "other"},
                         {"measurements.csv", "page.html.j2"})

    def test_secret_that_cannot_be_withheld_keeps_a_file_out(self):
        files = {"redis.conf": "port 6379\nrequirepass hunter22x\n", "lb.cfg": "listen a\n  stats auth admin:hunter22x\n",
                 "a.service": "[Service]\nEnvironment=DB_PASSWORD=hunter22x\n", "owners.csv": "name,password\na,hunter22x\n"}
        conn, _, _, items = self.scan_files(files)
        states = {path: row["state"] for path, row in items.items()}
        self.assertEqual(states, {"redis.conf": "excluded_by_rule", "lb.cfg": "excluded_by_rule",
                                  "owners.csv": "excluded_by_rule", "a.service": "captured"})
        self.assertIn("line 2", items["redis.conf"]["reason"])
        self.assertNotIn("hunter22x", "\n".join(conn.iterdump()))

    def test_text_and_passages_are_stored(self):
        conn, _, result, items = self.scan_files(self.MIXED, max_bytes=1000)
        text = conn.execute(
            "SELECT text FROM doc_text WHERE sha256 = ?", (items["bom.md"]["sha256"],)
        ).fetchone()["text"]
        self.assertEqual(text, "# Title\r\n")
        self.assertIn("byte order mark", items["bom.md"]["reason"])
        self.assertEqual(store.get_blob(conn, items["bom.md"]["sha256"]), self.MIXED["bom.md"])
        for document in conn.execute("SELECT doc_text_id, text FROM doc_text").fetchall():
            bodies = conn.execute(
                "SELECT body.text FROM passage JOIN body USING (body_hash)"
                " WHERE doc_text_id = ? ORDER BY ord", (document["doc_text_id"],))
            self.assertEqual("".join(row["text"] for row in bodies), document["text"])
        total = conn.execute("SELECT COUNT(*) FROM passage").fetchone()[0]
        self.assertEqual(result["passages"], total)

    def test_manifest_digest(self):
        conn, _, result, items = self.scan_files({"a.md": "x", "b.pdf": "y"})
        row = conn.execute("SELECT * FROM scan").fetchone()
        expected = [["kb", "a.md", "captured", store.sha256_hex(b"x")],
                    ["kb", "b.pdf", "unsupported_type", ""]]
        self.assertEqual(row["manifest_digest"], store.digest(expected))
        self.assertIsNotNone(row["finished_at"])
        self.assertFalse(conn.in_transaction)

    def test_scan_changes_nothing_under_the_root(self):
        root = self.make_root("kb", self.MIXED)
        before = manifest(root)
        scan.scan(self.index(), [root])
        self.assertEqual(manifest(root), before)

    def test_empty_root_is_recorded(self):
        _, _, _, items = self.scan_files({})
        self.assertEqual(items["."]["state"], "empty")


class UnknownTypeTests(ScanCase):
    """Files whose type is not known by their name: their content decides."""

    def test_text_is_captured_and_binary_is_not(self):
        files = {"calls.puml": "@startuml\n[payroll] --> [ledger]\n@enduml\n", "Makefile": "run:\n\tpython x.py\n",
                 "a.weird": b"\x89\x00\x01", "b.weird": "caf\xe9".encode("latin-1"), "photo.png": "text\n",
                 "c.weird": "a\x01\x02\x03b\n"}
        items = self.scan_files(files)[3]
        self.assertEqual({path: (row["state"], row["kind"]) for path, row in items.items()}, {
            "calls.puml": ("captured", "other"), "Makefile": ("captured", "other"),
            "a.weird": ("unsupported_type", "other"), "b.weird": ("unsupported_type", "other"),
            "photo.png": ("unsupported_type", "other"), "c.weird": ("excluded_by_rule", "other")})
        self.assertIn("not text", items["a.weird"]["reason"])

    def test_what_tools_write_is_left_out_with_the_reason(self):
        rows = "".join(f"{n},{n * 3},north\n" for n in range(300))
        files = {"cargo.lock": "a\n", "go.sum": "a\n", "app.min.css": "a\n", "app.js.map": "{}\n", "run.log": "a\n",
                 "logo.svg": "<svg/>\n", "LICENSE": "a\n", "gradlew": "a\n",
                 "made.xyz": "# Code generated by a tool. DO NOT EDIT.\nx\n", "rows.csv": rows,
                 "packed.xyz": "a=1;" * 2_000, "blob.xyz": ("QUJD" * 19 + "\n") * 30}
        items = self.scan_files(files)[3]
        self.assertEqual({path for path, row in items.items() if row["state"] != "excluded_by_rule"}, set())
        self.assertTrue(all(row["reason"] for row in items.values()))
        self.assertIn("generated", items["made.xyz"]["reason"])
        self.assertIn("data dump", items["rows.csv"]["reason"])

    def test_key_files_are_never_opened(self):
        root = self.make_root("kb", {".env": "A=1\n", "server.pem": "a\n", "id_rsa": "a\n", "app.tfstate": "a\n",
                                     "credentials": "a\n", "prod.key": "a\n"})
        opened = []
        real = scan._read_bytes
        with mock.patch.object(scan, "_read_bytes", lambda path, status: opened.append(path) or real(path, status)):
            conn = self.index()
            scan.scan(conn, [root])
        self.assertEqual(opened, [])
        states = dict(conn.execute("SELECT path, state FROM item").fetchall())
        self.assertEqual(states.pop(".env"), "hidden")
        self.assertEqual(set(states.values()), {"excluded_by_rule"})

    def test_secrets_are_withheld_in_every_notation(self):
        secret = "Zk93hfQ2x81"
        files = {"a.apib": f"# API\n\n    db_password: {secret}\n", "b.xyz": f"API_TOKEN={secret}\nport = 8080\n",
                 "c.xyz": f'{{"client_secret": "{secret}"}}\n', "d.xyz": f"<x>\n<password>{secret}</password>\n</x>\n",
                 "Procfile": f"web: run --db postgres://app:{secret}@db/x\n"}
        conn, _, _, items = self.scan_files(files)
        self.assertEqual({row["state"] for row in items.values()}, {"captured"})
        self.assertNotIn(secret, "\n".join(conn.iterdump()))
        self.assertIn("port = 8080", "\n".join(row[0] for row in conn.execute("SELECT text FROM doc_text")))
        for path, text in files.items():
            once = redact.redact(text, "other", path)
            self.assertEqual(redact.redact(once.text, "other", path).text, once.text)

    def test_a_secret_that_cannot_be_withheld_keeps_the_file_out(self):
        secret = "hunter22x"
        files = {"a.xyz": f"port 6379\nrequirepass {secret}\n", "b.xyz": f"name;password\na;{secret}\n",
                 "c.xyz": f"stats auth admin:{secret}\n"}
        conn, _, _, items = self.scan_files(files)
        self.assertEqual({row["state"] for row in items.values()}, {"excluded_by_rule"})
        self.assertNotIn(secret, "\n".join(conn.iterdump()))


class FileSystemTests(ScanCase):
    @unittest.skipUnless(os.name == "nt", "junctions exist on Windows only")
    def test_junction_is_not_followed(self):
        root = self.make_root("kb", {"real/a.md": "x"})
        subprocess.run(["cmd", "/c", "mklink", "/J", str(root / "loop"), str(root)],
                       check=True, capture_output=True)
        try:
            _, _, _, items = self.scan_files({})
            self.assertEqual(items["loop"]["state"], "link_not_followed")
            self.assertEqual(set(items), {"loop", "real/a.md"})
        finally:
            os.rmdir(root / "loop")

    def test_symlink_is_not_followed(self):
        root = self.make_root("kb", {"a.md": "x"})
        try:
            os.symlink(root / "a.md", root / "link.md")
        except OSError:
            self.skipTest("creating symbolic links is not permitted here")
        _, _, _, items = self.scan_files({})
        self.assertEqual(items["link.md"]["state"], "link_not_followed")

    @unittest.skipUnless(os.name == "nt", "mandatory locks and attributes are Windows features")
    def test_locked_and_hidden_attribute(self):
        import msvcrt

        root = self.make_root("kb", {"locked.md": "secret", "attr.md": "x"})
        subprocess.run(["attrib", "+h", str(root / "attr.md")], check=True)
        with open(root / "locked.md", "r+b") as handle:
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 6)
            _, _, _, items = self.scan_files({})
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 6)
        self.assertEqual(items["locked.md"]["state"], "denied")
        self.assertEqual(items["attr.md"]["state"], "hidden")
        self.assertIn("attribute", items["attr.md"]["reason"])

    @unittest.skipUnless(os.name == "nt", "path length limit is a Windows feature")
    def test_path_over_260_characters(self):
        root = self.make_root("kb", {"a.md": "x"})
        relative = "/".join(["d" * 60] * 6) + "/deep.md"
        target = Path(scan._os_path(store.posix(root) + "/" + relative))
        os.makedirs(target.parent)
        target.write_bytes(b"deep")
        try:
            _, _, _, items = self.scan_files({})
            self.assertEqual(items[relative]["state"], "captured")
        finally:
            shutil.rmtree(scan._os_path(store.posix(root)))

    def test_directory_that_cannot_be_listed(self):
        real = os.scandir

        def refuse(path):
            if str(path).endswith("private"):
                raise PermissionError(13, "Permission denied")
            return real(path)

        self.make_root("kb", {"private/a.md": "x", "b.md": "y"})
        with mock.patch("kblayer.scan.os.scandir", refuse):
            _, _, _, items = self.scan_files({})
        self.assertEqual(items["private"]["state"], "denied")
        self.assertEqual(items["b.md"]["state"], "captured")

    def test_file_changed_or_removed_while_read(self):
        root = self.make_root("kb", {"grow.md": "x", "gone.md": "y"})
        real = open

        def disturb(path, *args):
            if str(path).endswith("grow.md"):
                with real(path, "ab") as handle:
                    handle.write(b"more")
            else:
                os.remove(path)
            return real(path, *args)

        with mock.patch("kblayer.scan.open", disturb, create=True):
            _, _, _, items = self.scan_files({})
        self.assertEqual(items["grow.md"]["state"], "changed_during_read")
        self.assertEqual(items["gone.md"]["state"], "changed_during_read")


class RescanTests(ScanCase):
    FILES = {"a.md": "# A\n\none\n", "b.md": "# B\n\ntwo\n", "copy.md": "# A\n\none\n"}

    def splits_during(self, conn, root) -> tuple[dict, int]:
        with mock.patch("kblayer.scan.split.split", wraps=scan.split.split) as spy:
            return scan.scan(conn, [root]), spy.call_count

    def test_unchanged_rescan_reuses_everything(self):
        for old in (False, True):
            with self.subTest(old=old):
                root = self.make_root(f"kb{old}", self.FILES)
                if old:
                    make_old(root)
                conn = self.index()
                first, calls = self.splits_during(conn, root)
                if not old:
                    self.assertEqual((calls, first["reused"]), (2, 1))
                with mock.patch("kblayer.scan._read_bytes", wraps=scan._read_bytes) as reads:
                    second, calls = self.splits_during(conn, root)
                self.assertEqual(calls, 0)
                self.assertEqual(reads.call_count, 0 if old else 3)
                self.assertEqual(second["reused"], 3)
                self.assertEqual(second["passages"], first["passages"])
                self.assertEqual(len(self.items(conn, second["scan_id"])), 3)
                digests = [row[0] for row in conn.execute(
                    "SELECT manifest_digest FROM scan ORDER BY scan_id DESC LIMIT 2")]
                self.assertEqual(digests[0], digests[1])

    def test_edit_splits_only_that_file(self):
        root = self.make_root("kb", self.FILES)
        make_old(root)
        conn = self.index()
        scan.scan(conn, [root])
        (root / "b.md").write_bytes(b"# B\n\nsix\n")  # same size
        result, calls = self.splits_during(conn, root)
        self.assertEqual((calls, result["reused"]), (1, 2))
        self.assertEqual(scan.current_item(conn, 1, "b.md")["sha256"],
                         store.sha256_hex(b"# B\n\nsix\n"))

    def test_deleted_file_leaves_only_the_new_scan(self):
        conn, root, first, _ = self.scan_files(self.FILES)
        (root / "b.md").unlink()
        second = scan.scan(conn, [root])
        self.assertIn("b.md", self.items(conn, first["scan_id"]))
        self.assertNotIn("b.md", self.items(conn, second["scan_id"]))
        self.assertIsNone(scan.current_item(conn, 1, "b.md"))

    def test_new_rules_version_rebuilds_passages(self):
        conn, root, first, _ = self.scan_files(self.FILES)
        with mock.patch("kblayer.scan.CANON_VERSION", "next"):
            second = scan.scan(conn, [root])
        self.assertEqual(second["passages"], first["passages"])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM doc_text").fetchone()[0], 2)

    def test_failed_scan_leaves_nothing(self):
        root = self.make_root("kb", self.FILES)
        conn = self.index()
        with mock.patch("kblayer.scan.split.split", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                scan.scan(conn, [root])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM scan").fetchone()[0], 0)


class RootTests(ScanCase):
    def test_several_roots_and_resolve_path(self):
        first = self.make_root("one", {"docs/a.md": "x", "same.md": "1"})
        second = self.make_root("two", {"docs/b.md": "y", "same.md": "2"})
        twin = self.make_root("group/one", {"c.md": "z"})
        conn = self.index()
        result = scan.scan(conn, [first, second, twin, first])
        self.assertEqual(result["entries"], 5)
        roots = {row["path"]: row for row in conn.execute("SELECT * FROM root")}
        self.assertEqual(len({row["label"] for row in roots.values()}), 3)
        two = roots[store.posix(second)]["root_id"]
        self.assertEqual(scan.resolve_path(conn, str(second / "docs" / "b.md")), (two, "docs/b.md"))
        self.assertEqual(scan.resolve_path(conn, str(second / "new.md")), (two, "new.md"))
        self.assertEqual(scan.resolve_path(conn, "docs/b.md"), (two, "docs/b.md"))
        self.assertEqual(scan.resolve_path(conn, "./docs/../docs/b.md"), (two, "docs/b.md"))
        for path in ("same.md", "unknown.md", "../x.md", "", str(self.tmp / "x.md"),
                     str(self.roots / "two-more" / "b.md")):
            self.assertIsNone(scan.resolve_path(conn, path), path)
        if os.name == "nt":
            self.assertEqual(scan.resolve_path(conn, "DOCS\\B.md"), (two, "docs/b.md"))
            upper = str(second / "docs" / "b.md").upper()
            self.assertEqual(scan.resolve_path(conn, upper), (two, "docs/b.md"))

    def test_nested_roots(self):
        outer = self.make_root("outer", {"in/a.md": "x"})
        conn = self.index()
        scan.scan(conn, [outer, outer / "in"])
        path = str(outer / "in" / "a.md")
        self.assertEqual(scan.resolve_path(conn, path)[1], "a.md")
        scan.scan(conn, [outer])
        self.assertEqual(scan.resolve_path(conn, path)[1], "in/a.md")

    def test_state_directory_inside_a_root_is_refused(self):
        root = self.make_root("kb", {"a.md": "x"})
        conn = store.open_index(root / "state")
        self._conns.append(conn)
        with self.assertRaises(ValueError):
            scan.scan(conn, [root])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM root").fetchone()[0], 0)

    def test_bad_roots_are_refused(self):
        root = self.make_root("kb", {"a.md": "x"})
        conn = self.index()
        for roots in ([], [root / "missing"], [root, root / "a.md"]):
            with self.assertRaises(ValueError):
                scan.scan(conn, roots)


class TimingTests(ScanCase):
    def test_report_time_for_2000_files(self):
        text = "# Service {n}\n\nTimeout is {n}s.\n\n- a{n}\n- b\n\n| k | v |\n|---|---|\n| x | {n} |\n"
        root = self.make_root("kb", {
            f"d{number % 40}/f{number}.md": text.replace("{n}", str(number))
            for number in range(2000)
        })
        make_old(root)
        conn = self.index()
        for label in ("first scan", "unchanged rescan"):
            started = time.perf_counter()
            result = scan.scan(conn, [root])
            print(f"\n2,000 files, {label}: {time.perf_counter() - started:.2f} s", file=sys.stderr)
        self.assertEqual(result["reused"], 2000)


if __name__ == "__main__":
    unittest.main()
