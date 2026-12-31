"""Tests for the passage splitter."""

from __future__ import annotations

import random
import unittest

from kblayer import split

PATHS = {
    "doc": ("", "a.md", "a.txt", "a.rst"),
    "source": ("", "a.yaml", "a.json", "a.toml", "CODEOWNERS"),
    "code": ("a.py",),
}

FRAGMENTS = (
    "# Title", "## Payments ##", "###### Deep", "#not a heading", "Title\n===",
    "- item\n- item two\n  - nested", "1. one\n2. two", "- item\n\n  continued\n\n- next",
    "| a | b |\n|---|---|\n| 1 | 2 |", "a | b\n- | -", "|---|",
    "```python\n# not a heading\n\n- x\n```", "~~~\nunclosed", "- x\n  ```\n  code\n",
    "---\nsource: x.md\n---", "---", "...", "* * *",
    "plain text\nover two lines", "> quote", "   ", "\t", "", "\n\n\n",
    "key: value", "top:\n  child: 1\n  other:\n    deep: 2", "text: |\n  a: b\n  # c",
    "- name: x\n  value: y", "# comment", "'quoted key': 1",
    "[table.sub]\nx = 1", "x = [\n  [1],\n]", 's = """\n[no]\n"""',
    '{\n  "a": 1,\n  "b": {\n    "c": [1, 2]\n  }\n}', "}", "]]]", '"open',
    "é ü 漢字 🙂", "form\x0cfeed", "line\u2028separator", "lone\rreturn", "x" * 3000,
    "\n".join(f"line {number}" for number in range(130)),
    "\n".join(f"  k{number}: v" for number in range(130)),
)


def random_text(rng: random.Random) -> str:
    """A random mix of fragments, line endings and blank runs."""
    pieces = [rng.choice(FRAGMENTS) for _ in range(rng.randint(0, 14))]
    text = "".join(piece + rng.choice(("\n", "\n", "\n\n", "\n \n\n")) for piece in pieces)
    if rng.random() < 0.4:
        text = text.rstrip("\n")
    style = rng.random()
    if style < 0.35:
        return text.replace("\n", "\r\n")
    if style < 0.5:
        return "".join(rng.choice(("\r\n", "\n")) if char == "\n" else char for char in text)
    return text


class SplitCase(unittest.TestCase):
    def assert_tiles(self, text: str, spans: list) -> None:
        position, line = 0, 1
        for span in spans:
            self.assertEqual(span.start_char, position)
            self.assertGreater(span.end_char, span.start_char)
            self.assertEqual(span.text, text[span.start_char:span.end_char])
            self.assertEqual(span.start_line, line)
            line_count = span.text.count("\n") + (not span.text.endswith("\n"))
            self.assertEqual(span.end_line, line + line_count - 1)
            self.assertEqual(span.kind == "blank", not span.text.strip())
            position, line = span.end_char, span.end_line + 1
        self.assertEqual(position, len(text))

    def split(self, text: str, kind: str = "doc", path: str = "a.md") -> list:
        spans = split.split(text, kind, path)
        self.assert_tiles(text, spans)
        return spans

    def shape(self, text: str, kind: str = "doc", path: str = "a.md") -> list[tuple[str, str]]:
        """(kind, heading path) of every passage that is not blank."""
        spans = self.split(text, kind, path)
        return [(span.kind, span.heading_path) for span in spans if span.kind != "blank"]


class TilingTests(SplitCase):
    def test_random_texts_tile(self):
        rng = random.Random(20261222)
        for number in range(400):
            text = random_text(rng)
            for kind, paths in PATHS.items():
                for path in paths:
                    with self.subTest(number=number, kind=kind, path=path):
                        self.split(text, kind, path)

    def test_empty_text(self):
        for kind, paths in PATHS.items():
            for path in paths:
                self.assertEqual(split.split("", kind, path), [])

    def test_blank_only_text(self):
        for kind, paths in PATHS.items():
            for path in paths:
                self.assertEqual([s.kind for s in self.split("\n \r\n\n", kind, path)], ["blank"])

    def test_missing_final_newline_and_crlf(self):
        spans = self.split("# A\r\n\r\ntext")
        self.assertEqual([s.text for s in spans], ["# A\r\n", "\r\n", "text"])
        self.assertEqual([(s.start_line, s.end_line) for s in spans], [(1, 1), (2, 2), (3, 3)])

    def test_very_long_line_and_many_lines(self):
        for kind, paths in PATHS.items():
            for path in paths:
                self.split("a: " + " x" * 500_000, kind, path)
                self.split("x\n" * 100_000, kind, path)

    def test_unknown_kind_is_refused(self):
        with self.assertRaises(ValueError):
            split.split("x", "nonsense")


class MarkdownTests(SplitCase):
    def test_heading_path(self):
        text = "# Payments\nintro\n## Timeouts ##\n30s\n### Retry\nx\n## Owners\ny\n# Other\nz\n"
        paras = [path for kind, path in self.shape(text) if kind == "para"]
        self.assertEqual(paras, [
            "Payments", "Payments > Timeouts", "Payments > Timeouts > Retry",
            "Payments > Owners", "Other",
        ])
        self.assertIn(("heading", "Payments > Timeouts"), self.shape(text))

    def test_heading_ending_in_hash_keeps_it(self):
        self.assertEqual(self.shape("# About C#\n"), [("heading", "About C#")])

    def test_front_matter(self):
        text = "---\nsource: a.md\n\n# comment\n---\n# T\n"
        self.assertEqual([kind for kind, _ in self.shape(text)], ["frontmatter", "heading"])

    def test_horizontal_rules_are_not_front_matter(self):
        self.assertEqual(self.shape("---\n\ntext\n\n---\n")[0][0], "para")

    def test_fence_is_whole_and_hides_headings(self):
        text = "````\n# no\n\n```\n- no\n````\nafter\n"
        spans = self.split(text)
        self.assertEqual([(s.kind, s.heading_path) for s in spans], [("code", ""), ("para", "")])
        self.assertEqual(spans[0].end_line, 6)

    def test_unclosed_fence_runs_to_the_end(self):
        self.assertEqual(self.shape("```\n# no\n\nx"), [("code", "")])

    def test_table_is_whole(self):
        rows = "".join(f"| {number} | x |\n" for number in range(200))
        spans = self.split("Intro\n| a | b |\n|:--|--:|\n" + rows + "after\n")
        self.assertEqual([s.kind for s in spans], ["para", "table", "para"])
        self.assertEqual((spans[1].start_line, spans[1].end_line), (2, 203))

    def test_list_block(self):
        text = "- a\n  - b\n\n  more\n  ```\n  # no\n\n  x\n  ```\n- c\n\ntext\n"
        self.assertEqual([kind for kind, _ in self.shape(text)], ["list", "para"])

    def test_loose_list_splits_at_blank_lines(self):
        self.assertEqual([k for k, _ in self.shape("- a\n\n- b\n")], ["list", "list"])

    def test_wrapped_number_does_not_start_a_list(self):
        self.assertEqual([k for k, _ in self.shape("Released in\n2024. Then more\n")], ["para"])

    def test_plain_text_has_no_markdown(self):
        self.assertEqual(self.shape("# x\n- y\n\nz\n", path="a.txt"), [("para", ""), ("para", "")])


class SourceTests(SplitCase):
    def test_yaml_levels(self):
        text = (
            "openapi: 3.0.0\n"
            "info:\n  title: Orders\n  version: '1'\n"
            "# the paths\n"
            "paths:\n"
            "  /orders:\n    get:\n      summary: list\n"
            "  /orders/{id}:\n    get:\n      summary: one\n"
        )
        spans = self.split(text, "source", "a.yaml")
        self.assertEqual([s.heading_path for s in spans], [
            "openapi", "info", "paths", "paths > /orders", "paths > /orders/{id}",
        ])
        self.assertEqual(spans[1].text, "info:\n  title: Orders\n  version: '1'\n")
        self.assertTrue(spans[2].text.startswith("# the paths"))

    def test_yaml_block_scalar_is_not_structure(self):
        text = "a: |\n  b: 1\n    c\n  d: 2\ne:\n  f:\n    g: 1\n"
        self.assertEqual([p for _, p in self.shape(text, "source", "a.yml")], ["a", "e", "e > f"])

    def test_yaml_documents_and_lists(self):
        text = "---\nkind: A\nmeta:\n  name: x\n---\nkind: B\nsteps:\n- run: a\n  if: b\n- run: c\n"
        paths = [p for _, p in self.shape(text, "source", "a.yaml")]
        self.assertEqual(paths, ["kind", "meta", "kind", "steps", "steps", "steps"])

    def test_json_levels(self):
        text = (
            '{\n  "name": "x",\n  "version": "1",\n  "scripts": {\n    "a": "}{",\n    "b": "2"\n  },\n'
            '  "deps": {\n    "p": {\n      "q": 1\n    }\n  }\n}\n'
        )
        spans = self.split(text, "source", "package.json")
        self.assertEqual([s.heading_path for s in spans], ["", "scripts", "deps", "deps > p"])

    def test_minified_json_is_one_passage(self):
        self.assertEqual(self.shape('{"a":{"b":1}}', "source", "a.json"), [("data", "")])

    def test_toml_tables(self):
        text = (
            'x = 1\n\n[project]\nname = "a"\nlist = [\n  "a#b",\n  ["c"]\n]\n'
            'text = """\n[not.a.table]\n"""\n\n[tool."my.app"]\ny = 2\n[[bin]]\nz = 3\n'
        )
        paths = [p for _, p in self.shape(text, "source", "a.toml")]
        self.assertEqual(paths, ["", "project", "tool > my.app", "bin"])

    def test_other_sources_split_at_blank_lines(self):
        self.assertEqual(len(self.shape("* @a\n\n/x @b\n", "source", "CODEOWNERS")), 2)

    def test_line_cap(self):
        nested = "a:\n  b:\n" + "    c: 1\n" * 300
        flat = "".join(f"k{number}: 1\n" for number in range(300))
        for kind, path, text in (
            ("source", "a.yaml", nested), ("source", "a.yaml", flat),
            ("code", "a.py", "x = 1\n" * 300),
        ):
            for span in self.split(text, kind, path):
                self.assertLessEqual(span.end_line - span.start_line + 1, split.MAX_LINES)


class CodeTests(SplitCase):
    def test_blocks_at_blank_lines(self):
        spans = self.split("import x\n\n\ndef f():\n    pass\n", "code", "a.py")
        self.assertEqual([s.kind for s in spans], ["block", "blank", "block"])

    def test_long_block_is_cut_at_low_indent(self):
        text = "class A:\n" + ("  def f():\n" + "    x\n" * 24) * 4
        spans = self.split(text, "code", "a.py")
        self.assertTrue(all(s.text.startswith("  def f()") for s in spans[1:]))


if __name__ == "__main__":
    unittest.main()
