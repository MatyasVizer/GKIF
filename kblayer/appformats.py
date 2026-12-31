"""Readers of common application formats: fixed rules, no model.

Two sorts. Settings files become the same trees as those of ``records.py`` (JSON5, HOCON,
Elixir configuration, Python settings modules, profile properties), so that ``generic.py`` reads
them by structure and vocabulary like any other file. Files whose meaning is fixed by their
format (Graphviz, Structurizr, API Blueprint, TypeSpec, Go routes, the contact of an OpenAPI
file) add facts directly. Nothing is executed. What a reader cannot read it leaves out.

A scalar with the style ``replaceable`` has a literal default that the environment may replace.
"""

from __future__ import annotations

import ast
import re

from kblayer import records, sysmap
from kblayer.yamlite import Node

REPLACEABLE = "replaceable"
_DEPTH = 40


def _scalar(text: str, line: int, style: str = "plain") -> Node:
    return records.scalar(text, line, style)


def _put(node: Node, key: str, line: int, value: Node) -> None:
    records.add(node, key, line, value)


# --------------------------------------------------------------------------- JSON5, JSON with comments

_JSON5 = re.compile(
    r"(?P<space>[ \t\r\f\v\xa0\ufeff]+)|(?P<newline>\n)|(?P<line>//[^\n]*)|(?P<block>/\*)"
    r"|(?P<string>\"(?:[^\"\\\n]|\\[\s\S])*\"|'(?:[^'\\\n]|\\[\s\S])*')"
    r"|(?P<sign>[{}\[\]:,])|(?P<word>[^\s{}\[\]:,\"'/]+)")
#: A comment that is a unit and nothing else -> what is written behind the number.
_UNIT_COMMENT = {
    **dict.fromkeys(("ms", "millis", "milliseconds"), "ms"), **dict.fromkeys(("s", "sec", "secs", "seconds"), "s"),
    **dict.fromkeys(("min", "mins", "minutes"), "m"), **dict.fromkeys(("h", "hours"), "h"),
    "bytes": " B", "kb": " KB", "kib": " KiB", "mb": " MB", "mib": " MiB",
}


def read_json5(text: str) -> Node:
    """JSON with comments, unquoted keys, single quotes and trailing commas."""
    tokens: list[tuple[str, str, int]] = []
    units: dict[int, str] = {}              # line of a comment that stands alone and names a unit
    at, line = 0, 1
    while at < len(text):
        match = _JSON5.match(text, at)
        if match is None:
            raise ValueError(f"line {line}: unreadable text")
        kind, found, end = match.lastgroup, match.group(), match.end()
        if kind == "block":
            close = text.find("*/", end)
            if close < 0:
                raise ValueError(f"line {line}: a comment does not close")
            end = close + 2
            found = text[at:end]
        if kind in ("line", "block"):
            last = line + found.count("\n")
            body = found[2:] if kind == "line" else found[2:-2]
            unit = _UNIT_COMMENT.get(body.strip().strip("().").lower().removeprefix("in ").strip())
            if unit and (not tokens or tokens[-1][2] < line):
                units[last] = unit
        elif kind not in ("space", "newline"):
            tokens.append((kind, found, line))
        line += found.count("\n")
        at = end
    tokens.append(("end", "", line))
    position = 0

    def take() -> tuple[str, str, int]:
        nonlocal position
        token = tokens[position]
        position = min(position + 1, len(tokens) - 1)
        return token

    def unquote(found: str) -> str:
        return re.sub(r"\\(\r?\n)|\\(.)", lambda m: m[2] or "", found[1:-1])

    def value(depth: int, key: str = "", key_line: int = 0) -> Node:
        kind, found, number = take()
        if depth > _DEPTH:
            raise ValueError("nested too deeply")
        if found == "{":
            node = Node("map", number)
            while tokens[position][1] != "}":
                kind, name, where = take()
                if kind not in ("string", "word") or take()[1] != ":":
                    raise ValueError(f"line {where}: a key is expected")
                name = unquote(name) if kind == "string" else name
                _put(node, name, where, value(depth + 1, name, where))
                if tokens[position][1] == ",":
                    take()
                elif tokens[position][1] != "}":
                    raise ValueError(f"line {tokens[position][2]}: a comma is expected")
            take()
            return node
        if found == "[":
            node = Node("seq", number)
            while tokens[position][1] != "]":
                node.items.append(value(depth + 1))
                if tokens[position][1] == ",":
                    take()
                elif tokens[position][1] != "]":
                    raise ValueError(f"line {tokens[position][2]}: a comma is expected")
            take()
            return node
        if kind == "string":
            return _scalar(unquote(found), number, "double")
        if kind != "word":
            raise ValueError(f"line {number}: a value is expected")
        unit = units.get(key_line - 1) if key else None
        # A unit in the key counts; the comment only fills a gap.
        if unit and re.fullmatch(r"\d+", found) and not re.search(
                r"_(?:MS|MSEC|MILLIS|MILLISECONDS|S|SEC|SECS|SECONDS|MIN|MINS|MINUTES|BYTES|KB|KIB|MB|MIB|GB|GIB)$",
                sysmap.key_words(key)):
            found += unit
        return _scalar(found, number)

    result = value(0)
    if tokens[position][0] != "end":
        raise ValueError(f"line {tokens[position][2]}: text after the value")
    return result


# --------------------------------------------------------------------------- HOCON

#: Roots of a framework: what stands below them is the application's own setting.
_HOCON_ROOTS = ("akka", "pekko", "play", "ktor")


def is_hocon(text: str) -> bool:
    """Whether a ``.conf`` file is HOCON and not the configuration of a server."""
    lines = [line.strip() for line in text.split("\n")]
    lines = [line for line in lines if line and not line.startswith(("#", "//"))]
    if any(line.endswith(";") or "=>" in line or re.match(r"[\w-]+ +\"[^\"]*\" *\{", line) for line in lines):
        return False
    if any(line.startswith(('include "', "include file(", "include classpath(", "include required("))
           or "${?" in line for line in lines):
        return True
    if not any(line.endswith("{") for line in lines):
        return False
    return any(re.match(r"[A-Za-z][\w-]*(?:\.[\w-]+)+ *[=:{]", line)
               or re.search(r"[=:] *\d+ *(?:ms|milliseconds?|seconds?|minutes?|hours?)$", line)
               or line.split("{")[0].strip() in _HOCON_ROOTS for line in lines)


class _Hocon:
    _KEY = re.compile(r"\"(?:[^\"\\\n]|\\.)*\"|[^\s\"{}\[\]=:,+#./]+|/(?!/)|\.")
    _PIECE = re.compile(
        r"(?P<triple>\"\"\")|(?P<string>\"(?:[^\"\\\n]|\\.)*\")|(?P<substitution>\$\{[^}\n]*\})"
        r"|(?P<word>[^\s\"{}\[\],#$/]+|/(?!/)|\$)|(?P<space>[ \t\r]+)")

    def __init__(self, text: str) -> None:
        self.text = text
        self.at = 0
        self.line = 1

    def _skip(self, commas: bool = True) -> None:
        """Space, line ends, comments and separators."""
        text = self.text
        while self.at < len(text):
            if text[self.at] in " \t\r\n" or commas and text[self.at] == ",":
                self.line += text[self.at] == "\n"
                self.at += 1
            elif text[self.at] == "#" or text.startswith("//", self.at):
                self._to_end()
            else:
                return

    def _to_end(self) -> None:
        end = self.text.find("\n", self.at)
        self.at = len(self.text) if end < 0 else end

    def read(self) -> Node:
        root = Node("map", 1)
        self._skip()
        braced = self.text.startswith("{", self.at)
        self.at += braced
        self._body(root, 0)
        if braced:
            if not self.text.startswith("}", self.at):
                raise ValueError("a brace does not close")
            self.at += 1
            self._skip()
        if self.at < len(self.text):
            raise ValueError(f"line {self.line}: unreadable text")
        return root

    def _body(self, node: Node, depth: int) -> None:
        if depth > _DEPTH:
            raise ValueError("nested too deeply")
        while True:
            self._skip()
            if self.at >= len(self.text) or self.text[self.at] == "}":
                return
            if re.compile(r"include[ \t]+[\"a-z]").match(self.text, self.at):
                self._to_end()
                continue
            self._entry(node, depth)

    def _entry(self, node: Node, depth: int) -> None:
        line = self.line
        parts: list[str] = [""]
        while match := self._KEY.match(self.text, self.at):
            found = match.group()
            self.at = match.end()
            if found == ".":
                parts.append("")
            else:
                parts[-1] += found[1:-1] if found[0] == '"' else found
        while self.text[self.at:self.at + 1] in (" ", "\t"):
            self.at += 1
        sign = next((s for s in ("+=", "=", ":", "{") if self.text.startswith(s, self.at)), "")
        if not sign or not all(parts):
            raise ValueError(f"line {line}: a key and a value are expected")
        if sign != "{":
            self.at += len(sign)
            self._skip(commas=False)
        value = self._value(depth)
        if sign == "+=":
            return                          # adds to a list that may be defined elsewhere
        if len(parts) > 1 and parts[0] in _HOCON_ROOTS:
            parts = parts[1:]
        for part in parts[:-1]:
            found = node.get(part)
            if found is None or found.kind != "map":
                found = Node("map", line)
                self._set(node, part, line, found)
            node = found
        if len(parts) == 1 and parts[0] in _HOCON_ROOTS and value.kind == "map":
            for key, inner in value.entries:
                self._set(node, key.text, key.line, inner)
            return
        self._set(node, parts[-1], line, value)

    @staticmethod
    def _set(node: Node, key: str, line: int, value: Node) -> None:
        """Objects merge, a later value wins, and an optional substitution only may win."""
        old = node.get(key)
        if old is None:
            _put(node, key, line, value)
        elif old.kind == "map" and value.kind == "map":
            for inner, child in value.entries:
                _Hocon._set(old, inner.text, inner.line, child)
        elif old.kind == "scalar" and value.kind == "scalar" and value.text.startswith("${?"):
            old.style = REPLACEABLE
        else:
            at = node.positions[key]
            node.entries[at] = (_scalar(key, line), value)

    def _value(self, depth: int) -> Node:
        line = self.line
        if self.text.startswith("{", self.at):
            self.at += 1
            node = Node("map", line)
            self._body(node, depth + 1)
            self._close("}", line)
            return node
        if self.text.startswith("[", self.at):
            self.at += 1
            node = Node("seq", line)
            while True:
                self._skip()
                if self.text.startswith("]", self.at) or self.at >= len(self.text):
                    break
                node.items.append(self._value(depth + 1))
                if depth > _DEPTH:
                    raise ValueError("nested too deeply")
            self._close("]", line)
            return node
        pieces: list[str] = []
        quoted = 0
        while match := self._PIECE.match(self.text, self.at):
            kind, found = match.lastgroup, match.group()
            if kind == "triple":
                end = self.text.find('"""', match.end())
                if end < 0:
                    raise ValueError(f"line {line}: a string does not close")
                self.line += self.text.count("\n", self.at, end)
                pieces.append(self.text[match.end():end])
                self.at = end + 3
                quoted += 1
                continue
            quoted += kind == "string"
            pieces.append(found[1:-1] if kind == "string" else found)
            self.at = match.end()
        text = "".join(pieces).strip()
        if not pieces:
            raise ValueError(f"line {line}: a value is expected")
        return _scalar(text, line, "double" if quoted else "plain")

    def _close(self, sign: str, line: int) -> None:
        if not self.text.startswith(sign, self.at):
            raise ValueError(f"line {line}: the bracket does not close")
        self.at += 1


def read_hocon(text: str) -> Node:
    return _Hocon(text).read()


# --------------------------------------------------------------------------- Elixir configuration

_ELIXIR = re.compile(
    r"(?P<space>[ \t\r]+)|(?P<newline>\n)|(?P<comment>#[^\n]*)"
    r"|(?P<string>\"(?:[^\"\\\n]|\\.)*\")"
    r"|(?P<timer>:timer\.)"
    r"|(?P<keyword>[A-Za-z_]\w*[?!]?:(?![:\w])|\"(?:[^\"\\\n]|\\.)*\":)"
    r"|(?P<atom>:[A-Za-z_]\w*[?!]?)"
    r"|(?P<number>\d[\d_]*(?:\.\d+)?)"
    r"|(?P<name>[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*[?!]?)"
    r"|(?P<sign>%\{|=>|==|!=|\|\||\|>|<>|&&|->|[\[\]{}(),*+\-/=<>|&.!@^%:'~?;\\])")
_OPENING = ("[", "{", "%{", "(")
_CLOSING = ("]", "}", ")")
_TIMER = {"seconds": "s", "minutes": "m", "hours": "h"}


class _Elixir:
    def __init__(self, text: str) -> None:
        self.tokens: list[tuple[str, str, int]] = []
        at, line = 0, 1
        while at < len(text):
            match = _ELIXIR.match(text, at)
            if match is None:
                raise ValueError(f"line {line}: unreadable text")
            if match.lastgroup not in ("space", "comment"):
                self.tokens.append((match.lastgroup, match.group(), line))
            line += match.group().count("\n")
            at = match.end()
        self.tokens.append(("end", "", line))

    def statements(self) -> list[list[tuple[str, str, int]]]:
        """Token lists, one per statement; a ``do ... end`` block stays in its statement."""
        found: list[list] = []
        current: list = []
        depth = 0
        for token in self.tokens:
            kind, text, _ = token
            if kind == "end" or kind == "newline" and depth <= 0 and not (
                    current and current[-1][1] in (",", "||", "|>", "=", "<>", "&&")):
                if current:
                    found.append(current)
                current, depth = [], 0
                continue
            if text in _OPENING or kind == "name" and text in ("do", "fn"):
                depth += 1
            elif text in _CLOSING or kind == "name" and text == "end":
                depth -= 1
            current.append(token)
        return found

    @staticmethod
    def arguments(tokens: list) -> list[list]:
        """Split at the commas that stand outside every bracket."""
        parts: list[list] = [[]]
        depth = 0
        for token in tokens:
            depth += (token[1] in _OPENING) - (token[1] in _CLOSING)
            if token[1] == "," and depth == 0:
                parts.append([])
            elif token[0] != "newline":
                parts[-1].append(token)
        return [part for part in parts if part]

    def value(self, tokens: list, depth: int = 0) -> Node | None:
        """The literal value of an expression, or None when the file does not say it."""
        if not tokens or depth > _DEPTH:
            return None
        kind, text, line = tokens[0]
        if tokens[0][0] == "keyword":
            return self.keywords(self.arguments(tokens), line, depth)
        level = 0
        for index, token in enumerate(tokens):
            level += (token[1] in _OPENING) - (token[1] in _CLOSING)
            if token[1] == "||" and level == 0:
                right = self.value(tokens[index + 1:], depth + 1)
                if right is not None and right.kind == "scalar" and self._environment(tokens[:index]):
                    right.style = REPLACEABLE
                    return right
                return None
        if len(tokens) == 1:
            if kind == "string":
                return None if "#{" in text else _scalar(text[1:-1], line, "double")
            if kind == "number":
                return _scalar(text.replace("_", ""), line)
            if kind == "atom":
                return _scalar(text[1:], line, "expression")
            if kind == "name" and text in ("true", "false"):
                return _scalar(text, line)
            return None
        if text in ("[", "%{") and tokens[-1][1] == ("]" if text == "[" else "}"):
            parts = self.arguments(tokens[1:-1])
            if text == "%{" or parts and parts[0][0][0] == "keyword":
                return self.keywords(parts, line, depth)
            node = Node("seq", line)
            node.items = [item for part in parts if (item := self.value(part, depth + 1)) is not None]
            return node
        inner = tokens[2:-1] if len(tokens) > 2 and tokens[1][1] == "(" and tokens[-1][1] == ")" else None
        if kind == "timer" and len(tokens) == 5 and tokens[1][1] in _TIMER and tokens[3][0] == "number":
            return _scalar(tokens[3][1].replace("_", "") + _TIMER[tokens[1][1]], line)
        if kind == "name" and inner is not None:
            if text == "String.to_integer":
                return self.value(inner, depth + 1)
            if text == "System.get_env":
                parts = self.arguments(inner)
                default = self.value(parts[1], depth + 1) if len(parts) == 2 else None
                if default is not None and default.kind == "scalar":
                    default.style = REPLACEABLE
                    return default
            return None
        if len(tokens) % 2 and all(t[1] == "*" for t in tokens[1::2]) and all(t[0] == "number" for t in tokens[::2]):
            product = 1
            for token in tokens[::2]:
                if "." in token[1] or len(token[1]) > 12 or product > 10**15:
                    return None
                product *= int(token[1].replace("_", ""))
            return _scalar(str(product), line)
        return None

    @staticmethod
    def _environment(tokens: list) -> bool:
        return any(token[1] in ("System.get_env",) for token in tokens)

    def keywords(self, parts: list[list], line: int, depth: int) -> Node:
        node = Node("map", line)
        for part in parts:
            kind, text, at = part[0]
            if kind == "keyword":
                name, rest = text[:-1].strip('"'), part[1:]
            elif len(part) > 2 and kind in ("string", "atom") and part[1][1] == "=>":
                name, rest = text.strip('":'), part[2:]
            else:
                continue
            value = self.value(rest, depth + 1)
            if value is not None:
                _put(node, name, at, value)
        return node


def read_elixir(text: str, service_of) -> Node:
    """``config :app, key: value`` of the applications that are known services.

    ``service_of`` gives the service of an application's name, or ''. A block under a condition
    is left out, except ``config_env() == :env``, which names the environment.
    """
    reader = _Elixir(text)
    root = Node("map", 1)
    scopes: dict[str, Node] = {}

    def visit(tokens: list, into: Node) -> None:
        head = tokens[0][1]
        if head == "if":
            start = next((i for i, t in enumerate(tokens) if t[1] == "do"), 0)
            condition = [t[1] for t in tokens[1:start]]
            if condition[:4] == ["config_env", "(", ")", "=="] and len(condition) == 5 and tokens[-1][1] == "end":
                word = sysmap.environment_word(condition[4].lstrip(":"))
                body = tokens[start + 1:-1]
                if word and not any(t[1] == "else" for t in body):
                    if word not in scopes:
                        scopes[word] = Node("map", tokens[0][2])
                        _put(root, word, tokens[0][2], scopes[word])
                    inner = _Elixir("")
                    inner.tokens = [*body, ("end", "", tokens[-1][2])]
                    for statement in inner.statements():
                        visit(statement, scopes[word])
            return
        if head != "config" or len(tokens) < 3:
            return
        parts = reader.arguments(tokens[1:])
        if len(parts) < 2 or len(parts[0]) != 1 or parts[0][0][0] != "atom":
            return
        service = service_of(parts[0][0][1][1:].replace("_", "-"))
        if not service:
            return
        rest = parts[1:]
        module = ""
        key = ""
        if rest[0][0][0] == "name" and len(rest[0]) == 1:
            module, rest = rest[0][0][1], rest[1:]
        elif rest[0][0][0] == "atom" and len(rest) == 2:
            key, rest = rest[0][0][1][1:], rest[1:]
        node = into.get(service)
        if node is None:
            node = Node("map", tokens[0][2])
            _put(into, service, tokens[0][2], node)
        # The web endpoint of an application is the application; a repository or client is not.
        if module and not module.endswith(".Endpoint"):
            inner = Node("map", tokens[0][2])
            _put(node, module, tokens[0][2], inner)
            node = inner
        if not rest:
            return
        if key:
            value = reader.value(rest[0])
            if value is not None:
                _put(node, key, rest[0][0][2], value)
            return
        for found, value in reader.keywords(rest, tokens[0][2], 0).entries:
            _put(node, found.text, found.line, value)

    for statement in reader.statements():
        visit(statement, root)
    return root


# --------------------------------------------------------------------------- Python settings

_PYTHON_SETTINGS = re.compile(
    r"(?:^|/)(?:(?:settings|config)\.py|settings/(?:base|common|production|prod|staging|stage|development|dev|test|qa)\.py)$")
_CONSTANT = re.compile(r"[A-Z][A-Z0-9_]*")


def _python_value(node: ast.expr, depth: int = 0) -> Node | None:
    """The literal value of an expression, or None. Nothing is executed."""
    if depth > _DEPTH:
        return None
    line = node.lineno
    if isinstance(node, ast.Constant):
        if isinstance(node.value, str):
            return _scalar(node.value, line, "double")
        if isinstance(node.value, bool):
            return _scalar(str(node.value).lower(), line)
        return _scalar(repr(node.value), line) if isinstance(node.value, (int, float)) else None
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
        sides = [_python_value(node.left, depth + 1), _python_value(node.right, depth + 1)]
        if all(s is not None and s.kind == "scalar" and re.fullmatch(r"\d{1,15}", s.text) for s in sides):
            return _scalar(str(int(sides[0].text) * int(sides[1].text)), line)
        return None
    if isinstance(node, ast.Dict):
        found = Node("map", line)
        for key, value in zip(node.keys, node.values):
            if isinstance(key, ast.Constant) and isinstance(key.value, str):
                inner = _python_value(value, depth + 1)
                if inner is not None:
                    _put(found, key.value, key.lineno, inner)
        return found
    if isinstance(node, (ast.List, ast.Tuple)):
        items = [_python_value(item, depth + 1) for item in node.elts]
        return None if None in items else Node("seq", line, items=items)
    if not isinstance(node, ast.Call):
        return None
    name = _dotted(node.func)
    if name in ("int", "float", "str") and len(node.args) == 1 and not node.keywords:
        return _python_value(node.args[0], depth + 1)
    if name in ("os.environ.get", "os.getenv", "environ.get", "getenv") and len(node.args) == 2:
        default = _python_value(node.args[1], depth + 1)
        if default is not None and default.kind == "scalar":
            default.style = REPLACEABLE
            return default
        return None
    if name in ("timedelta", "datetime.timedelta") and not node.args:
        parts = []
        for keyword in node.keywords:
            unit = {"milliseconds": "ms", "seconds": "s", "minutes": "m", "hours": "h"}.get(keyword.arg or "")
            value = _python_value(keyword.value, depth + 1)
            if not unit or value is None or not re.fullmatch(r"\d+(?:\.\d+)?", value.text):
                return None
            parts.append(value.text + unit)
        return _scalar("".join(parts), line) if parts else None
    return None


def _dotted(node: ast.expr) -> str:
    parts: list[str] = []
    while isinstance(node, ast.Attribute) and len(parts) < 4:
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return ""
    return ".".join([node.id, *reversed(parts)])


def read_python(text: str) -> Node:
    """Upper-case constants at the top level of a settings module."""
    try:
        module = ast.parse(text)
    except (SyntaxError, MemoryError, ValueError) as error:
        raise ValueError(f"not readable as Python: {getattr(error, 'msg', error)}") from None
    root = Node("map", 1)
    for statement in module.body:
        if isinstance(statement, ast.Assign) and len(statement.targets) == 1:
            target, value = statement.targets[0], statement.value
        elif isinstance(statement, ast.AnnAssign) and statement.value is not None:
            target, value = statement.target, statement.value
        else:
            continue
        if isinstance(target, ast.Name) and _CONSTANT.fullmatch(target.id):
            found = _python_value(value)
            if found is not None:
                _put(root, target.id, statement.lineno, found)
    return root


# --------------------------------------------------------------------------- properties with profiles

def read_properties(text: str) -> Node | None:
    """``%profile.key`` lines and Spring documents for a profile. None for a plain file."""
    lines = text.split("\n")
    profiles: list[str | None] = [""] * len(lines)      # '' everywhere, None for an unknown profile
    start = 0
    is_profiled = False
    for end in range(len(lines) + 1):
        if end == len(lines) or lines[end].rstrip() in ("#---", "!---"):
            for number in range(start, end):
                key, sign, value = lines[number].partition("=")
                if sign and key.strip() in ("spring.config.activate.on-profile", "spring.profiles"):
                    word = sysmap.environment_word(value) or None
                    profiles[start:end] = [word] * (end - start)
                    is_profiled = True
            start = end + 1
    for number, line in enumerate(lines):
        match = re.match(r"\s*%([\w-]+(?:,[\w-]+)*)\.", line)
        if match:
            is_profiled = True
            words = match[1].split(",")
            profiles[number] = sysmap.environment_word(words[0]) or None if len(words) == 1 else None
            lines[number] = line[match.end():]
    if not is_profiled:
        return None
    root = Node("map", 1)
    for word in dict.fromkeys(profiles):
        if word is None:
            continue
        kept = "\n".join(line if profiles[n] == word else "" for n, line in enumerate(lines))
        found = records._Keys(kept).read()
        if not word:
            for key, value in found.entries:
                _put(root, key.text, key.line, value)
        elif found.entries:
            _put(root, word, found.entries[0][0].line, found)
    return root


# --------------------------------------------------------------------------- what generic.py reads

def documents(reader, file) -> list[Node] | None:
    """The trees of a file that only this module reads; None for every other file."""
    path = file.path.lower()
    if path.endswith(".exs") and re.search(r"(?:^|/)config/[\w-]+\.exs$", path):
        return [read_elixir(file.text.replace("\r\n", "\n"), reader._exact)]
    if _PYTHON_SETTINGS.search(path):
        return [read_python(file.text)]
    if path.endswith(".properties"):
        tree = read_properties(file.text.replace("\r\n", "\n"))
        return None if tree is None else [tree]
    return None


def is_constants(path: str) -> bool:
    """Whether the names of a file are constants of a program and not environment variables."""
    return _PYTHON_SETTINGS.search(path.lower()) is not None


# --------------------------------------------------------------------------- formats with a fixed meaning

#: Endings of files that ``direct`` reads by itself.
_OWN_SUFFIXES = (".dot", ".gv", ".dsl", ".apib", ".tsp")
_CALL_LABEL = re.compile(
    r"(?:(?:makes? )?(?:(?:synchronous|sync|api|http|https|rest|grpc|rpc) )*(?:calls?|requests?)|calls?|uses|invokes"
    r"|http|https|rest|grpc|rpc)(?: .*)?", re.IGNORECASE)
_NEGATED = re.compile(r"\b(?:not|never|no|forbidden|denied)\b", re.IGNORECASE)
#: A graph that says by its name that its arrows are something else.
_OTHER_GRAPH = re.compile(r"(?<![a-z])(?:data[-_ ]?flow|flow|events?|deploy\w*|build|start\w*|order|owner\w*|state)(?![a-z])",
                          re.IGNORECASE)
METHODS = ("GET", "PUT", "POST", "DELETE", "OPTIONS", "HEAD", "PATCH")


def is_own(path: str) -> bool:
    """Whether a file that is no program code is read here, so that it is not "unrecognised"."""
    return path.lower().endswith((*_OWN_SUFFIXES, ".json5", ".jsonc"))


def direct(reader, file) -> None:
    """Facts of a file whose format says what it means. ``reader`` is ``generic.Reader``."""
    path = file.path.lower()
    text = file.text.removeprefix("\ufeff").replace("\r\n", "\n")
    if path.endswith((".dot", ".gv")):
        _calls(reader, *_read_dot(text, file.path.rsplit("/", 1)[-1]))
    elif path.endswith(".dsl"):
        _calls(reader, *_read_structurizr(text))
    elif path.endswith((".apib", ".tsp", ".go")):
        owner = reader.facts.owning_service(file)
        if owner is None or path.endswith("_test.go"):
            return
        if path.endswith(".apib"):
            _endpoints(reader, owner[1], _read_blueprint(text))
        elif path.endswith(".tsp"):
            _endpoints(reader, owner[1], _read_typespec(text))
        else:
            _read_go(reader, file, owner[1], text)


def _calls(reader, names: dict[str, str], edges: list[tuple[str, str, int, str]]) -> None:
    """Edges ``(source, target, line, doubt)``; a doubt of None marks an edge that is no call."""
    found = []
    partial: set[str] = set()
    for source, target, line, doubt in edges:
        caller, callee = (reader._exact(names.get(node, node)) for node in (source, target))
        if not caller or doubt != "":
            partial.add(caller)
        if caller and callee and caller != callee and doubt is not None:
            found.append((caller, callee, line, doubt))
    for caller, callee, line, doubt in found:
        reader._add(caller, "dependency", callee, callee, line, "->", reader.nowhere(),
                    doubt, "address" if caller in partial else "list")


def _label_doubt(label: str) -> str | None:
    """'' for a call, None for a label that says something else."""
    label = label.strip()
    if not label:
        return ""
    return "" if _CALL_LABEL.fullmatch(label) and not _NEGATED.search(label) else None


_DOT = re.compile(
    r"(?P<space>[ \t\r]+)|(?P<newline>\n)|(?P<line>//[^\n]*|#[^\n]*)|(?P<block>/\*)"
    r"|(?P<string>\"(?:[^\"\\]|\\[\s\S])*\")|(?P<sign>->|--|[{}\[\]=;,:+])|(?P<html><)"
    r"|(?P<word>(?:[^\s{}\[\]=;,:+\"<>/#-]|-(?![->]))+)|(?P<other>.)")


def _read_dot(text: str, name: str) -> tuple[dict[str, str], list]:
    tokens: list[tuple[str, str, int]] = []
    at, line = 0, 1
    while at < len(text):
        match = _DOT.match(text, at)
        if match is None:
            return {}, []
        kind, found, end = match.lastgroup, match.group(), match.end()
        if kind == "other" or kind == "html":
            return {}, []                   # unfinished string, or a label in HTML
        if kind == "block":
            close = text.find("*/", end)
            if close < 0:
                return {}, []
            found, end = text[at:close + 2], close + 2
        elif kind == "string":
            tokens.append(("word", found[1:-1].replace('\\"', '"'), line))
        elif kind in ("sign", "word"):
            tokens.append((kind, found, line))
        line += found.count("\n")
        at = end
    opening = next((i for i, t in enumerate(tokens) if t[1] == "{"), -1)
    head = [t[1].lower() for t in tokens[:max(opening, 0)]]
    if opening < 0 or "digraph" not in head:
        return {}, []
    title = " ".join([name, *head])
    names: dict[str, str] = {}
    edges: list = []
    defaults: dict[str, str] = {}
    chain: list[tuple[str, int]] = []
    index = opening + 1
    while index < len(tokens):
        kind, found, number = tokens[index]
        index += 1
        if kind == "word" and index < len(tokens) and tokens[index][1] == "=":
            if found.lower() == "label" and index + 1 < len(tokens):
                title += " " + tokens[index + 1][1]
            index += 2
            continue
        if found == "->":
            continue
        if kind != "word":
            chain = []
            continue
        chain.append((found, number))
        if index < len(tokens) and tokens[index][1] == "->":
            if index + 1 < len(tokens) and tokens[index + 1][0] != "word":
                chain = []                  # an edge to a group
            continue
        attributes: dict[str, str] = {}
        while index < len(tokens) and tokens[index][1] == "[":
            index += 1
            while index < len(tokens) and tokens[index][1] != "]":
                if index + 2 < len(tokens) and tokens[index + 1][1] == "=":
                    attributes[tokens[index][1].lower()] = tokens[index + 2][1]
                    index += 3
                else:
                    index += 1
            index += 1
        if chain[0][0].lower() in ("graph", "node", "edge") and len(chain) == 1:
            if chain[0][0].lower() == "edge":
                defaults.update(attributes)
        elif len(chain) == 1:
            if "label" in attributes:
                names[found] = attributes["label"].split("\\n")[0].strip()
        else:
            attributes = {**defaults, **attributes}
            doubt = _label_doubt(attributes.get("label", ""))
            if attributes.get("style") == "invis" or attributes.get("dir") in ("back", "both", "none"):
                doubt = None
            elif doubt == "" and attributes.get("style") in ("dashed", "dotted"):
                doubt = "a dashed or dotted arrow may mean something else than a call"
            edges += [(a, b, where, doubt) for (a, where), (b, _) in zip(chain, chain[1:])]
        chain = []
    if _OTHER_GRAPH.search(title):
        edges = [(a, b, where, None if doubt is None else "the graph's name says that its arrows may not be calls")
                 for a, b, where, doubt in edges]
    return names, edges


_ELEMENT = re.compile(r"\s*([A-Za-z_]\w*)\s*=\s*(?:softwaresystem|container|component)\s+\"([^\"]*)\"", re.IGNORECASE)
_RELATION = re.compile(r"\s*([A-Za-z_][\w.]*)\s*->\s*([A-Za-z_][\w.]*)(?:\s+\"([^\"]*)\")?")


def _read_structurizr(text: str) -> tuple[dict[str, str], list]:
    names: dict[str, str] = {}
    edges: list = []
    depth = 0
    views = 0                               # depth at which a block of views began
    comment = False
    for number, line in enumerate(text.split("\n"), start=1):
        stripped = line.strip()
        if comment:
            comment = "*/" not in stripped
            continue
        if stripped.startswith("/*"):
            comment = "*/" not in stripped
            continue
        if stripped.startswith(("#", "//")):
            continue
        bare = re.sub(r"\"[^\"]*\"", '""', stripped)
        if not views and re.match(r"(?:views|deploymentenvironment)\b", bare, re.IGNORECASE) and bare.endswith("{"):
            views = depth + 1
        if not views:
            if element := _ELEMENT.match(line):
                known = names.get(element[1])
                names[element[1]] = element[2] if known in (None, element[2]) else ""
            elif relation := _RELATION.match(line):
                source, target = (word.rsplit(".", 1)[-1] for word in relation.groups()[:2])
                edges.append((source, target, number, _label_doubt(relation[3] or "")))
        depth += bare.count("{") - bare.count("}")
        if views and depth < views:
            views = 0
    # An identifier stands only for the element that it names.
    return names, [edge for edge in edges if names.get(edge[0]) and names.get(edge[1])]


def _endpoints(reader, service: str, found: list[tuple[str, str, int]]) -> None:
    for method, path, line in found:
        name = f"{method.upper()} {path}"
        reader._add(service, "endpoint", name, sysmap.endpoint_norm(method, path), line, "endpoint", reader.nowhere())


def _read_blueprint(text: str) -> list[tuple[str, str, int]]:
    """``## Name [POST /path]``, ``# GET /path``, and actions below ``## Name [/path]``."""
    found = []
    resource = ""
    fenced = False
    for number, line in enumerate(text.split("\n"), start=1):
        if line.startswith(("```", "~~~")):
            fenced = not fenced
        if fenced or not line.startswith("#"):
            continue
        title = line.lstrip("#").strip()
        inside = title[title.rfind("[") + 1:-1] if title.endswith("]") and "[" in title else title
        words = inside.split()
        method = words[0] if words and words[0] in METHODS else ""
        path = words[-1] if words and words[-1].startswith("/") and len(words) <= 2 else ""
        path = re.sub(r"\{[?&#][^{}]*\}", "", path)
        if path and not method and len(words) == 1:
            resource = path
        elif method and len(words) <= 2 and (path or len(words) == 1 and resource):
            found.append((method, path or resource, number))
        elif title.startswith(("Group ", "Data Structures")):
            resource = ""
    return found


_TSP = re.compile(
    r"(?P<newline>\n)|(?P<line>//[^\n]*)|(?P<block>/\*)|(?P<string>\"(?:[^\"\\\n]|\\.)*\")"
    r"|(?P<decorator>@[A-Za-z][\w.]*)|(?P<sign>[{}();:])|(?P<word>[A-Za-z_]\w*)|(?P<other>.)")


def _read_typespec(text: str) -> list[tuple[str, str, int]]:
    """``@route`` on namespaces, interfaces and operations, with ``@get``, ``@post`` and so on."""
    if "@autoRoute" in text:
        return []                           # the paths are computed, not written
    found: list = []
    prefixes: list[str] = []                # one entry for each open brace
    file_prefix = route = block = ""
    verb: tuple[str, int] | None = None
    parens = 0
    expects_route = opens_block = False
    at, line = 0, 1
    while at < len(text):
        match = _TSP.match(text, at)
        if match is None:
            return []
        kind, word, end = match.lastgroup, match.group(), match.end()
        if kind == "block":
            close = text.find("*/", end)
            if close < 0:
                return []
            word, end = text[at:close + 2], close + 2
        if expects_route and kind == "string":
            route, expects_route = word[1:-1], False
        if parens == 0:
            if kind == "decorator":
                expects_route = word == "@route"
                if word[1:].upper() in ("GET", "PUT", "POST", "DELETE", "PATCH", "HEAD"):
                    verb = word[1:].upper(), line
            elif word in ("namespace", "interface"):
                opens_block, block, route = True, route, ""
            elif word == "{":
                prefixes.append(block if opens_block else "")
                opens_block, block = False, ""
            elif word == "}":
                if prefixes:
                    prefixes.pop()
            elif word == ";":
                if opens_block:             # "namespace Name;" holds for the whole file
                    file_prefix, opens_block, block = block, False, ""
                elif verb:
                    path = "".join("/" + part.strip("/") for part in [file_prefix, *prefixes, route] if part.strip("/"))
                    if path:
                        found.append((verb[0], path, verb[1]))
                verb, route = None, ""
        parens += (word == "(") - (word == ")")
        line += word.count("\n")
        at = end
    return found


_GO_ROUTE = re.compile(r"\.(?:HandleFunc|Handle)\(\s*\"(GET|PUT|POST|DELETE|OPTIONS|HEAD|PATCH) +(/[^\"\s]*)\"")
_GO_ENV = re.compile(r"\bos\.(?:Getenv|LookupEnv)\(\s*\"([A-Za-z_]\w*)\"\s*\)")


def _read_go(reader, file, service: str, text: str) -> None:
    endpoints = []
    comment = False
    for number, line in enumerate(text.split("\n"), start=1):
        if comment:
            end = line.find("*/")
            if end < 0:
                continue
            line, comment = line[end + 2:], False
        if line.lstrip().startswith("//"):
            continue
        if line.lstrip().startswith("/*"):
            comment = "*/" not in line
            continue
        for match in _GO_ROUTE.finditer(line):
            path = match[2].replace("{$}", "").replace("...}", "}")
            endpoints.append((match[1], path, number))
        for match in _GO_ENV.finditer(line):
            reader._add(service, "setting", match[1], match[1], number, match[1], reader.nowhere())
    _endpoints(reader, service, endpoints)
