"""Tests for kblayer.yamlite: the supported subset, line numbers and refusals."""

from __future__ import annotations

import unittest

from kblayer import yamlite

#: name, text, expected documents
SUPPORTED = [
    ("empty", "", []),
    ("comments only", "# a\n\n  # b\n", []),
    ("mapping", "a: 1\nb: two words\n", [{"a": "1", "b": "two words"}]),
    ("nested mapping", "a:\n  b:\n    c: x\n  d: y\n", [{"a": {"b": {"c": "x"}, "d": "y"}}]),
    ("null values", "a:\nb: ~\nc: null\nd: ''\n", [{"a": None, "b": None, "c": None, "d": ""}]),
    ("indented sequence", "a:\n  - x\n  - y\n", [{"a": ["x", "y"]}]),
    ("sequence at key level", "a:\n- x\n- y\nb: z\n", [{"a": ["x", "y"], "b": "z"}]),
    ("root sequence", "- x\n- y\n", [["x", "y"]]),
    ("sequence of mappings", "- a: 1\n  b: 2\n- a: 3\n", [[{"a": "1", "b": "2"}, {"a": "3"}]]),
    ("wide dash", "-   a: 1\n    b: 2\n", [[{"a": "1", "b": "2"}]]),
    ("nested sequence", "- - a\n  - b\n- c\n", [[["a", "b"], "c"]]),
    ("item on next line", "-\n  a: 1\n-\n- b\n", [[{"a": "1"}, None, "b"]]),
    ("sequence inside item", "- a:\n  - x\n  b: 1\n", [[{"a": ["x"], "b": "1"}]]),
    ("single quotes", "a: 'it''s # not: a comment'\n", [{"a": "it's # not: a comment"}]),
    ("double quotes", r'a: "x\ty\u0041 \"q\" # no"' + "\n", [{"a": 'x\tyA "q" # no'}]),
    ("quoted keys", "'a b': 1\n\"/v1/{id}\": 2\n", [{"a b": "1", "/v1/{id}": "2"}]),
    ("path key", "/v1/refunds/{id}:\n  get: x\n", [{"/v1/refunds/{id}": {"get": "x"}}]),
    ("colon in value", "a: http://x:80/y\nb: 8080:80\n", [{"a": "http://x:80/y", "b": "8080:80"}]),
    ("comments", "a: x # c\nb: x#y\n# z\nc: 'q' # c\n", [{"a": "x", "b": "x#y", "c": "q"}]),
    ("flow list", "a: [x, 'y, z', 3]\nb: []\n", [{"a": ["x", "y, z", "3"], "b": []}]),
    ("flow map", 'a: {b: 1, "c":2, d: [x], e: }\nf: {}\n',
     [{"a": {"b": "1", "c": "2", "d": ["x"], "e": None}, "f": {}}]),
    ("flow url", "a: [http://x:80/y, b]\n", [{"a": ["http://x:80/y", "b"]}]),
    ("documents", "---\na: 1\n---\n# nothing\n---\nb: 2\n...\n", [{"a": "1"}, {"b": "2"}]),
    ("literal", "a: |\n  one\n    two\n\n  three # kept\nb: 1\n",
     [{"a": "one\n  two\n\nthree # kept\n", "b": "1"}]),
    ("literal strip", "a: |-\n  one\n\nb: 1\n", [{"a": "one", "b": "1"}]),
    ("literal keep", "a: |+\n  one\n\nb: 1\n", [{"a": "one\n\n", "b": "1"}]),
    ("literal indicator", "a: |2\n    one\n  two\n", [{"a": "  one\ntwo\n"}]),
    ("folded keeps breaks", "a: >\n  one\n  two\n", [{"a": "one\ntwo\n"}]),
    ("literal in item", "- |\n  k: v\n- b\n", [["k: v\n", "b"]]),
    ("continued plain", "a: one\n  two\n\n  three\nb: 1\n", [{"a": "one two\nthree", "b": "1"}]),
    ("windows line ends", "a: 1\r\nb:\r\n  - x\r\n", [{"a": "1", "b": ["x"]}]),
    ("byte order mark", "\ufeffa: 1\n", [{"a": "1"}]),
    ("no type conversion", "a: 1.10\nb: 0755\nc: no\n", [{"a": "1.10", "b": "0755", "c": "no"}]),
    ("root scalar", "hello\n", ["hello"]),
]

#: name, text, line of the refusal
REFUSED = [
    ("anchor", "a: 1\nb: &x\n  c: 1\n", 2),
    ("anchor on item", "- &x a\n", 1),
    ("anchor before key", "&x a: 1\n", 1),
    ("alias", "a: 1\nb: 2\nc: *x\n", 3),
    ("alias in flow", "a: [b, *x]\n", 1),
    ("merge key", "a:\n  <<: {b: c}\n", 2),
    ("tag", "a: !!str 1\n", 1),
    ("custom tag", "a:\n  - !Ref x\n", 2),
    ("complex key", "a: 1\n? b\n: c\n", 2),
    ("flow as key", "{a: b}: c\n", 1),
    ("tab indentation", "a:\n\tb: 1\n", 2),
    ("tab after spaces", "a:\n  \tb: 1\n", 2),
    ("tab after colon", "a:\tb\n", 1),
    ("directive", "%YAML 1.2\n---\na: 1\n", 1),
    ("content on marker", "--- a\n", 1),
    ("multi-line flow", "a: 1\nb: [x,\n  y]\n", 2),
    ("multi-line quoted", "a: \"one\n  two\"\n", 1),
    ("template braces", "a: {{ .Values.x }}\n", 1),
    ("duplicate key", "a: 1\nb: 2\na: 3\n", 3),
    ("duplicate flow key", "a: {b: 1, b: 2}\n", 1),
    ("key inside value", "a: b: c\n", 1),
    ("dash as value", "a: - b\n", 1),
    ("deeper sibling", "a: 'x'\n  b: 2\n", 2),
    ("key under scalar", "a: x\n  b: 2\n", 2),
    ("shallower sibling", "a:\n    b: 1\n  c: 2\n", 3),
    ("item under scalar", "a: x\n  - b\n", 2),
    ("item among keys", "a: 1\n- b\n", 2),
    ("key among items", "- a\nb: 1\n", 2),
    ("text among keys", "a: 1\nplain\n", 2),
    ("text after quote", "a: 'b' c\n", 1),
    ("bad escape", 'a: "\\q"\n', 1),
    ("reserved character", "a: @b\n", 1),
    ("bare flow entry", "a: {b}\n", 1),
    ("empty flow item", "a: [b,,c]\n", 1),
    ("pair in flow list", "a: [b: c]\n", 1),
    ("broken literal", "a: |\n    x\n  y\n", 3),
    ("bad block header", "a: |x\n  y\n", 1),
    ("header on own line", "a:\n  |\n  x\n", 2),
    ("stray carriage return", "a: 1\nb: x\ry\n", 2),
    ("too deep", "a: " + "[" * 200 + "]" * 200 + "\n", 1),
]


class LoadTest(unittest.TestCase):
    def test_supported_subset(self):
        for name, text, expected in SUPPORTED:
            with self.subTest(name):
                self.assertEqual(yamlite.load(text).to_python(), expected)

    def test_refusals_carry_the_line(self):
        for name, text, line in REFUSED:
            with self.subTest(name):
                with self.assertRaises(yamlite.Unsupported) as caught:
                    yamlite.load(text)
                self.assertEqual(caught.exception.line, line, str(caught.exception))

    def test_every_key_and_scalar_has_its_line(self):
        text = (
            "# header\n"             # 1
            "services:\n"            # 2
            "  api:\n"               # 3
            "    ports:\n"           # 4
            "      - '80:80'\n"      # 5
            "\n"                     # 6
            "      - 81:81\n"        # 7
            "    env: {A: 1, B: 2}\n"  # 8
            "    note: |\n"          # 9
            "      X=1\n"            # 10
            "  db:\n"                # 11
            "---\n"                  # 12
            "- name: a\n"            # 13
            "  value: b\n"           # 14
        )
        stream = yamlite.load(text)
        key, services = stream.items[0].entry("services")
        self.assertEqual((key.line, services.line), (2, 3))
        api = services.get("api")
        self.assertEqual([k.line for k, _ in api.entries], [4, 8, 9])
        self.assertEqual([item.line for item in api.get("ports").items], [5, 7])
        self.assertEqual([k.line for k, _ in api.get("env").entries], [8, 8])
        self.assertEqual((api.get("note").line, api.get("note").text_line), (9, 10))
        self.assertEqual(services.entry("db")[0].line, 11)
        item = stream.items[1].items[0]
        self.assertEqual([(k.line, v.line) for k, v in item.entries], [(13, 13), (14, 14)])

    def test_accessors(self):
        node = yamlite.load("a: x\nb:\nc: [1]\n").items[0]
        self.assertEqual(node.scalar("a").text, "x")
        for key in ("b", "c", "missing"):
            self.assertIsNone(node.scalar(key))
        self.assertIsNone(node.get("a").get("x"))


class JsonTest(unittest.TestCase):
    TEXT = '{\n  "a": [1, {"b":\n true}],\n  "c\\n": null, "d": "x"\n}\n'

    def test_values_and_lines(self):
        node = yamlite.load_json(self.TEXT)
        self.assertEqual(node.to_python(), {"a": ["1", {"b": "true"}], "c\n": None, "d": "x"})
        self.assertEqual(node.get("a").items[1].get("b").line, 3)

    def test_key_lines(self):
        self.assertEqual(
            yamlite.json_key_lines(self.TEXT),
            {("a",): 2, ("a", 1, "b"): 2, ("c\n",): 4, ("d",): 4},
        )

    def test_refusals(self):
        for text, line in (("{\n// no\n}", 2), ('{"a": 1,\n"a": 2}', 2), ("", 1)):
            with self.subTest(text):
                with self.assertRaises(yamlite.Unsupported) as caught:
                    yamlite.load_json(text)
                self.assertEqual(caught.exception.line, line)
        with self.assertRaises(yamlite.Unsupported):
            yamlite.load_json("[" * 5000 + "]" * 5000)


if __name__ == "__main__":
    unittest.main()
