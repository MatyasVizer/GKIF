"""No planted secret may be found in the state directory or in anything that is served."""

from __future__ import annotations

import json
import unittest
import zlib

from kblayer import alerts, api, hooks, pipeline, scan, store, trace, verify
from tests_kblayer.helpers import TempCase

#: One secret per place, so that a leak names the place.
PLANTED = {
    "yaml": "yamlPw7Qz", "yaml_env": "yamlEnv8Rk", "url": "urlPw5Tn", "block": "blockPw3Vd", "k8s": "azhzU2VjcmV0",
    "env": "envPw4Wm", "header": "hdrTok6Ysq", "properties": "propPw9Xc", "json": "jsonPw2Lb", "toml": "tomlPw6Hf",
    "python": "pyPw8Gj", "default": "dfltPw1Ns", "typescript": "tsPw3Mk", "shell": "shPw5Bt",
    "fence": "fencePw7Dw", "inline": "inlinePw2Fz", "table": "tablePw4Kp", "docker": "dockPw6Jr",
    "pem": "MIIEplantedKeyBody0123", "certificate": "MIICplantedCertBody4567",
}
P = PLANTED
FILES = {
    "services/quillfin/deploy.yaml": f"""\
apiVersion: apps/v1
kind: Deployment
metadata:
  name: quillfin
spec:
  replicas: 3
  template:
    spec:
      containers:
        - name: quillfin
          image: x/quillfin:2.4.1
          env:
            - name: QUILLFIN_TIMEOUT
              value: "30s"
            - name: DB_PASSWORD
              value: {P['yaml_env']}
            - name: DB_URL
              value: postgres://app:{P['url']}@marblewick:5432/app
---
apiVersion: v1
kind: Secret
metadata:
  name: quillfin
data:
  anything: {P['k8s']}
""",
    "services/quillfin/config/settings.yaml":
        f"db:\n  password: {P['yaml']}\n  pool-size: 12\nclient_secret: |\n  {P['block']}\n",
    "services/quillfin/config/production.env":
        f"QUILLFIN_PORT=7030\nPORT=7030\nDB_PASSWORD={P['env']}\nHEADER=Authorization: Bearer {P['header']}\n"
        "CACHE_HOST=marblewick\n",
    "services/quillfin/app.properties": f"server.port=7030\nspring.datasource.password={P['properties']}\n",
    "services/quillfin/appsettings.json": json.dumps({"limits": {"max-retries": 4}, "ApiKey": P["json"]}),
    "services/quillfin/settings.toml": f'[db]\npassword = "{P["toml"]}"\npool-size = 12\n',
    "services/quillfin/Dockerfile": f"FROM x\nENV NPM_TOKEN={P['docker']}\nEXPOSE 7030\n",
    "services/quillfin/main.py":
        f'import os\nPASSWORD = "{P["python"]}"\npw = os.getenv("DB_PASSWORD", "{P["default"]}")\n'
        f'KEY = """-----BEGIN PRIVATE KEY-----\n{P["pem"]}\n-----END PRIVATE KEY-----"""\n',
    "services/quillfin/main.ts": f"const apiKey = '{P['typescript']}';\n",
    "services/quillfin/run.sh": f"export DB_PASSWORD={P['shell']}\n",
}
WIKI = {"quillfin.md": f"""\
# quillfin

Sign in with password `{P['inline']}` on host marblewick.

- Port: 7031
- Timeout: 45s

| Key | Value |
|---|---|
| `DB_PASSWORD` | `{P['table']}` |
| `QUILLFIN_TIMEOUT` | `45s` |

```yaml
password: {P['fence']}
QUILLFIN_TIMEOUT: 45s
```

-----BEGIN CERTIFICATE-----
{P['certificate']}
-----END CERTIFICATE-----
"""}


class SecretsCase(TempCase):
    def assert_clean(self, content: bytes | str, where: str) -> None:
        data = content if isinstance(content, bytes) else content.encode("utf-8")
        for place, secret in PLANTED.items():
            at = data.find(secret.encode())
            if at >= 0:
                self.fail(f"the secret of {place!r} is in {where}: {data[max(0, at - 80):at + 40]!r}")

    def assert_state_clean(self) -> None:
        """Search every byte of the state directory, and inside the compressed blobs."""
        for conn in self._conns:
            conn.close()
        self._conns.clear()
        names = {path.name for path in self.state.iterdir()}
        self.assertIn("index.sqlite", names)
        for path in self.state.iterdir():
            self.assert_clean(path.read_bytes(), path.name)
        for row in self.index().execute("SELECT raw FROM blob"):
            self.assert_clean(zlib.decompress(row["raw"]), "a stored blob")


class PlantedSecretsTest(SecretsCase):
    def setUp(self):
        super().setUp()
        self.shop = self.make_root("shop", FILES)
        self.wiki = self.make_root("wiki", WIKI)
        self.result = pipeline.run(self.state, [self.shop, self.wiki])

    def test_nothing_stored_or_served_holds_a_secret(self):
        self.assertTrue(self.result["ok"], self.result)
        conn, trace_conn = self.index(), self.trace()
        served = {"scan": self.result, "status": api.status(conn)}
        paths = [self.shop / name for name in FILES] + [self.wiki / name for name in WIKI]
        for number, path in enumerate(paths):
            served[f"check {path.name} {number}"] = api.check(conn, [{"path": str(path)}])
            served[f"note {path.name} {number}"] = api.note(
                conn, {"tool": "Read", "path": str(path), "session_id": "s", "first_in_session": True})
        for query in ("DB_PASSWORD", "password", "quillfin", "PRIVATE KEY", "certificate", "marblewick",
                      "QUILLFIN_TIMEOUT", "NPM_TOKEN", "apiKey"):
            served[f"find {query}"] = found = api.find(conn, query)
            self.assertTrue(found["passages"] or query == "apiKey", query)
        for table, column in (("body", "body_hash"), ("finding", "finding_id")):
            for row in conn.execute(f"SELECT {column} FROM {table}").fetchall():
                served[f"evidence {row[0]}"] = api.evidence(conn, row[0])
        collected = alerts.collect(conn)
        self.assertTrue(collected["alerts"])
        for name, answer in served.items():
            self.assert_clean(json.dumps(answer, ensure_ascii=False), name)
        for fmt in ("markdown", "html", "json", "sarif"):
            self.assert_clean(alerts.render(collected, fmt), f"the {fmt} report")

        for path in paths:
            hooks.handle({"hook_event_name": "PostToolUse", "session_id": "s", "tool_name": "Read",
                          "tool_input": {"file_path": str(path)}, "tool_response": {}}, self.state)
        trace.record(trace_conn, session_id="s", agent="cli", surface="cli", tool="kb_find",
                     query_text=f"DB_PASSWORD={P['env']}", store_query=True, coverage_level="cli_only")
        self.assertGreater(trace_conn.execute("SELECT COUNT(*) FROM trace").fetchone()[0], 1)
        self.assert_state_clean()

    def test_ordinary_values_beside_them_are_stored_and_compared(self):
        conn = self.index()
        stored = "\n".join(row[0] for row in conn.execute("SELECT text FROM doc_text"))
        for text in ("QUILLFIN_PORT=7030", 'value: "30s"', "CACHE_HOST=marblewick", "pool-size: 12",
                     "@marblewick:5432/app", '"max-retries": 4', "EXPOSE 7030"):
            self.assertIn(text, stored)
        details = [json.loads(row[0]) for row in conn.execute(
            "SELECT detail_json FROM finding WHERE type = 'value_differs' AND display = 1")]
        pairs = {(d["left"]["raw"], d["right"]["raw"]) for d in details}
        self.assertTrue(any("7031" in a and "7030" in b for a, b in pairs), pairs)
        self.assertTrue(any("45s" in a and "30s" in b for a, b in pairs), pairs)
        for row in conn.execute("SELECT detail_json FROM finding"):
            for side in ("left", "right"):
                raw = (json.loads(row[0]).get(side) or {}).get("raw") or ""
                self.assertNotIn("redacted", raw)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM atom WHERE raw LIKE '%redacted%'").fetchone()[0], 0)
        kept = {row[0]: tuple(row)[1:] for row in conn.execute(
            "SELECT n.name, v.value, v.redacted FROM sysmap_value v JOIN map_node n USING (node_id)")}
        self.assertEqual(kept["QUILLFIN_TIMEOUT"], ("30s", 0))
        self.assertEqual(kept["DB_PASSWORD"], ("", 1))
        self.assertEqual(kept["DB_URL"], ("", 1))

    def test_the_number_withheld_is_reported(self):
        conn = self.index()
        found = scan.withheld(conn)
        self.assertEqual((found["values"], found["files"], found["not_searched"]),
                         (len(PLANTED), len(FILES) + len(WIKI), 0))
        self.assertEqual(self.result["stages"]["scan"]["summary"]["withheld"], len(PLANTED))
        self.assertIn({"root": "shop", "path": "services/quillfin/run.sh", "values": 1}, found["by_file"])
        self.assertIn(f"{len(PLANTED)} values", scan.withheld_sentence(conn))

    def test_lines_and_change_detection_hold(self):
        conn = self.index()
        page = self.wiki / "quillfin.md"
        root_id, path = scan.resolve_path(conn, str(page))
        item = scan.current_item(conn, root_id, path)
        self.assertEqual(item["sha256"], store.sha256_hex(page.read_bytes()))
        before = page.read_bytes()
        page.write_bytes(before + b"\nOne more line.\n")
        verdict = api.check(conn, [{"path": str(page)}])
        self.assertIn("1 of", json.dumps(verdict))      # only the new paragraph changed
        result = verify.run(conn, recompute=True)
        self.assertTrue(result["ok"], [c for c in result["checks"] if c["result"] == "fail"])

    def test_unchanged_rescan_keeps_the_count(self):
        again = pipeline.run(self.state, [self.shop, self.wiki])
        self.assertEqual(again["stages"]["scan"]["summary"]["withheld"], len(PLANTED))
        self.assertEqual(again["stages"]["scan"]["summary"]["reused"], len(FILES) + len(WIKI))


class SameBytesTest(SecretsCase):
    def test_content_found_as_code_and_as_settings(self):
        text = f"DB_PASSWORD={P['env']}\n"
        root = self.make_root("kb", {"a.py": text, "b.env": text})
        conn = self.index()
        scan.scan(conn, [root])
        self.assertEqual(scan.withheld(conn)["values"], 2)
        self.assertTrue(verify.run(conn)["checks"][3]["result"] == "pass")
        self.assert_state_clean()


class OldStateTest(SecretsCase):
    """A state written by code that did not withhold anything."""

    def write_old_state(self, root) -> None:
        conn = self.index()
        conn.execute("INSERT INTO root(root_id, path, label) VALUES (1, ?, 'kb')", (store.posix(root),))
        conn.execute("INSERT INTO scan VALUES (1, '2026-12-01T00:00:00Z', '2026-12-01T00:00:01Z', 'm', '0')")
        for path, text in (("a.env", f"PORT=7030\nDB_PASSWORD={P['env']}\n"),
                           ("gone.md", f"The password is `{P['inline']}`.\n")):
            data = text.encode()
            sha = store.put_blob(conn, data)
            conn.execute("INSERT INTO item VALUES (1, 1, ?, 'captured', '', ?, ?, ?, 0)",
                         (path, "doc" if path.endswith(".md") else "source", sha, len(data)))
            doc = conn.execute("INSERT INTO doc_text(sha256, canon_version, text) VALUES (?, 'utf8-1/split-1', ?)",
                               (sha, text)).lastrowid
            conn.execute("INSERT INTO passage(doc_text_id, ord, start_char, end_char, start_line, end_line, kind,"
                         " body_hash) VALUES (?, 0, 0, ?, 1, 1, 'block', ?)",
                         (doc, len(text), store.put_body(conn, text)))
        conn.commit()

    def test_verify_names_it_and_a_scan_rebuilds_it(self):
        root = self.make_root("kb", {"a.env": f"PORT=7030\nDB_PASSWORD={P['env']}\n"})
        self.write_old_state(root)
        conn = self.index()
        check = next(c for c in verify.run(conn)["checks"] if c["name"] == "secrets_withheld")
        self.assertEqual((check["result"], check["offending_total"]), ("fail", 2))
        self.assertIn("scan again", check["offending"][0]["problem"])
        self.assertIn("scan again", scan.withheld_sentence(conn))
        conn.close()
        for connection in self._conns:
            connection.close()

        result = pipeline.run(self.state, [root])
        summary = result["stages"]["scan"]["summary"]
        self.assertEqual((summary["rewritten_without_secrets"], summary["old_text_wiped"]), (2, True))
        self.assert_state_clean()
        conn = self.index()
        failed = {c["name"] for c in verify.run(conn)["checks"] if c["result"] == "fail"}
        self.assertEqual(failed, set())
        self.assertEqual(scan.withheld(conn, 1)["values"], 2)       # the earlier scan, too
        self.assertNotIn("rewritten_without_secrets", scan.scan(conn, [root]))


if __name__ == "__main__":
    unittest.main()
