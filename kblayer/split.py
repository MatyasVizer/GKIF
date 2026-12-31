"""Split decoded text into passages that tile it exactly.

The work happens on whole lines. Each splitter turns the list of lines into
sections (first line, end line, kind, heading path); ``_Tiler`` turns sections
into spans. Because sections are always consecutive line ranges, the tiling
invariant holds by construction: no gap, no overlap, nothing dropped.

A line ends at ``\\n`` only, which matches how editors, Git and coding agents
count lines for ``\\n`` and ``\\r\\n`` files. A single line is never cut, however
long it is.

``SPLIT_VERSION`` must be changed whenever the output for any text changes, so
that stored passages are rebuilt.

Secret-looking values are replaced before the text is split (see ``redact``), also when the
caller holds the text of a file as it is now: its passages then equal the stored ones, and no
passage can carry a secret to a caller. Spans tile the text *after* that replacement.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

from kblayer import redact
from kblayer.model import PassageSpan

SPLIT_VERSION = "split-1"

#: Longest ``data`` or ``block`` passage, in lines.
MAX_LINES = 60

#: Patterns look only at the start of a line, so a huge line cannot make them slow.
HEAD_CHARS = 500

PATH_SEPARATOR = " > "
MARKDOWN_SUFFIXES = ("", ".md", ".markdown")

_LINE = re.compile(r"[^\n]*\n|[^\n]+")


def split(text: str, kind: str, path: str = "", *, redacted: bool = False) -> list[PassageSpan]:
    """Split ``text`` into passages. ``kind`` is 'doc', 'source', 'code' or 'other'.

    ``path`` selects the format by its extension; without a path a document is
    read as Markdown and a source as plain blocks. Returns ``[]`` for ``""``.
    ``redacted`` says that secrets were already replaced in ``text``.
    """
    if not redacted:
        text = redact.redact(text, kind, path).text
    lines = _LINE.findall(text)
    tiler = _Tiler(lines)
    suffix = _suffix(path)
    if kind == "doc":
        if suffix in MARKDOWN_SUFFIXES:
            _MarkdownSplitter(lines, tiler).run()
        else:
            _split_at_blanks(lines, tiler, "para", cap=False)
    elif kind == "source":
        _split_source(lines, tiler, suffix)
    elif kind in ("code", "other"):
        _split_at_blanks(lines, tiler, "block", cap=True)
    else:
        raise ValueError(f"cannot split items of kind {kind!r}")
    return tiler.spans(text)


def _suffix(path: str) -> str:
    """Lower-case extension of the last path component, '' if there is none."""
    name = path.replace("\\", "/").rsplit("/", 1)[-1]
    _, dot, extension = name.rpartition(".")
    return f".{extension.lower()}" if dot else ""


# --------------------------------------------------------------------------- lines

def _is_blank(line: str) -> bool:
    return not line.strip()


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip())


# --------------------------------------------------------------------------- tiling

@dataclass
class _Section:
    """A run of lines [start, end) that becomes one passage."""

    start: int
    end: int
    kind: str
    heading: str


class _Tiler:
    """Collects consecutive sections and converts them to spans."""

    def __init__(self, lines: list[str]) -> None:
        self.lines = lines
        self.sections: list[_Section] = []

    def add(self, start: int, end: int, kind: str, heading: str = "", *, cap: bool = False) -> None:
        """Add lines [start, end). Blank lines at either edge become 'blank' passages."""
        first, last = start, end
        while first < last and _is_blank(self.lines[first]):
            first += 1
        while last > first and _is_blank(self.lines[last - 1]):
            last -= 1
        self._append(start, first, "blank", heading)
        while cap and last - first > MAX_LINES:
            cut = self._cut_point(first)
            self.add(first, cut, kind, heading)
            first = cut
            while _is_blank(self.lines[first]):  # stops at last - 1 at the latest
                first += 1
            self._append(cut, first, "blank", heading)
        self._append(first, last, kind, heading)
        self._append(last, end, "blank", heading)

    def _append(self, start: int, end: int, kind: str, heading: str) -> None:
        if start == end:
            return
        previous = self.sections[-1] if self.sections else None
        if kind == "blank" and previous is not None and previous.kind == "blank":
            previous.end = end
            return
        self.sections.append(_Section(start, end, kind, heading))

    def _cut_point(self, start: int) -> int:
        """Where to cut an over-long section: the last least-indented line in reach."""
        best = start + MAX_LINES
        best_indent: int | None = None
        for index in range(start + MAX_LINES, start + MAX_LINES // 2, -1):
            line = self.lines[index]
            if _is_blank(line) or line.lstrip()[0] in "}])":
                continue
            if best_indent is None or _indent(line) < best_indent:
                best, best_indent = index, _indent(line)
        return best

    def spans(self, text: str) -> list[PassageSpan]:
        """Convert sections to spans with character offsets and 1-based lines."""
        offsets = [0]
        for line in self.lines:
            offsets.append(offsets[-1] + len(line))
        return [
            PassageSpan(
                start_char=offsets[section.start],
                end_char=offsets[section.end],
                start_line=section.start + 1,
                end_line=section.end,
                kind=section.kind,
                heading_path=section.heading,
                text=text[offsets[section.start]:offsets[section.end]],
            )
            for section in self.sections
        ]


def _split_at_blanks(lines: list[str], tiler: _Tiler, kind: str, *, cap: bool) -> None:
    """Passages are runs of non-blank lines; blank runs lie between them."""
    start = 0
    for index in range(1, len(lines) + 1):
        if index == len(lines) or _is_blank(lines[index]) != _is_blank(lines[index - 1]):
            tiler.add(start, index, kind, cap=cap)
            start = index


# --------------------------------------------------------------------------- Markdown

_FENCE = re.compile(r"[ \t]*(`{3,}|~{3,})(.*)", re.DOTALL)
_HEADING = re.compile(r" {0,3}(#{1,6})(?=[ \t\r\n]|$)")
_LIST_ITEM = re.compile(r" {0,3}(?:([-*+])|(\d{1,9})[.)])(?=[ \t\r\n]|$)")
_FRONT_MATTER_LINE = re.compile(r"#|---\s*$|[^\s:][^:]*:(?:\s|$)")
_TABLE_RULE_CELL = re.compile(r":?-+:?")

#: A line indented at least this far after a list item belongs to the item.
LIST_CONTINUATION_INDENT = 2


class _MarkdownSplitter:
    """Block-level Markdown reader. Supports ATX headings, not underlined ones."""

    def __init__(self, lines: list[str], tiler: _Tiler) -> None:
        self.lines = lines
        self.tiler = tiler
        self.headings: list[tuple[int, str]] = []

    def run(self) -> None:
        index = self._front_matter_end()
        if index:
            self.tiler.add(0, index, "frontmatter")
        while index < len(self.lines):
            kind, end = self._block_at(index)
            self.tiler.add(index, end, kind, self._heading_path())
            index = end

    def _block_at(self, index: int) -> tuple[str, int]:
        """Kind and end line of the block that starts at ``index``."""
        line = self.lines[index]
        if _is_blank(line):
            return "blank", index + 1
        if self._read_heading(line):
            return "heading", index + 1
        if self._starts_fence(index):
            return "code", self._fence_end(index)
        if self._starts_table(index):
            return "table", self._table_end(index)
        if self._starts_list(index):
            return "list", self._list_end(index)
        return "para", self._paragraph_end(index)

    # -- front matter

    def _front_matter_end(self) -> int:
        """End line of a leading YAML block, or 0 when there is none."""
        lines = self.lines
        if len(lines) < 2 or lines[0].rstrip() != "---":
            return 0
        if not _FRONT_MATTER_LINE.match(lines[1][:HEAD_CHARS]):
            return 0  # a horizontal rule at the top, not front matter
        for index in range(1, len(lines)):
            if lines[index].rstrip() in ("---", "..."):
                return index + 1
        return 0

    # -- headings

    def _read_heading(self, line: str) -> bool:
        """If the line is a heading, update the heading stack and return True."""
        match = _HEADING.match(line)
        if match is None:
            return False
        level = len(match.group(1))
        title = line[match.end():].strip()
        without_closing = title.rstrip("#")
        if without_closing == "" or without_closing[-1] in " \t":
            title = without_closing.rstrip()
        self.headings = [entry for entry in self.headings if entry[0] < level]
        self.headings.append((level, title))
        return True

    def _heading_path(self) -> str:
        return PATH_SEPARATOR.join(title for _, title in self.headings if title)

    # -- fenced code

    def _starts_fence(self, index: int) -> bool:
        line = self.lines[index]
        return _indent(line) <= 3 and _fence_marker(line) is not None

    def _fence_end(self, index: int, container_indent: int = 0) -> int:
        """End of the fence opened at ``index``; an unclosed fence runs to the end.

        Inside a list item (``container_indent`` > 0) a less indented line also
        ends the fence, because it ends the item.
        """
        marker = _fence_marker(self.lines[index]) or "```"
        for position in range(index + 1, len(self.lines)):
            line = self.lines[position]
            if _closes_fence(line, marker):
                return position + 1
            if not _is_blank(line) and _indent(line) < container_indent:
                return position
        return len(self.lines)

    # -- tables

    def _starts_table(self, index: int) -> bool:
        return (
            index + 1 < len(self.lines)
            and "|" in self.lines[index]
            and _is_table_rule(self.lines[index + 1])
        )

    def _table_end(self, index: int) -> int:
        end = index + 2
        while end < len(self.lines) and "|" in self.lines[end]:
            end += 1
        return end

    # -- lists

    def _starts_list(self, index: int) -> bool:
        line = self.lines[index]
        return _LIST_ITEM.match(line) is not None and not _is_horizontal_rule(line)

    def _list_end(self, index: int) -> int:
        """A list ends at a blank line unless an indented continuation follows it."""
        end = index + 1
        while end < len(self.lines):
            line = self.lines[end]
            if _is_blank(line):
                following = self._skip_blanks(end)
                if following == len(self.lines):
                    return end
                if _indent(self.lines[following]) < LIST_CONTINUATION_INDENT:
                    return end
                end = following
            elif _indent(line) >= LIST_CONTINUATION_INDENT:
                if _fence_marker(line) is not None:
                    end = self._fence_end(end, LIST_CONTINUATION_INDENT)
                else:
                    end += 1
            elif self._starts_list(end):
                end += 1
            elif self._interrupts_text(end) or _is_horizontal_rule(line):
                return end
            else:
                end += 1
        return end

    def _skip_blanks(self, index: int) -> int:
        while index < len(self.lines) and _is_blank(self.lines[index]):
            index += 1
        return index

    # -- paragraphs

    def _interrupts_text(self, index: int) -> bool:
        """True when the line starts a block that can directly follow text."""
        line = self.lines[index]
        if _HEADING.match(line) or self._starts_fence(index) or self._starts_table(index):
            return True
        if not self._starts_list(index):
            return False
        # A wrapped sentence may begin with "2024." - only "1." starts a list in mid-text.
        number = _LIST_ITEM.match(line).group(2)
        return number is None or int(number) == 1

    def _paragraph_end(self, index: int) -> int:
        end = index + 1
        while end < len(self.lines):
            if _is_blank(self.lines[end]) or self._interrupts_text(end):
                break
            end += 1
        return end


def _fence_marker(line: str) -> str | None:
    """The run of backticks or tildes that opens a fence on this line, if any."""
    match = _FENCE.match(line)
    if match is None:
        return None
    marker, info = match.groups()
    if marker[0] == "`" and "`" in info:
        return None  # inline code such as ```x```
    return marker


def _closes_fence(line: str, marker: str) -> bool:
    stripped = line.strip()
    return len(stripped) >= len(marker) and not stripped.strip(marker[0])


def _is_table_rule(line: str) -> bool:
    """True for the ``|---|:--:|`` line under a table header."""
    if "|" not in line:
        return False
    cells = line.strip().strip("|").split("|")
    return all(_TABLE_RULE_CELL.fullmatch(cell.strip()) for cell in cells)


def _is_horizontal_rule(line: str) -> bool:
    marks = "".join(line.split())
    return len(marks) >= 3 and marks[0] in "-*_" and not marks.strip(marks[0])


# --------------------------------------------------------------------------- data files

@dataclass(frozen=True)
class _Mark:
    """A line where a first- or second-level entry starts."""

    line: int
    level: int
    name: str


def _split_source(lines: list[str], tiler: _Tiler, suffix: str) -> None:
    readers: dict[str, tuple[Callable[[list[str]], list[_Mark]], str]] = {
        ".yaml": (_yaml_marks, "#"),
        ".yml": (_yaml_marks, "#"),
        ".toml": (_toml_marks, "#"),
        ".json": (_json_marks, "//"),
    }
    if suffix not in readers:
        _split_at_blanks(lines, tiler, "data", cap=True)
        return
    find_marks, comment = readers[suffix]
    marks = _attach_leading_lines(lines, find_marks(lines), comment)
    for section in _group_entries(lines, marks, comment):
        tiler.add(section.start, section.end, "data", section.heading, cap=True)


def _attach_leading_lines(lines: list[str], marks: list[_Mark], comment: str) -> list[_Mark]:
    """Move each entry's start up over the comments directly above it.

    A YAML ``---`` line and the opening bracket of a JSON file are treated the same way.
    """
    moved = []
    previous = -1
    for mark in marks:
        start = mark.line
        while start - 1 > previous:
            above = lines[start - 1]
            is_comment = above.lstrip().startswith(comment) and _indent(above) == _indent(lines[mark.line])
            if not (is_comment or above.rstrip() in ("---", "{", "[")):
                break
            start -= 1
        moved.append(_Mark(start, mark.level, mark.name))
        previous = mark.line
    return moved


def _content_lines(lines: list[str], start: int, end: int, comment: str) -> int:
    """Count lines that state something: not blank, comment, bracket-only or ``---``."""
    count = 0
    for line in lines[start:end]:
        stripped = line.strip()
        if stripped.strip("{}[], ") and stripped != "---" and not stripped.startswith(comment):
            count += 1
    return count


def _group_entries(lines: list[str], marks: list[_Mark], comment: str) -> list[_Section]:
    """Turn entries into sections.

    An entry with nested content is a section of its own. Consecutive one-line
    entries under the same parent stay together (with the parent's line), so
    that ``timeouts: / connect: 30s / read: 5s`` is one readable passage rather
    than three fragments.
    """
    if not marks:
        return [_Section(0, len(lines), "data", "")] if lines else []
    sections: list[_Section] = []
    if marks[0].line > 0:
        sections.append(_Section(0, marks[0].line, "data", ""))
    top = ""
    open_level = 0  # level of the one-line entries the last section still accepts, 0 = none
    for position, mark in enumerate(marks):
        following = marks[position + 1] if position + 1 < len(marks) else None
        end = following.line if following else len(lines)
        one_line = _content_lines(lines, mark.line, end, comment) <= 1
        after_blank = mark.line > 0 and _is_blank(lines[mark.line - 1])
        has_children = mark.level == 1 and following is not None and following.level == 2
        if mark.level == 1:
            top = mark.name
        if one_line and not has_children and open_level == mark.level and not after_blank:
            sections[-1].end = end
            sections[-1].heading = top if mark.level == 2 else ""
            continue
        names = (mark.name,) if mark.level == 1 else (top, mark.name)
        heading = PATH_SEPARATOR.join(name for name in names if name)
        sections.append(_Section(mark.line, end, "data", heading))
        if not one_line:
            open_level = 0
        else:
            open_level = 2 if has_children else mark.level
    return sections


# -- YAML

_YAML_KEY = re.compile(r"""\s*(?:"([^"]*)"|'([^']*)'|([^\s#"'\-{\[][^\r\n]*?|-[^\s][^\r\n]*?))\s?:(?:\s|$)""")
_YAML_BLOCK_SCALAR = re.compile(r"(?:^|[:\-]\s)\s*(?:[!&]\S+\s+)?[|>][-+0-9]{0,2}(?:\s+#.*)?$")


def _yaml_marks(lines: list[str]) -> list[_Mark]:
    """Entries at the first two levels, by indentation. Block scalar text is skipped."""
    marks: list[_Mark] = []
    top_kind = ""                       # '', 'key' or 'item'
    child_indent: int | None = None
    scalar_indent: int | None = None    # indent of the key whose block scalar we are inside
    for index, line in enumerate(lines):
        head = line[:HEAD_CHARS].rstrip()
        stripped = head.strip()
        if not stripped:
            continue
        indent = _indent(line)
        if scalar_indent is not None:
            if indent > scalar_indent:
                continue
            scalar_indent = None
        if stripped.startswith("#"):
            continue
        if head == "---":
            top_kind, child_indent = "", None
            continue
        if _YAML_BLOCK_SCALAR.search(head):
            scalar_indent = indent
        is_item = stripped == "-" or stripped.startswith("- ")
        name = "" if is_item else _yaml_key(head)
        if name is None:
            continue
        item_of_key = is_item and top_kind == "key"
        if indent == 0 and not item_of_key:
            marks.append(_Mark(index, 1, name))
            top_kind, child_indent = ("item" if is_item else "key"), None
        elif top_kind == "key":
            if child_indent is None:
                child_indent = indent
            if indent == child_indent:
                marks.append(_Mark(index, 2, name))
    return marks


def _yaml_key(head: str) -> str | None:
    """The mapping key a line starts with, or None."""
    match = _YAML_KEY.match(head)
    if match is None:
        return None
    return next(group for group in match.groups() if group is not None).strip()


# -- TOML

_TOML_HEADER = re.compile(r"\s*\[\[?([^\[\]]+)\]\]?\s*(?:#.*)?$")
_TOML_NAME_PART = re.compile(r""""[^"]*"|'[^']*'|[^.\s"']+""")
_QUOTED = re.compile(r""""(?:[^"\\]|\\.)*"|'[^']*'""")


def _toml_marks(lines: list[str]) -> list[_Mark]:
    """Table headers. Header-like lines in multi-line strings and arrays are skipped."""
    marks: list[_Mark] = []
    open_string = ""   # the triple quote we are inside, '' if none
    array_depth = 0
    for index, line in enumerate(lines):
        if open_string:
            if open_string in line:
                open_string = ""
            continue
        if array_depth == 0:
            match = _TOML_HEADER.match(line[:HEAD_CHARS].rstrip())
            if match:
                parts = [part.strip("\"'") for part in _TOML_NAME_PART.findall(match.group(1))]
                marks.append(_Mark(index, 1, PATH_SEPARATOR.join(parts)))
                continue
        for quote in ('"""', "'''"):
            if line.count(quote) % 2 == 1:
                open_string = quote
        if not open_string:
            bare = _QUOTED.sub("", line).split("#", 1)[0]
            array_depth = max(0, array_depth + _bracket_change(bare, "[", "]"))
    return marks


# -- JSON

_JSON_KEY = re.compile(r'\s*"((?:[^"\\]|\\.)*)"\s*:')


def _json_marks(lines: list[str]) -> list[_Mark]:
    """Entries at nesting depth one and two, for JSON written one entry per line."""
    marks: list[_Mark] = []
    depth = 0
    for index, line in enumerate(lines):
        stripped = line.strip()
        starts_entry = stripped and stripped[0] not in "}]," and not stripped.startswith("//")
        if starts_entry and depth in (1, 2):
            match = _JSON_KEY.match(line[:HEAD_CHARS])
            marks.append(_Mark(index, depth, match.group(1) if match else ""))
        depth = max(0, depth + _bracket_change(line, "{[", "}]"))
    return marks


def _bracket_change(line: str, opening: str, closing: str) -> int:
    """Net number of brackets a line opens, ignoring quoted text."""
    bare = _QUOTED.sub("", line)
    opened = sum(bare.count(character) for character in opening)
    return opened - sum(bare.count(character) for character in closing)
