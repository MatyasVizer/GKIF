"""Every format as one kind of tree. The names are invented and occur in no test estate."""

from __future__ import annotations

import unittest

from kblayer import records


def plain(node):
    """The tree as Python values; repeated keys become (key, value) pairs in a list."""
    if node.kind == "map":
        keys = [key.text for key, _ in node.entries]
        pairs = [(key.text, plain(value)) for key, value in node.entries]
        return dict(pairs) if len(set(keys)) == len(keys) else pairs
    if node.kind == "seq":
        return [plain(item) for item in node.items]
    return node.text


def read(path: str, text: str):
    documents = records.read(path, text)
    return plain(documents[0]) if len(documents) == 1 else [plain(item) for item in documents]


class FormatTest(unittest.TestCase):
    def test_toml_values_have_their_lines(self):
        text = ('title = "x"\n\n[[service]]\nname = "thornby"\ncalls = [\n  "osmund",\n  "quillfin",\n]\n'
                '[service.limits]\nmemory = "1G"\n[[service]]\nname = "osmund"\nport.http = 80\nport.admin = 81\n')
        node = records.read("a.toml", text)[0]
        self.assertEqual(plain(node), {"title": "x", "service": [
            {"name": "thornby", "calls": ["osmund", "quillfin"], "limits": {"memory": "1G"}},
            {"name": "osmund", "port": {"http": "80", "admin": "81"}}]})
        first, second = node.get("service").items
        self.assertEqual([item.line for item in first.get("calls").items], [6, 7])
        self.assertEqual((first.get("limits").get("memory").line, second.get("port").get("admin").line), (10, 14))
        with self.assertRaises(ValueError):
            records.read("a.toml", "a = \n")

    def test_unit_file_with_repeated_keys(self):
        text = "[Service]\n# x\nEnvironment=A_B=1\nEnvironment=\"C=2\" \"D=3 4\"\nMemoryMax=1G ; soft\n"
        self.assertEqual(read("thornby.service", text), {"Service": [
            ("Environment", "A_B=1"), ("Environment", '"C=2" "D=3 4"'), ("MemoryMax", "1G")]})
        self.assertEqual(records.assignments('"C=2" "D=3 4"'), [("C", "2"), ("D", "3 4")])
        self.assertEqual(records.assignments("LIMIT=a b"), [("LIMIT", "a b")])
        self.assertEqual(records.assignments("no assignment = here"), [])

    def test_inventory_and_labelled_sections(self):
        text = "[harbour]\nthornby port=80 owner='a b'\nplain-host\n[program:osmund]\nnumprocs = 3\n"
        self.assertEqual(read("hosts", text), {
            "harbour": {"thornby": {"port": "80", "owner": "a b"}}, "program": {"osmund": {"numprocs": "3"}}})

    def test_server_configuration(self):
        text = ("# x {\nlimit_req_zone $addr zone=thornby:10m rate=90r/m;\nupstream osmund {\n  server osmund:80\n"
                "    weight=2;\n}\nserver {\n  listen 443 ssl;\n  location / { proxy_pass http://osmund; }\n}\n")
        self.assertEqual(read("edge.conf", text), {
            "limit_req_zone": {"zone": "thornby:10m", "rate": "90r/m"},
            "upstream": {"osmund": {"server": {"weight": "2"}}},
            "server": {"listen": "443 ssl", "location": {"/": {"proxy_pass": "http://osmund"}}}})

    def test_block_language(self):
        text = ('job "thornby" {\n  count = 3 // three\n  memory = var.memory\n  tags = ["a", "b"]\n'
                '  env = {\n    A = "x=1"\n  }\n  note = <<EOT\n{ not read\nEOT\n  ports = [{ to = 80 }]\n}\n')
        self.assertEqual(read("a.nomad", text), {"job": {"thornby": {
            "count": "3", "memory": "var.memory", "tags": ["a", "b"], "env": {"A": "x=1"}, "note": "",
            "ports": [{"to": "80"}]}}})
        for broken in ("a {\n", "a }\n", "a = [1\n"):
            with self.subTest(broken), self.assertRaises(ValueError):
                records.read("a.hcl", broken)

    def test_sections_by_indentation(self):
        text = "global\n  maxconn 10\nbackend thornby\n  timeout server 30s\n  server one thornby:80 check\n"
        self.assertEqual(read("edge.cfg", text), {
            "global": {"maxconn": "10"},
            "backend": {"thornby": {"timeout_server": "30s", "server": "one thornby:80 check"}}})

    def test_table(self):
        self.assertEqual(read("services.csv", "service;team\nthornby;ash\nosmund;\n"),
                         [{"service": "thornby", "team": "ash"}, {"service": "osmund"}])

    def test_yaml_with_anchors_tags_and_long_lists(self):
        text = ("x: &base\n  a: 1\ny:\n  <<: *base\n  b: *base\n  c: !Ref Thing\n  d: [one, # first\n    two]\n"
                "  e: &n 5\n")
        node = records.read("a.yaml", text)[0]
        self.assertEqual(plain(node), {"x": {"a": "1"}, "y": {"b": "", "c": "", "d": ["one", "two"], "e": "5"}})
        self.assertEqual(node.get("y").get("e").line, 9)
        with self.assertRaises(ValueError):
            records.read("a.yaml", "a: {{ x }}\n")

    def test_formats_by_name(self):
        for name, wanted in (("a/b.conf.j2", "conf"), ("Caddyfile", "blocks"), ("build.gradle.kts", "blocks"),
                             ("x.py", ""), ("README", "")):
            self.assertEqual(records.format_of(name), wanted, name)

    def test_filled_in_values(self):
        for text in ("{{ port }}", "${PORT}", "$port", "var.port", "%(port)s"):
            self.assertTrue(records.is_filled_in(text), text)
        for text in ("80", "a.b", "variable"):
            self.assertFalse(records.is_filled_in(text), text)


class SecretTest(unittest.TestCase):
    def test_secrets_beside_a_space_are_noticed(self):
        for path, text in (
                ("a.conf", "x 1;\nauth_password hunter22x;\n"), ("a.conf", "requirepass foobar99z\n"),
                ("a.cfg", "listen x\n  stats auth admin:hunter22\n"), ("a.cfg", "user bob password hunter22x\n"),
                ("hosts", "h ansible_become_pass=hunter22x port=80\n"),
                ("Caddyfile", "basicauth {\n  bob $2a$14$abcdefghijklmnopqrstuv\n}\n"),
                ("services.csv", "name,password\nthornby,hunter22x\n")):
            self.assertIsNotNone(records.unreadable_secret(path, text), text)

    def test_ordinary_configuration_is_no_secret(self):
        for path, text in (
                ("a.conf", "proxy_set_header X-Api-Key $http_x_api_key;\nssl_certificate_key /etc/ssl/a.key;\n"),
                ("a.conf", "limit_req_zone $binary_remote_addr zone=thornby:10m rate=90r/m;\n"),
                ("a.service", "[Service]\nEnvironment=DB_PASSWORD=<redacted>\nExecStart=/x --token <redacted>\n"),
                ("services.csv", "service,owner\nthornby,ash\n"), ("a.yaml", "password x\n")):
            self.assertIsNone(records.unreadable_secret(path, text), text)


if __name__ == "__main__":
    unittest.main()
