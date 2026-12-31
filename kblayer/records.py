"""Any structured source file as one kind of tree, without knowing what the file is for.

``read`` returns the documents of a file as ``yamlite.Node`` trees: mappings, sequences and
scalars, each with the line it was written on. What the keys mean is not decided here; the
generic reader (``generic.py``) does that by structure and vocabulary.

Formats
    yaml, json   ``yamlite``. A YAML file that ``yamlite`` refuses is read once more with its
                 anchors, tags and line-spanning lists made plain. An alias or a tagged value
                 then becomes an empty value: what it stands for is not known here.
    toml         ``tomllib`` checks the file and converts the values; this module adds the lines.
    keys         ``name = value`` lines, with or without ``[sections]``: INI files, unit files,
                 property and environment files, host inventories (``host key=value key=value``).
    blocks       ``name value;`` or ``name = value`` lines in braces: web server and proxy
                 configuration, HCL, build scripts. The labels of a block become nested keys:
                 ``upstream payroll { ... }`` is ``{upstream: {payroll: ...}}``.
    sections     a line at the margin with indented lines below it, without braces.
    table        comma, semicolon or tab separated values with a head line; one mapping per row.

In the formats of this module a key may occur several times in one mapping, so readers go
through ``entries`` and do not look keys up. Text that cannot be read raises ``ValueError``;
a refusal is preferred to a doubtful parse.
"""

from __future__ import annotations

import csv
import io
import re
import shlex
import tomllib
from collections.abc import Iterator

from kblayer import yamlite
from kblayer.yamlite import Node

#: Endings of a template of another file: "app.conf.j2" is read like "app.conf".
TEMPLATE_SUFFIX = re.compile(r"\.(?:j2|jinja2?|tmpl|tpl|tftpl|template|erb)$", re.IGNORECASE)
_BY_SUFFIX = {
    "yaml": "yaml", "yml": "yaml", "json": "json", "toml": "toml",
    "json5": "json5", "jsonc": "json5",
    "properties": "keys", "env": "keys", "ini": "keys", "cfg": "conf", "cnf": "keys", "conf": "conf",
    "service": "keys", "socket": "keys", "timer": "keys", "container": "keys",
    "hcl": "blocks", "tf": "blocks", "tfvars": "blocks", "nomad": "blocks", "gradle": "blocks",
    "csv": "table", "tsv": "table",
    # Infrastructure formats.
    "bicepparam": "bicepparam",
}
_BY_NAME = {"caddyfile": "blocks", "hosts": "keys", "inventory": "keys"}
#: Values that are filled in elsewhere: ``{{ port }}``, ``${PORT}``, ``var.port``, ``%(port)s``.
_FILLED_IN = re.compile(r"\{\{|\{%|\$\{|\$\(|<%|%\(|^\$\w+$|^(?:var|local|module|data|each|self)\.\w")
MAX_DEPTH = 60


def format_of(path: str) -> str:
    """The format in which a file is read, or '' when it holds no structure known here."""
    name = TEMPLATE_SUFFIX.sub("", path.rsplit("/", 1)[-1].lower())
    if name.endswith(".gradle.kts"):
        return "blocks"
    return _BY_NAME.get(name) or _BY_SUFFIX.get(name.rpartition(".")[2] if "." in name else "", "")


def is_filled_in(text: str) -> bool:
    """Whether a value is a template or a reference, so that the file does not say what it is."""
    return _FILLED_IN.search(text) is not None


def read(path: str, text: str) -> list[Node]:
    """The documents of a file; an empty list when its format is not known."""
    kind = format_of(path)
    text = text.removeprefix("\ufeff").replace("\r\n", "\n")
    # Application formats (appformats.py).
    if kind in ("json5", "conf"):
        from kblayer import appformats      # imported late: it uses this module

        if kind == "json5":
            return [appformats.read_json5(text)]
        if appformats.is_hocon(text):
            return [appformats.read_hocon(text)]
    if kind == "conf":
        kind = _sniff(text)
    if kind == "yaml":
        return _read_yaml(text)
    if kind == "bicepparam":
        return [_read_bicepparam(text)]
    if kind == "json":
        return [yamlite.load_json(text)]
    readers = {"toml": _Toml, "keys": _Keys, "blocks": _Blocks, "sections": _Sections}
    if kind in readers:
        return [readers[kind](text).read()]
    return [_read_table(text)] if kind == "table" else []


def scalar(text: str, line: int, style: str = "plain") -> Node:
    return Node("scalar", line, text=text, style=style, text_line=line)


def add(node: Node, key: str, line: int, value: Node) -> None:
    """Append an entry. A repeated key keeps its first position for ``Node.get``."""
    node.positions.setdefault(key, len(node.entries))
    node.entries.append((scalar(key, line), value))


def shift(node: Node, lines: int) -> Node:
    """The same tree with every line moved down, for a document inside another one."""
    return Node(node.kind, node.line + lines, node.text, node.style, node.text_line + lines,
                [shift(item, lines) for item in node.items],
                [(shift(key, lines), shift(value, lines)) for key, value in node.entries],
                node.positions)


def _sniff(text: str) -> str:
    """What a ``.conf`` or ``.cfg`` file is written in."""
    lines = [line for line in text.split("\n") if line.strip() and not line.lstrip().startswith(("#", ";"))]
    if any(re.search(r"\{\s*(?:#.*)?$", line) or re.search(r";\s*(?:#.*)?$", line) for line in lines):
        return "blocks"
    if any(re.match(r"\s*(?:\[[^\]]+\]\s*$|[\w.-]+\s*=)", line) for line in lines):
        return "keys"
    return "sections"


# --------------------------------------------------------------------------- YAML

def _read_yaml(text: str) -> list[Node]:
    try:
        return yamlite.load(text).items
    except yamlite.Unsupported as refusal:
        plain = _plain_yaml(text)
        if plain == text:
            raise
        try:
            return yamlite.load(plain).items
        except yamlite.Unsupported:
            raise refusal from None


def _plain_yaml(text: str) -> str:
    """The text without anchors, aliases, tags and lists that span lines. No line moves."""
    start = r"(^[ \t]*(?:- +)*(?:[\w.\-/\"']+: +)?|: +|- +)"
    lines = []
    for line in text.split("\n"):
        line = re.sub(rf"{start}&[\w.-]+(?=\s|$) *", r"\1", line)
        line = re.sub(r"^(\s*(?:- +)?)<<: *.*$", r"\1", line)
        line = re.sub(rf"{start}\*[\w.-]+ *$", r"\1", line)
        line = re.sub(rf"{start}!{{1,2}}[\w./:-]*(?: .*)?$", r"\1", line)
        lines.append("" if re.fullmatch(r"\s*", line) else line)
    return "\n".join(_join_flows(lines))


def _join_flows(lines: list[str]) -> list[str]:
    """Put a list or mapping in brackets that spans lines on its first line."""
    joined: list[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        used = 1
        if re.search(r"(?:^\s*|: +|- +)[\[{]", line) and "{{" not in line:
            while _open_brackets(line) > 0 and index + used < len(lines) and used < 200:
                following = re.sub(r"(?:^|\s)#.*$", "", lines[index + used]).strip()
                line = f"{re.sub(r'\s#.*$', '', line).rstrip()} {following}".rstrip()
                used += 1
        joined.append(line)
        joined += [""] * (used - 1)
        index += used
    return joined


def _open_brackets(line: str) -> int:
    bare = re.sub(r"\"(?:[^\"\\]|\\.)*\"|'[^']*'|\s#.*$", "", line)
    return sum(bare.count(c) for c in "[{") - sum(bare.count(c) for c in "]}")


# --------------------------------------------------------------------------- TOML

class _Toml:
    """TOML statement by statement, so that every key and value has its line."""

    def __init__(self, text: str) -> None:
        tomllib.loads(text)                     # refuses malformed files as a whole
        self.lines = text.split("\n")

    def read(self) -> Node:
        root = Node("map", 1)
        table = root
        index = 0
        while index < len(self.lines):
            line = self.lines[index].strip()
            if not line or line.startswith("#"):
                index += 1
            elif line.startswith("["):
                table = self._table(root, line, index + 1)
                index += 1
            else:
                end, content = self._statement(index)
                self._add(table, content, index + 1, end)
                index = end
        return root

    def _statement(self, index: int) -> tuple[int, dict]:
        """The lines of one ``key = value``: as many as it takes to be complete."""
        for end in range(index + 1, len(self.lines) + 1):
            try:
                return end, tomllib.loads("\n".join(self.lines[index:end]))
            except tomllib.TOMLDecodeError:
                continue
        raise ValueError(f"line {index + 1}: the statement could not be read")

    def _table(self, root: Node, header: str, line: int) -> Node:
        path: list[str] = []
        content = tomllib.loads(header)
        while isinstance(content, (dict, list)) and content:
            if isinstance(content, dict):
                key, content = next(iter(content.items()))
                path.append(key)
            else:
                content = content[0]
        node = root
        for key in path[:-1]:
            node = self._inside(node, key, line)
        if not header.startswith("[["):
            return self._inside(node, path[-1], line)
        found = node.get(path[-1])
        if found is None:
            found = Node("seq", line)
            add(node, path[-1], line, found)
        found.items.append(Node("map", line))
        return found.items[-1]

    @staticmethod
    def _inside(node: Node, key: str, line: int) -> Node:
        found = node.get(key)
        if found is None:
            found = Node("map", line)
            add(node, key, line, found)
        return found.items[-1] if found.kind == "seq" and found.items else found

    def _add(self, table: Node, content: dict, first: int, end: int) -> None:
        for key, value in content.items():
            if isinstance(value, dict) and table.get(key) is not None:
                self._add(table.get(key), value, first, end)        # a.b = 1, then a.c = 2
            else:
                add(table, key, first, self._value(value, first, end))

    def _value(self, value, first: int, end: int) -> Node:
        if isinstance(value, dict):
            node = Node("map", first)
            for key, inner in value.items():
                at = self._find(key, first, end)
                add(node, key, at, self._value(inner, at, end))
            return node
        if isinstance(value, list):
            return Node("seq", first, items=[
                self._value(item, self._find(str(item), first, end) if isinstance(item, str) else first, end)
                for item in value])
        if isinstance(value, bool):
            return scalar(str(value).lower(), first)
        return scalar(str(value), first, "double" if isinstance(value, str) else "plain")

    def _find(self, word: str, first: int, end: int) -> int:
        """The line of a word inside a statement that spans lines."""
        return next((number for number in range(first, end + 1)
                     if number <= len(self.lines) and word in self.lines[number - 1]), first)


# --------------------------------------------------------------------------- lines of keys

class _Keys:
    """``name = value`` lines and ``[sections]``."""

    _HEADER = re.compile(r"\[+\s*([^\[\]]+?)\s*\]+\s*(?:[#;].*)?$")
    _HOST = re.compile(r"([^\s=:]+)((?:\s+[\w.-]+=(?:\"[^\"]*\"|'[^']*'|\S+))+)\s*(?:#.*)?$")
    _ENTRY = re.compile(r"(?:export\s+)?([\w.@/-][\w.@/ -]*?)\s*(?:=|:(?=\s|$))\s*(.*)$")

    def __init__(self, text: str) -> None:
        self.text = text

    def read(self) -> Node:
        root = Node("map", 1)
        table = root
        for number, raw in enumerate(self.text.split("\n"), start=1):
            line = raw.strip()
            if not line or line[0] in "#;!":
                continue
            header = self._HEADER.match(line)
            host = None if header else self._HOST.match(line)
            entry = None if header or host else self._ENTRY.match(line)
            if header:
                table = self._section(root, header[1], number)
            elif host:
                add(table, host[1], number, self._pairs(host[2], number))
            elif entry:
                add(table, entry[1], number, scalar(self._clean(entry[2]), number))
        return root

    @staticmethod
    def _section(root: Node, name: str, line: int) -> Node:
        """``[program:payroll]`` and ``[service "payroll"]`` are nested, like ``[payroll]``."""
        parts = [part.strip("\"' ") for part in re.split(r":|\s+(?=[\"'])", name)]
        node = root
        for part in parts:
            inner = Node("map", line)
            add(node, part, line, inner)
            node = inner
        return node

    @staticmethod
    def _pairs(text: str, line: int) -> Node:
        node = Node("map", line)
        for match in re.finditer(r"([\w.-]+)=(\"[^\"]*\"|'[^']*'|\S+)", text):
            add(node, match[1], line, scalar(match[2].strip("\"'"), line))
        return node

    @staticmethod
    def _clean(value: str) -> str:
        value = re.sub(r"(?:^|\s+)[#;](?:\s.*)?$", "", value).strip()
        if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'" and value[0] not in value[1:-1]:
            return value[1:-1]
        return value


class _Sections:
    """Lines at the margin that open a section of indented lines: ``backend payroll``."""

    def __init__(self, text: str) -> None:
        self.text = text

    def read(self) -> Node:
        root = Node("map", 1)
        table = root
        for number, raw in enumerate(self.text.split("\n"), start=1):
            words = re.sub(r"(?:^|\s)#.*$", "", raw).split()
            if not words:
                continue
            if raw[0] not in " \t" and len(words) <= 2:
                table = root
                for word in words:
                    inner = Node("map", number)
                    add(table, word, number, inner)
                    table = inner
            elif len(words) > 2 and all(re.fullmatch(r"[a-z-]+", word) for word in words[:-1]):
                add(table, "_".join(words[:-1]), number, scalar(words[-1], number))
            elif len(words) > 1:
                add(table, words[0], number, scalar(" ".join(words[1:]), number))
        return root


def assignments(text: str) -> list[tuple[str, str]]:
    """The ``NAME=value`` words of a text such as ``"A=1" B=2``; empty if any word is none."""
    if not re.match(r"[\"']?[A-Za-z_][\w.]*=", text.strip()):
        return []
    if re.fullmatch(r"[A-Za-z_][\w.]*=[^\"']*", text.strip()) and not re.search(r"\s[A-Za-z_]\w*=", text):
        name, _, value = text.strip().partition("=")
        return [(name, value)]
    try:
        words = shlex.split(text)
    except ValueError:
        return []
    pairs = [word.partition("=") for word in words]
    return [(name, value) for name, _, value in pairs] if all(sign for _, sign, _ in pairs) else []


def options(text: str) -> Iterator[tuple[str, str]]:
    """The ``--name value`` and ``--name=value`` options of a command line."""
    for match in re.finditer(r"(?<!\S)--?([A-Za-z][\w.-]*)(?:=|\s+)(?!-)(\"[^\"]*\"|'[^']*'|\S+)", text):
        yield match[1], match[2].strip("\"'")


# --------------------------------------------------------------------------- blocks in braces

class _Blocks:
    """Statements and blocks in braces. Expressions are kept as text and marked as filled in."""

    _TOKEN = re.compile(
        r"(?P<space>[ \t]+)|(?P<newline>\n)"
        r"|(?P<comment>#[^\n]*|//[^\n]*|/\*.*?\*/)"
        r"|(?P<heredoc><<[-~]?(?P<mark>\w+)[^\n]*\n.*?\n[ \t]*(?P=mark)(?=\n|$))"
        r"|(?P<string>\"(?:[^\"\\\n]|\\.)*\"|'(?:[^'\\\n]|\\.)*')"
        r"|(?P<sign>[{}\[\],;])|(?P<equals>=(?=[ \t\n\"'\[{]))"
        r"|(?P<word>(?:\$\{[^{}\n]*\}|\([^()\n]*(?:\([^()\n]*\)[^()\n]*)*\)|[^\s{}\[\],;\"'(])+"
        r"|\()", re.DOTALL)

    def __init__(self, text: str) -> None:
        self.tokens: list[tuple[str, str, int]] = []
        line = 1
        at = 0
        while at < len(text):
            match = self._TOKEN.match(text, at)
            if match is None:
                raise ValueError(f"line {line}: unreadable text")
            kind = match.lastgroup if match.lastgroup != "mark" else "heredoc"
            if kind not in ("space", "comment"):
                self.tokens.append((kind, match.group(), line))
            line += match.group().count("\n")
            at = match.end()
        self.tokens.append(("end", "", line))
        self.at = 0
        ends = re.findall(r";[ \t]*(?:#[^\n]*)?$", text, re.MULTILINE)
        self.needs_semicolon = len(ends) >= 2 or bool(ends) and "=" not in text

    def read(self) -> Node:
        node = self._body(Node("map", 1), 0)
        if self.tokens[self.at][0] != "end":
            raise ValueError(f"line {self.tokens[self.at][2]}: a brace closes nothing")
        return node

    def _body(self, node: Node, depth: int) -> Node:
        """Statements up to the closing brace, which is not consumed."""
        if depth > MAX_DEPTH:
            raise ValueError("blocks are nested too deeply")
        words: list[tuple[str, str, int]] = []
        while True:
            kind, text, line = self.tokens[self.at]
            if kind == "end" or text == "}" and kind == "sign":
                self._finish(node, words)
                return node
            self.at += 1
            if kind == "newline":
                if not self.needs_semicolon and words and words[-1][0] != "equals":
                    self._finish(node, words)
                    words = []
            elif kind == "sign" and text in ";,":
                self._finish(node, words)
                words = []
            elif kind == "sign" and text == "{":
                self._open(node, words, line, depth)
                words = []
            elif kind == "sign" and text == "[" and words and words[-1][0] == "equals":
                add(node, self._name(words), words[0][2], self._list(line, depth + 1))
                words = []
            elif kind == "sign":
                words.append(("word", text, line))
            else:
                words.append((kind, text, line))

    def _open(self, node: Node, words: list[tuple[str, str, int]], line: int, depth: int) -> None:
        """A block: its name and labels become nested keys."""
        names = [(self._text(kind, text), at) for kind, text, at in words if kind != "equals"]
        for name, at in names:
            inner = Node("map", at)
            add(node, name.rstrip(":") or name, at, inner)
            node = inner
        self._body(node, depth + 1)
        self._close("}", line)

    def _close(self, sign: str, line: int) -> None:
        if self.tokens[self.at][1] != sign:
            raise ValueError(f"line {line}: the bracket does not close")
        self.at += 1

    def _list(self, line: int, depth: int) -> Node:
        """The items of ``[a, b]``, which may be mappings. The bracket is already consumed."""
        node = Node("seq", line)
        while True:
            kind, text, at = self.tokens[self.at]
            if kind == "end" or depth > MAX_DEPTH:
                raise ValueError(f"line {line}: the list does not close")
            self.at += 1
            if kind == "sign" and text == "]":
                return node
            if kind == "sign" and text == "{":
                node.items.append(self._body(Node("map", at), depth + 1))
                self._close("}", at)
            elif kind == "sign" and text == "[":
                node.items.append(self._list(at, depth + 1))
            elif kind in ("string", "word"):
                node.items.append(self._scalar(kind, text, at))

    def _finish(self, node: Node, words: list[tuple[str, str, int]]) -> None:
        """One statement: ``name = value``, ``name: value`` or ``name value value``."""
        if len(words) < 2:
            return
        name, line = self._name(words), words[0][2]
        rest = [word for word in words[1:] if word[0] != "equals"]
        if words[0][0] == "word" and "=" in words[0][1] and words[0][1].endswith("="):
            name = words[0][1].rstrip("=")
        if not rest:
            return
        if len(rest) == 1:
            add(node, name, line, self._scalar(*rest[0]))
            return
        named = [re.fullmatch(r"([A-Za-z_][\w.-]*)=(\S+)", text) for kind, text, _ in rest if kind == "word"]
        if any(named):
            inner = Node("map", line)
            for match in filter(None, named):
                add(inner, match[1], line, scalar(match[2], line))
            add(node, name, line, inner)
        else:
            style = "plain" if words[1][0] != "equals" else "expression"
            add(node, name, line, scalar(" ".join(self._text(k, t) for k, t, _ in rest), line, style))

    def _name(self, words: list[tuple[str, str, int]]) -> str:
        return self._text(*words[0][:2]).rstrip(":")

    @staticmethod
    def _text(kind: str, text: str) -> str:
        return re.sub(r"\\(.)", r"\1", text[1:-1]) if kind == "string" else text

    def _scalar(self, kind: str, text: str, line: int) -> Node:
        if kind == "heredoc":
            return scalar("", line)
        is_plain = kind == "string" or re.fullmatch(r"[\w./:@%+*$~-]+", text)
        return scalar(self._text(kind, text), line, "double" if kind == "string" else
                      "plain" if is_plain else "expression")


# --------------------------------------------------------------------------- Bicep parameters

def _read_bicepparam(text: str) -> Node:
    """``param name = value`` as entries. A bare word is a reference, so it says nothing."""
    plain = "\n".join("" if re.match(r"using\b", line) else re.sub(r"^param[ \t]+(?=[A-Za-z_])", "", line)
                      for line in text.split("\n"))
    root = _Blocks(plain).read()

    def drop(node: Node) -> None:
        node.entries = [(key, value) for key, value in node.entries
                        if value.kind != "scalar" or value.style == "double"
                        or re.fullmatch(r"-?\d+|true|false", value.text)]
        node.positions = {}
        for index, (key, value) in enumerate(node.entries):
            node.positions.setdefault(key.text, index)
            drop(value)
        for item in node.items:
            drop(item)

    drop(root)
    return root


# --------------------------------------------------------------------------- tables

def _read_table(text: str) -> Node:
    """One mapping per row, under the names of the head line."""
    lines = text.split("\n")
    first = next((line for line in lines if line.strip()), "")
    delimiter = max(",;\t|", key=first.count)
    reader = csv.reader(io.StringIO(text), delimiter=delimiter, strict=True)
    node = Node("seq", 1)
    head: list[str] = []
    try:
        for row in reader:
            cells = [cell.strip() for cell in row]
            if not any(cells):
                continue
            if not head:
                head = cells
                if len(head) < 2 or len(set(head)) < len(head):
                    raise ValueError("line 1: the head of the table does not name its columns")
                continue
            item = Node("map", reader.line_num)
            for name, cell in zip(head, cells):
                if name and cell:
                    add(item, name, reader.line_num, scalar(cell, reader.line_num, "double"))
            node.items.append(item)
    except csv.Error as error:
        raise ValueError(f"line {reader.line_num}: {error}") from error
    return node


# --------------------------------------------------------------------------- secrets beside a space

def unreadable_secret(path: str, text: str) -> int | None:
    """The first line with a secret in a form that ``redact`` does not know, or None.

    ``redact`` knows ``password = x``, not ``password x`` or a password column. The scanner
    does not capture a file for which this returns a line.
    """
    from kblayer import redact

    kind = format_of(path)
    if kind == "table":
        head = next((line for line in text.split("\n") if line.strip()), "")
        named = any(redact.key_strength(name.strip(" \"'")) for name in re.split(r"[,;\t|]", head))
        return 1 if named else None
    if kind not in ("conf", "blocks", "keys"):
        return None
    for number, line in enumerate(text.split("\n"), start=1):
        if line.lstrip().startswith(("#", ";", "//")):
            continue
        if re.search(r"\bauth\s+[^\s:]+:[^\s:]+\s*$|\$(?:2[aby]|5|6|apr1|argon2\w*)\$", line):
            return number
        words = re.findall(r"\"[^\"]*\"|'[^']*'|[^\s;{}]+", line)
        for name, value in zip(words, words[1:]):
            if "=" in name or value[0] in "=:{" or not _names_secret(name.strip("\"'")):
                continue
            if value.strip("\"'") != redact.MARKER and _is_secret_value(name.strip("\"'"), value.strip("\"'")):
                return number
        if any("=" in word and _names_secret(word.partition("=")[0].strip("\"'"))
               and _is_secret_value(word.partition("=")[0].strip("\"'"), word.partition("=")[2].strip("\"'"))
               for word in words):
            return number
    return None


def _names_secret(name: str) -> bool:
    from kblayer import redact

    # "requirepass" and "ansible_become_pass" name a password to a person, not to key_strength.
    return redact.key_strength(name.lstrip("$-")) == 2 or name.lower().endswith("pass")


def _is_secret_value(name: str, value: str) -> bool:
    from kblayer import redact

    if not value or value.startswith("$") or value.startswith("-"):
        return False
    key = name.lstrip("$-") if redact.key_strength(name.lstrip("$-")) == 2 else "password"
    return redact.MARKER not in value and redact.looks_secret(key, value)
