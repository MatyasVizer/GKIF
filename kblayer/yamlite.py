"""Line-aware reader for the YAML subset used by OpenAPI, Compose and Kubernetes files.

Every mapping key and every value carries the 1-based line it was written on, so
that a fact read from a file can cite that line.

Supported: block mappings and sequences by indentation, plain, single-quoted and
double-quoted scalars, plain scalars continued on deeper-indented lines, flow
collections on one line, comments, several documents, literal and folded block
scalars (folded text keeps its line breaks).

Everything else raises ``Unsupported`` with the line number. That includes
anchors, aliases, merge keys, tags, directives, complex keys, duplicate keys,
tabs outside quotes, quoted scalars or flow collections that span lines, and
content on a ``---`` line. A refusal is always preferred to a doubtful parse.

Scalars are never converted: ``1.10``, ``0755`` and ``no`` stay the text that was
written. Only an absent value, ``~`` and ``null`` count as null.
"""

from __future__ import annotations

import bisect
import json
import re
from dataclasses import dataclass, field
from json.decoder import scanstring

MAX_DEPTH = 100

_NULL_WORDS = ("", "~", "null", "Null", "NULL")
_DOCUMENT_MARKER = re.compile(r"(---|\.\.\.)(?=\s|$)")
_BLOCK_HEADER = re.compile(r"[|>](?:([+-])([1-9])?|([1-9])([+-])?)?(?:\s+#.*|\s*)$")
_JSON_SPACE = re.compile(r"[ \t\r\n]*")
_JSON_ATOM = re.compile(r"[^\s,\]}]+")

_ESCAPES = {
    "0": "\0", "a": "\a", "b": "\b", "t": "\t", "n": "\n", "v": "\v", "f": "\f",
    "r": "\r", "e": "\x1b", " ": " ", '"': '"', "/": "/", "\\": "\\",
    "N": "\x85", "_": "\xa0", "L": "\u2028", "P": "\u2029",
}
_HEX_ESCAPES = {"x": 2, "u": 4, "U": 8}

_FORBIDDEN_START = {
    "&": "anchor", "*": "alias", "!": "tag", "%": "directive character",
    "@": "reserved character '@'", "`": "reserved character '`'",
    "|": "block scalar in this position", ">": "block scalar in this position",
    ",": "unexpected ','", "]": "unexpected ']'", "}": "unexpected '}'",
    "#": "unexpected '#'",
}


class Unsupported(ValueError):
    """The text uses something outside the supported subset, or is malformed."""

    def __init__(self, line: int, reason: str) -> None:
        super().__init__(f"line {line}: {reason}")
        self.line = line
        self.reason = reason


@dataclass
class Node:
    """One value. ``kind`` is 'stream', 'map', 'seq' or 'scalar'.

    ``load`` always returns a 'stream' whose ``items`` are the documents.
    """

    kind: str
    line: int
    text: str = ""                 # scalars: the decoded text, never type-converted
    style: str = ""                # scalars: plain, single, double, literal, folded
    text_line: int = 0             # scalars: line of the first character of ``text``
    items: list["Node"] = field(default_factory=list)                 # stream and seq
    entries: list[tuple["Node", "Node"]] = field(default_factory=list)  # map: (key, value)
    positions: dict[str, int] = field(default_factory=dict, repr=False)  # map: key -> entry index

    @property
    def is_null(self) -> bool:
        """True for an absent value, ``~`` or ``null``."""
        return self.kind == "scalar" and self.style == "plain" and self.text in _NULL_WORDS

    def entry(self, key: str) -> tuple["Node", "Node"] | None:
        """The (key, value) pair of a mapping, or None (also when this is not a mapping)."""
        position = self.positions.get(key)
        return None if position is None else self.entries[position]

    def get(self, key: str) -> "Node | None":
        """The value stored under a mapping key, or None."""
        found = self.entry(key)
        return None if found is None else found[1]

    def scalar(self, key: str) -> "Node | None":
        """The value under ``key`` when it is a non-null scalar, else None."""
        value = self.get(key)
        if value is None or value.kind != "scalar" or value.is_null:
            return None
        return value

    def to_python(self):
        """Plain lists, dicts, strings and None. Scalars stay strings."""
        if self.kind == "map":
            return {key.text: value.to_python() for key, value in self.entries}
        if self.kind in ("seq", "stream"):
            return [item.to_python() for item in self.items]
        return None if self.is_null else self.text


# --------------------------------------------------------------------------- YAML

def load(text: str) -> Node:
    """Read a YAML text. Documents without any content are left out of the stream."""
    if text.startswith("\ufeff"):
        text = text[1:]
    lines = [line[:-1] if line.endswith("\r") else line for line in text.split("\n")]
    for number, line in enumerate(lines, start=1):
        if "\r" in line:
            raise Unsupported(number, "carriage return inside a line")
    stream = Node("stream", 1)
    for first, end in _document_ranges(lines):
        document = _BlockParser(lines, first, end).parse_document()
        if document is not None:
            stream.items.append(document)
    return stream


def _document_ranges(lines: list[str]) -> list[tuple[int, int]]:
    """Split at ``---`` and ``...`` lines; returns (first index, end index) pairs."""
    ranges = []
    first = 0
    for index, line in enumerate(lines):
        if not _DOCUMENT_MARKER.match(line):
            continue
        rest = line[3:].strip()
        if rest and not rest.startswith("#"):
            raise Unsupported(index + 1, "content on a document marker line")
        ranges.append((first, index))
        first = index + 1
    ranges.append((first, len(lines)))
    return ranges


def _scalar(text: str, line: int, style: str = "plain") -> Node:
    return Node("scalar", line, text=text, style=style, text_line=line)


def _is_dash(content: str) -> bool:
    return content == "-" or content.startswith("- ")


def _strip_comment(text: str) -> tuple[str, bool]:
    """Cut a trailing comment from unquoted text. Returns (text, had_comment)."""
    if text.startswith("#"):
        return "", True
    cut = text.find(" #")
    if cut < 0:
        return text.rstrip(), False
    return text[:cut].rstrip(), True


def _read_quoted(text: str, pos: int, line: int) -> tuple[str, int]:
    """Read the quoted scalar starting at ``pos``; returns (value, index after the quote)."""
    if text[pos] == "'":
        return _read_single_quoted(text, pos + 1, line)
    return _read_double_quoted(text, pos + 1, line)


def _read_single_quoted(text: str, pos: int, line: int) -> tuple[str, int]:
    parts = []
    while True:
        end = text.find("'", pos)
        if end < 0:
            raise Unsupported(line, "quoted scalar does not end on its line")
        parts.append(text[pos:end])
        if text[end + 1:end + 2] != "'":
            return "".join(parts), end + 1
        parts.append("'")
        pos = end + 2


def _read_double_quoted(text: str, pos: int, line: int) -> tuple[str, int]:
    parts = []
    while pos < len(text):
        char = text[pos]
        if char == '"':
            return "".join(parts), pos + 1
        if char != "\\":
            parts.append(char)
            pos += 1
            continue
        code = text[pos + 1:pos + 2]
        if code in _HEX_ESCAPES:
            digits = text[pos + 2:pos + 2 + _HEX_ESCAPES[code]]
            parts.append(_decode_hex(digits, _HEX_ESCAPES[code], line))
            pos += 2 + len(digits)
        elif code in _ESCAPES:
            parts.append(_ESCAPES[code])
            pos += 2
        else:
            raise Unsupported(line, f"unknown escape '\\{code}' or line continuation")
    raise Unsupported(line, "quoted scalar does not end on its line")


def _decode_hex(digits: str, width: int, line: int) -> str:
    if not re.fullmatch(rf"[0-9a-fA-F]{{{width}}}", digits):
        raise Unsupported(line, "malformed hexadecimal escape")
    code_point = int(digits, 16)
    if code_point > 0x10FFFF or 0xD800 <= code_point <= 0xDFFF:
        raise Unsupported(line, "escape is not a valid character")
    return chr(code_point)


def _check_plain(text: str, line: int) -> None:
    """Refuse text that cannot be a plain scalar in YAML."""
    first = text[:1]
    if first in _FORBIDDEN_START:
        raise Unsupported(line, _FORBIDDEN_START[first])
    if first in ("-", "?", ":") and text[1:2] in ("", " "):
        raise Unsupported(line, f"'{first}' indicator in this position")
    _check_plain_body(text, line)


def _check_plain_body(text: str, line: int) -> None:
    if "\t" in text:
        raise Unsupported(line, "tab outside a quoted scalar")
    if ": " in text or text.endswith(":"):
        raise Unsupported(line, "mapping key inside a plain scalar")


def _add_entry(node: Node, key: Node, value: Node) -> None:
    if key.text in node.positions:
        raise Unsupported(key.line, f"duplicate key '{key.text}'")
    node.positions[key.text] = len(node.entries)
    node.entries.append((key, value))


class _BlockParser:
    """Indentation-driven parser for one document (a range of lines)."""

    def __init__(self, lines: list[str], first: int, end: int) -> None:
        self.lines = lines
        self.pos = first
        self.end = end
        self.depth = 0

    def parse_document(self) -> Node | None:
        if self._peek() is None:
            return None
        node = self._parse_block()
        rest = self._peek()
        if rest is not None:
            raise Unsupported(self.pos + 1, "unexpected content or indentation")
        return node

    # ---- lines

    def _peek(self) -> tuple[int, str] | None:
        """Move to the next line with content; returns (indentation, content)."""
        while self.pos < self.end:
            line = self.lines[self.pos]
            content = line.strip(" \t")
            if not content or content.startswith("#"):
                self.pos += 1
                continue
            indent = len(line) - len(line.lstrip(" "))
            if line[indent] == "\t":
                raise Unsupported(self.pos + 1, "tab in indentation")
            return indent, content
        return None

    # ---- block structure

    def _parse_block(self) -> Node:
        """Parse whatever starts on the current line."""
        self.depth += 1
        if self.depth > MAX_DEPTH:
            raise Unsupported(self.pos + 1, "nesting is too deep")
        indent, content = self._peek()
        if _is_dash(content):
            node = self._parse_sequence(indent)
        elif self._split_key(content) is not None:
            node = self._parse_mapping(indent)
        elif content[0] in "|>":
            raise Unsupported(self.pos + 1, "block scalar header on its own line")
        else:
            node = self._parse_inline(content, indent - 1)
        self.depth -= 1
        return node

    def _parse_mapping(self, indent: int) -> Node:
        node = Node("map", self.pos + 1)
        while (ahead := self._peek()) is not None and ahead[0] >= indent:
            line = self.pos + 1
            if ahead[0] > indent:
                raise Unsupported(line, "unexpected indentation")
            split = self._split_key(ahead[1])
            if split is None or _is_dash(ahead[1]):
                raise Unsupported(line, "expected 'key: value'")
            key, rest = split
            _add_entry(node, _scalar(key[0], line, key[1]), self._parse_entry_value(rest, indent))
        return node

    def _parse_entry_value(self, rest: str, indent: int) -> Node:
        """The value after ``key:``, on the same line or on the following lines."""
        if rest and not rest.startswith("#"):
            return self._parse_inline(rest, indent)
        line = self.pos + 1
        self.pos += 1
        ahead = self._peek()
        if ahead is not None:
            is_nested = ahead[0] > indent
            is_same_level_sequence = ahead[0] == indent and _is_dash(ahead[1])
            if is_nested or is_same_level_sequence:
                return self._parse_block()
        return _scalar("", line)

    def _parse_sequence(self, indent: int) -> Node:
        node = Node("seq", self.pos + 1)
        while (ahead := self._peek()) is not None and ahead[0] >= indent:
            if ahead[0] > indent:
                raise Unsupported(self.pos + 1, "unexpected indentation")
            if not _is_dash(ahead[1]):
                break
            node.items.append(self._parse_item(ahead[1], indent))
        return node

    def _parse_item(self, content: str, indent: int) -> Node:
        """One ``- item``. A nested block on the same line is parsed in place."""
        rest = content[1:].lstrip(" ")
        line = self.pos + 1
        if rest.startswith("\t"):
            raise Unsupported(line, "tab after '-'")
        if not rest or rest.startswith("#"):
            self.pos += 1
            ahead = self._peek()
            if ahead is not None and ahead[0] > indent:
                return self._parse_block()
            return _scalar("", line)
        if _is_dash(rest) or self._split_key(rest) is not None:
            # Blank out the dash so the rest of the line is an ordinary block line.
            column = indent + len(content) - len(rest)
            self.lines[self.pos] = " " * column + rest
            return self._parse_block()
        return self._parse_inline(rest, indent)

    # ---- keys and inline values

    def _split_key(self, content: str) -> tuple[tuple[str, str], str] | None:
        """Split ``key: rest``. Returns ((key, style), rest), or None if there is no key."""
        line = self.pos + 1
        if content[0] in "'\"":
            value, after = _read_quoted(content, 0, line)
            rest = content[after:].lstrip(" ")
            if not rest.startswith(":") or rest[1:2] not in ("", " "):
                return None
            style = "single" if content[0] == "'" else "double"
            return (value, style), rest[1:].strip(" ")
        if content == "?" or content.startswith("? "):
            raise Unsupported(line, "complex key")
        if content[0] in "[{":
            return None
        match = re.search(r":(?= |$)", content)
        comment = content.find(" #")
        if match is None or (0 <= comment < match.start()):
            return None
        key = content[:match.start()].rstrip(" ")
        if not key:
            raise Unsupported(line, "empty key")
        _check_plain(key, line)
        if key == "<<":
            raise Unsupported(line, "merge key")
        return (key, "plain"), content[match.end():].strip(" ")

    def _parse_inline(self, text: str, parent_indent: int) -> Node:
        """A scalar or flow collection that starts on the current line."""
        line = self.pos + 1
        first = text[0]
        if first in "|>":
            return self._parse_block_scalar(text, parent_indent)
        if first in "'\"":
            value, after = _read_quoted(text, 0, line)
            self._expect_line_end(text[after:], line)
            self.pos += 1
            return _scalar(value, line, "single" if first == "'" else "double")
        if first in "[{":
            node, after = _FlowParser(text, line).parse_value(0, self.depth)
            self._expect_line_end(text[after:], line)
            self.pos += 1
            return node
        return self._parse_plain(text, parent_indent)

    @staticmethod
    def _expect_line_end(rest: str, line: int) -> None:
        if rest.strip(" ") and not re.match(r" +#", rest):
            raise Unsupported(line, "unexpected text after the value")

    def _parse_plain(self, text: str, parent_indent: int) -> Node:
        """A plain scalar with its deeper-indented continuation lines.

        As in YAML, a line break becomes a space and each blank line a line break.
        """
        line = self.pos + 1
        value, had_comment = _strip_comment(text)
        _check_plain(value, line)
        self.pos += 1
        blank_lines = 0
        while not had_comment and self.pos < self.end:
            raw = self.lines[self.pos]
            content = raw.strip(" ")
            if not content:
                blank_lines += 1
                self.pos += 1
                continue
            if len(raw) - len(raw.lstrip(" ")) <= parent_indent or content.startswith("#"):
                break
            here = self.pos + 1
            if _is_dash(content):
                raise Unsupported(here, "sequence item where a scalar continues")
            content, had_comment = _strip_comment(content)
            _check_plain_body(content, here)
            value += ("\n" * blank_lines or " ") + content
            blank_lines = 0
            self.pos += 1
        return _scalar(value, line)

    def _parse_block_scalar(self, header: str, parent_indent: int) -> Node:
        """A literal or folded block scalar; the text keeps its line breaks."""
        line = self.pos + 1
        match = _BLOCK_HEADER.match(header)
        if match is None:
            raise Unsupported(line, "malformed block scalar header")
        chomping = match.group(1) or match.group(4) or ""
        explicit = match.group(2) or match.group(3)
        self.pos += 1
        first = self.pos
        indent = max(parent_indent, 0) + int(explicit) if explicit else None
        collected = []
        while self.pos < self.end:
            raw = self.lines[self.pos]
            spaces = len(raw) - len(raw.lstrip(" "))
            if not raw.strip(" "):
                collected.append(raw)
                self.pos += 1
                continue
            if indent is None and spaces > parent_indent:
                indent = spaces
                if any(len(blank) > indent for blank in collected):
                    raise Unsupported(self.pos + 1, "blank line deeper than the block scalar")
            if indent is None or spaces < indent:
                break
            collected.append(raw)
            self.pos += 1
        body = "\n".join(raw[indent or 0:] for raw in collected)
        style = "literal" if header[0] == "|" else "folded"
        text = _chomp(body, chomping, bool(collected))
        return Node("scalar", line, text=text, style=style, text_line=first + 1)


def _chomp(body: str, chomping: str, has_lines: bool) -> str:
    """Apply the trailing-newline rule of a block scalar."""
    if chomping == "+":
        return body + "\n" if has_lines else ""
    stripped = body.rstrip("\n")
    if chomping == "-" or not stripped:
        return stripped
    return stripped + "\n"


class _FlowParser:
    """Parser for ``[a, b]`` and ``{a: b}`` written on one line."""

    def __init__(self, text: str, line: int) -> None:
        self.text = text
        self.line = line

    def _fail(self, reason: str) -> Unsupported:
        return Unsupported(self.line, reason)

    def _skip(self, pos: int) -> int:
        while self.text[pos:pos + 1] == " ":
            pos += 1
        if pos >= len(self.text):
            raise self._fail("flow collection does not end on its line")
        if self.text[pos] == "\t":
            raise self._fail("tab outside a quoted scalar")
        return pos

    def parse_value(self, pos: int, depth: int) -> tuple[Node, int]:
        if depth > MAX_DEPTH:
            raise self._fail("nesting is too deep")
        char = self.text[pos]
        if char == "[":
            return self._parse_list(pos + 1, depth)
        if char == "{":
            return self._parse_map(pos + 1, depth)
        return self._parse_scalar(pos)

    def _parse_scalar(self, pos: int) -> tuple[Node, int]:
        quote = self.text[pos]
        if quote in "'\"":
            value, after = _read_quoted(self.text, pos, self.line)
            return _scalar(value, self.line, "single" if quote == "'" else "double"), after
        match = re.compile(r"(?:[^,\[\]{}:]|:(?![ ,\[\]{}]|$))+").match(self.text, pos)
        if match is None:
            raise self._fail(f"unexpected '{quote}' in a flow collection")
        value = match.group().rstrip(" ")
        _check_plain(value, self.line)
        if " #" in value:
            raise self._fail("comment inside a flow collection")
        return _scalar(value, self.line), match.end()

    def _after_element(self, pos: int, closer: str) -> tuple[int, bool]:
        """Consume ',' or the closing bracket. Returns (position, closed)."""
        pos = self._skip(pos)
        if self.text[pos] == closer:
            return pos + 1, True
        if self.text[pos] != ",":
            raise self._fail(f"expected ',' or '{closer}' in a flow collection")
        pos = self._skip(pos + 1)
        if self.text[pos] == closer:
            return pos + 1, True
        return pos, False

    def _parse_list(self, pos: int, depth: int) -> tuple[Node, int]:
        node = Node("seq", self.line)
        pos = self._skip(pos)
        if self.text[pos] == "]":
            return node, pos + 1
        closed = False
        while not closed:
            item, pos = self.parse_value(pos, depth + 1)
            node.items.append(item)
            pos, closed = self._after_element(pos, "]")
        return node, pos

    def _parse_map(self, pos: int, depth: int) -> tuple[Node, int]:
        node = Node("map", self.line)
        pos = self._skip(pos)
        if self.text[pos] == "}":
            return node, pos + 1
        closed = False
        while not closed:
            if self.text[pos] in "[{":
                raise self._fail("complex key")
            key, pos = self._parse_scalar(pos)
            if key.style == "plain" and key.text == "<<":
                raise self._fail("merge key")
            pos = self._skip(pos)
            if self.text[pos] != ":":
                raise self._fail("flow mapping entry without a value")
            pos = self._skip(pos + 1)
            if self.text[pos] in ",}":
                value = _scalar("", self.line)
            else:
                value, pos = self.parse_value(pos, depth + 1)
            _add_entry(node, key, value)
            pos, closed = self._after_element(pos, "}")
        return node, pos


# --------------------------------------------------------------------------- JSON

def load_json(text: str) -> Node:
    """Read a JSON text into the same ``Node`` shape (without the stream level).

    Python's ``json`` module validates the text first. Malformed text and
    duplicate keys raise ``Unsupported``. Numbers, ``true`` and ``false`` stay
    the text that was written.
    """
    if text.startswith("\ufeff"):
        text = text[1:]
    try:
        json.loads(text)
    except json.JSONDecodeError as error:
        raise Unsupported(error.lineno, f"not valid JSON: {error.msg}") from error
    except RecursionError as error:
        raise Unsupported(1, "nesting is too deep") from error
    return _JsonReader(text).read()


def json_key_lines(text: str) -> dict[tuple[str | int, ...], int]:
    """Lines of all JSON keys, by path: ``("paths", "/v1/x", "get") -> 12``.

    List positions appear in the path as integers.
    """
    found: dict[tuple[str | int, ...], int] = {}

    def visit(node: Node, path: tuple[str | int, ...]) -> None:
        for key, value in node.entries:
            found[path + (key.text,)] = key.line
            visit(value, path + (key.text,))
        for index, item in enumerate(node.items):
            visit(item, path + (index,))

    visit(load_json(text), ())
    return found


class _JsonReader:
    """Walks JSON that is already known to be valid and records line numbers."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.newlines = [match.start() for match in re.finditer("\n", text)]

    def _line(self, pos: int) -> int:
        return bisect.bisect_left(self.newlines, pos) + 1

    def _skip(self, pos: int) -> int:
        return _JSON_SPACE.match(self.text, pos).end()

    def read(self) -> Node:
        return self._value(self._skip(0), 0)[0]

    def _string(self, pos: int) -> tuple[Node, int]:
        value, after = scanstring(self.text, pos + 1, True)
        return _scalar(value, self._line(pos), "double"), after

    def _value(self, pos: int, depth: int) -> tuple[Node, int]:
        if depth > MAX_DEPTH:
            raise Unsupported(self._line(pos), "nesting is too deep")
        char = self.text[pos]
        if char == '"':
            return self._string(pos)
        if char in "[{":
            return self._collection(pos, depth)
        match = _JSON_ATOM.match(self.text, pos)
        return _scalar(match.group(), self._line(pos)), match.end()

    def _collection(self, pos: int, depth: int) -> tuple[Node, int]:
        is_map = self.text[pos] == "{"
        node = Node("map" if is_map else "seq", self._line(pos))
        closer = "}" if is_map else "]"
        pos = self._skip(pos + 1)
        while self.text[pos] != closer:
            if is_map:
                key, pos = self._string(pos)
                pos = self._skip(self._skip(pos) + 1)      # over the ':'
                value, pos = self._value(pos, depth + 1)
                _add_entry(node, key, value)
            else:
                item, pos = self._value(pos, depth + 1)
                node.items.append(item)
            pos = self._skip(pos)
            if self.text[pos] == ",":
                pos = self._skip(pos + 1)
        return node, pos + 1
