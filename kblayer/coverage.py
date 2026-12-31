"""What an agent was shown: files read through the shell, and the processing coverage receipt.

Two parts:

* ``shell_reads`` works out which files a shell command read. It interprets a small, stated
  subset of Bash and PowerShell. It never runs anything and never expands a wildcard or a
  variable. A command that reads files it cannot name is reported as unresolved, not ignored.
* ``exposures`` and ``receipt`` join the exposure trace with the latest scan.

Limits of ``shell_reads``, to be repeated wherever its result is shown:

* Programs it does not know (a build tool, a test runner) are ignored, although they may print
  file contents.
* A read may show only part of a file, and a command may keep what it read in a variable.
* Aliases, shell functions and remote commands (``ssh``, ``docker exec``) are not followed.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Iterable

from kblayer import store

#: Outcomes the hook writes to the trace, besides 'ok'.
UNRESOLVED = "unresolved_shell_read"
NAMES_ONLY = "names_only"

MAX_COMMAND_CHARS = 20_000
MAX_DEPTH = 4


# --------------------------------------------------------------------------- words of a command

@dataclass(frozen=True)
class Word:
    """One word of a command, with quotes removed."""

    text: str
    dynamic: bool = False       # holds a variable or a nested command
    glob: bool = False          # holds an unquoted wildcard
    after_comma: bool = False   # PowerShell: a further element of the same argument


@dataclass
class Stage:
    """One program call in a pipeline."""

    words: list[Word] = field(default_factory=list)
    inputs: list[Word] = field(default_factory=list)    # files given with '<'
    script: str | None = None                           # here-document text
    output_to_file: bool = False

    def is_empty(self) -> bool:
        return not (self.words or self.inputs or self.script or self.output_to_file)


@dataclass
class Found:
    """What the analysis of a command collects."""

    reads: list[tuple[str | None, str, bool]] = field(default_factory=list)  # base, path, recursive
    unresolved: list[str] = field(default_factory=list)

    def gap(self, reason: str) -> None:
        if reason not in self.unresolved:
            self.unresolved.append(reason)


class _Unbalanced(ValueError):
    """A quote or bracket is never closed."""


def _closing(text: str, start: int) -> int:
    """Index of the ')' that closes a bracket whose content begins at ``start``."""
    depth, position = 1, start
    while position < len(text):
        char = text[position]
        if char in "'\"":
            end = text.find(char, position + 1)
            if end < 0:
                raise _Unbalanced
            position = end
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return position
        position += 1
    raise _Unbalanced


_REDIRECT = re.compile(r"(?P<source>\d|&|\*)?(?P<kind><<<|<<-?|<>|>>|>\||>|<)(?P<to>&(?:\d|-))?")
_VARIABLE = {
    "bash": re.compile(r"\$(?:\{[^}]*\}|\w+|[?!@*#$-])"),
    "powershell": re.compile(r"\$(?:\{[^}]*\}|[\w:]+|[?$^])"),
}
_PS_ASSIGNMENT = re.compile(r"(?:\[[\w.\[\]]+\]\s*)?\$[\w:]+\s*[+]?=(?!=)\s*")
_HERE_STRING = re.compile(r"@(['\"])\r?\n(.*?)\r?\n\1@", re.S)


class _Reader:
    """Splits a command into pipelines. ``pipelines`` also holds '(' and ')' as markers."""

    def __init__(self, text: str, dialect: str) -> None:
        self.text = text
        self.dialect = dialect
        self.is_bash = dialect == "bash"
        self.position = 0
        self.pipelines: list[list[Stage] | str] = []
        self.nested: list[str] = []      # commands inside $( ), backticks and PowerShell brackets
        self.stages: list[Stage] = [Stage()]
        self.here_documents: list[tuple[Stage, str]] = []
        self.after_comma = False

    # ---- structure

    def read(self) -> "_Reader":
        while self.position < len(self.text):
            self._step()
        self._end_pipeline()
        return self

    def _end_pipeline(self) -> None:
        if not (len(self.stages) == 1 and self.stages[0].is_empty()):
            self.pipelines.append(self.stages)
        self.stages = [Stage()]

    def _step(self) -> None:
        text, at = self.text, self.position
        char = text[at]
        stage = self.stages[-1]
        if char == "\n":
            self.position += 1
            self._end_pipeline()
            self._read_here_documents()
        elif char in " \t\r":
            self.position += 1
        elif char == "\\" and self.is_bash and text[at + 1:at + 2] in ("\n", "\r"):
            self.position = text.index("\n", at) + 1 if "\n" in text[at:] else len(text)
        elif char == "`" and not self.is_bash and text[at + 1:at + 2] in ("\n", "\r"):
            self.position = text.index("\n", at) + 1 if "\n" in text[at:] else len(text)
        elif char == "#":
            end = text.find("\n", at)
            self.position = len(text) if end < 0 else end
        elif text.startswith(("&&", "||"), at):
            self.position += 2
            self._end_pipeline()
        elif char == "|":
            self.position += 2 if text.startswith("|&", at) else 1
            self.stages.append(Stage())
        elif self._redirect(stage):
            pass
        elif char in ";&":
            self.position += 1
            self._end_pipeline()
        elif char == "," and not self.is_bash:
            self.position += 1
            self.after_comma = True
        elif char in "()":
            self._bracket(char, stage)
        elif char in "{}" and (not self.is_bash or not text[at + 1:at + 2].strip(" \t\r\n;")):
            self.position += 1
            self._end_pipeline()
        elif not self.is_bash and not stage.words and _PS_ASSIGNMENT.match(text, at):
            self.position = _PS_ASSIGNMENT.match(text, at).end()
        else:
            stage.words.append(self._word())

    def _bracket(self, char: str, stage: Stage) -> None:
        """A bracket is a subshell, except as an argument in PowerShell: a computed value."""
        self.position += 1
        if char == "(" and not self.is_bash and stage.words:
            end = _closing(self.text, self.position)
            self.nested.append(self.text[self.position:end])
            stage.words.append(Word("(...)", dynamic=True, after_comma=self.after_comma))
            self.after_comma = False
            self.position = end + 1
            return
        self._end_pipeline()
        self.pipelines.append(char)

    def _redirect(self, stage: Stage) -> bool:
        match = _REDIRECT.match(self.text, self.position)
        if match is None:
            return False
        kind, source = match["kind"], match["source"]
        self.position = match.end()
        if match["to"]:
            return True
        if kind == "<" and self.text.startswith("(", self.position):
            return True     # process substitution: the bracket is read as its own command
        while self.text[self.position:self.position + 1] in (" ", "\t"):
            self.position += 1
        if self.position >= len(self.text) or self.text[self.position] in "\r\n;|&()":
            return True
        target = self._word()
        if kind in ("<<", "<<-"):
            self.here_documents.append((stage, target.text))
        elif kind == "<<<":
            stage.script = target.text
        elif kind in ("<", "<>"):
            stage.inputs.append(target)
        elif source in (None, "1", "&", "*"):
            stage.output_to_file = True
        return True

    def _read_here_documents(self) -> None:
        for stage, marker in self.here_documents:
            lines = []
            while self.position < len(self.text):
                end = self.text.find("\n", self.position)
                end = len(self.text) if end < 0 else end
                line = self.text[self.position:end].rstrip("\r")
                self.position = min(end + 1, len(self.text))
                if line.strip("\t") == marker:
                    break
                lines.append(line)
            stage.script = "\n".join(lines)
        self.here_documents = []

    # ---- one word

    def _word(self) -> Word:
        text = self.text
        here = None if self.is_bash else _HERE_STRING.match(text, self.position)
        after_comma, self.after_comma = self.after_comma, False
        if here:
            self.position = here.end()
            return Word(here[2], dynamic=here[1] == '"' and "$" in here[2], after_comma=after_comma)
        parts: list[str] = []
        state = {"dynamic": False, "glob": False}
        stops = " \t\r\n;|&<>()" if self.is_bash else " \t\r\n;|&<>(){},"
        while self.position < len(text) and text[self.position] not in stops:
            char = text[self.position]
            if char == "'":
                parts.append(self._single_quoted())
            elif char == '"':
                parts.append(self._double_quoted(state))
            elif char == "$" or (char == "`" and self.is_bash):
                parts.append(self._expansion(state))
            elif char == ("\\" if self.is_bash else "`"):
                parts.append(text[self.position + 1:self.position + 2])
                self.position += 2
            else:
                state["glob"] |= char in "*?["
                parts.append(char)
                self.position += 1
        if not self.is_bash and text[self.position:self.position + 1] == "(" and parts:
            state["dynamic"] = True      # a method call; its argument is read as a bracket
        value = "".join(parts)
        if self.is_bash and re.search(r"\{[^{}]*(?:,|\.\.)[^{}]*\}", value):
            state["glob"] = True         # a brace list; quoted ones are rare and only add caution
        return Word(value, state["dynamic"], state["glob"], after_comma)

    def _single_quoted(self) -> str:
        parts, at = [], self.position + 1
        while True:
            end = self.text.find("'", at)
            if end < 0:
                raise _Unbalanced
            parts.append(self.text[at:end])
            if self.is_bash or self.text[end + 1:end + 2] != "'":
                self.position = end + 1
                return "".join(parts)
            parts.append("'")            # PowerShell writes a quote inside quotes twice
            at = end + 2

    def _double_quoted(self, state: dict) -> str:
        parts = []
        self.position += 1
        while self.position < len(self.text):
            char = self.text[self.position]
            following = self.text[self.position + 1:self.position + 2]
            if char == '"':
                self.position += 1
                if not self.is_bash and following == '"':
                    parts.append('"')
                    self.position += 1
                    continue
                return "".join(parts)
            if char == "$" or (char == "`" and self.is_bash):
                parts.append(self._expansion(state))
            elif char == "\\" and self.is_bash and following and following in '$`"\\\n':
                parts.append("" if following == "\n" else following)
                self.position += 2
            elif char == "`" and not self.is_bash:
                parts.append(following)
                self.position += 2
            else:
                parts.append(char)
                self.position += 1
        raise _Unbalanced

    def _expansion(self, state: dict) -> str:
        """A variable or nested command. Its text is kept, so that a nested shell sees it too."""
        text, at = self.text, self.position
        if text[at] == "`":
            end = text.find("`", at + 1)
            if end < 0:
                raise _Unbalanced
            self.nested.append(text[at + 1:end])
        elif text.startswith("$(", at):
            end = _closing(text, at + 2)
            if not text.startswith("$((", at):
                self.nested.append(text[at + 2:end])
        else:
            match = _VARIABLE[self.dialect].match(text, at)
            if match is None:            # a lone '$', as at the end of a search pattern
                self.position += 1
                return "$"
            end = match.end() - 1
        self.position = end + 1
        state["dynamic"] = True
        return text[at:end + 1]


# --------------------------------------------------------------------------- program options

@dataclass(frozen=True)
class Spec:
    """How a reading program takes its arguments."""

    short: str = ""                             # one-letter options that take a value
    long: frozenset[str] = frozenset()          # long options that take a value
    program: bool = False                       # the first plain argument is a pattern or script
    program_options: frozenset[str] = frozenset()   # options that supply the pattern instead
    quiet: frozenset[str] = frozenset()         # options that show names or counts, not content
    recursive: frozenset[str] = frozenset()
    always_recursive: bool = False


def _set(words: str) -> frozenset[str]:
    return frozenset(words.split())


_GREP = Spec(
    "efmABCdD",
    _set("regexp file max-count after-context before-context context include exclude exclude-dir "
         "exclude-from label directories devices binary-files"),
    True, _set("e f regexp file"),
    _set("l L c q files-with-matches files-without-match count quiet silent"),
    _set("r R recursive dereference-recursive"),
)
_RG = Spec(
    "efgtTmABCjdMEr",
    _set("regexp file glob iglob type type-not max-count after-context before-context context "
         "threads max-depth max-columns encoding replace sort sortr color colors engine "
         "max-filesize ignore-file pre pre-glob context-separator"),
    True, _set("e f regexp file"),
    _set("l c q files files-with-matches files-without-match count count-matches quiet type-list"),
    always_recursive=True,
)
_LINES = Spec("ncs", _set("lines bytes pid sleep-interval"))
_AWK = Spec("Fvf", _set("field-separator assign file"), True, _set("f file"))
_PAGER = Spec("", _set("line-range language theme style highlight-line"))
_PLAIN = Spec()

READERS: dict[str, Spec] = {
    "cat": _PLAIN, "tac": _PLAIN, "rev": _PLAIN, "comm": _PLAIN, "hexdump": Spec("nsef"),
    "nl": Spec("bsvwidhfln"), "head": _LINES, "tail": _LINES,
    "less": _PAGER, "more": _PAGER, "bat": _PAGER, "batcat": _PAGER,
    "sed": Spec("efl", _set("expression file line-length"), True, _set("e f expression file"),
                _set("i in-place")),
    "awk": _AWK, "gawk": _AWK, "mawk": _AWK, "nawk": _AWK,
    "grep": _GREP, "egrep": _GREP, "fgrep": _GREP, "rg": _RG, "ag": _RG, "ack": _RG,
    "cut": Spec("dfcb", _set("delimiter fields characters bytes output-delimiter")),
    "sort": Spec("ktoST", _set("key field-separator output buffer-size temporary-directory")),
    "uniq": Spec("fsw"), "paste": Spec("d", _set("delimiters")), "fold": Spec("w", _set("width")),
    "column": Spec("soN", _set("separator output-separator table-columns")),
    "diff": Spec("UCWxI", _set("unified context width exclude label"), quiet=_set("q brief"),
                 recursive=_set("r recursive")),
    "strings": Spec("nte"), "xxd": Spec("lsc"), "od": Spec("ANjtw"), "base64": Spec("w"),
    "jq": Spec("fL", _set("from-file indent"), True, _set("f from-file")),
    "yq": Spec("", frozenset(), True),
}

#: At the end of a pipeline these leave a number, a hash or nothing of what was read.
_CONTENT_SINKS = _set("wc md5sum sha1sum sha256sum cksum measure-object measure out-null out-file "
                      "set-content sc add-content ac clip clip.exe")
#: Words that may stand in front of the program that does the work.
_WRAPPERS = _set("sudo env command builtin exec nohup time stdbuf nice winpty do then else if elif "
                 "while until ! timeout")
_SCRIPT_RUNNERS = _set("python python3 py node ruby perl php deno bun bash sh zsh dash ksh "
                       "powershell pwsh cscript wscript source .")
_GIT_CONTENT = _set("show diff grep blame cat-file annotate")
_GIT_SUMMARY = _set("--stat --name-only --name-status --shortstat --numstat --quiet -q -t -s -e -l")


@dataclass
class _Arguments:
    operands: list[Word] = field(default_factory=list)
    flags: set[str] = field(default_factory=set)


def _parse_arguments(words: list[Word], spec: Spec, name: str) -> _Arguments:
    """Separate options, their values and plain arguments."""
    found = _Arguments()
    position = 0
    while position < len(words):
        word = words[position]
        text = word.text
        position += 1
        if text == "--":
            found.operands += words[position:]
            break
        if name == "jq" and text in ("--arg", "--argjson", "--slurpfile", "--rawfile"):
            position += 2
        elif text.startswith("--"):
            option, has_value, _ = text[2:].partition("=")
            found.flags.add(option)
            position += int(option in spec.long and not has_value)
        elif text.startswith("-") and len(text) > 1:
            for index, letter in enumerate(text[1:], start=1):
                found.flags.add(letter)
                if name == "sed" and letter == "i":
                    break                # the rest is a backup suffix
                if letter in spec.short:
                    position += int(index == len(text) - 1)
                    break
        elif text.startswith("+") and name in ("less", "more", "tail"):
            continue
        else:
            found.operands.append(word)
    return found


# --------------------------------------------------------------------------- PowerShell cmdlets

@dataclass(frozen=True)
class Cmdlet:
    """A reading cmdlet: its positional parameters in order, and what its parameters take."""

    positions: tuple[str, ...]
    values: tuple[str, ...]
    switches: tuple[str, ...] = ()


_GET_CONTENT = Cmdlet(
    ("path",),
    ("path", "literalpath", "totalcount", "head", "first", "tail", "last", "encoding", "readcount",
     "delimiter", "filter", "include", "exclude", "stream", "credential"),
    ("raw", "wait", "force", "asbytestream"),
)
_SELECT_STRING = Cmdlet(
    ("pattern", "path"),
    ("path", "literalpath", "pattern", "context", "encoding", "include", "exclude", "culture",
     "inputobject"),
    ("casesensitive", "simplematch", "allmatches", "notmatch", "list", "quiet", "raw", "noemphasis"),
)
_IMPORT_CSV = Cmdlet(("path", "delimiter"), ("path", "literalpath", "delimiter", "header", "encoding"),
                     ("useculture",))
_FORMAT_HEX = Cmdlet(("path",), ("path", "literalpath", "encoding", "count", "offset"), ("raw",))

CMDLETS: dict[str, Cmdlet] = {
    "get-content": _GET_CONTENT, "gc": _GET_CONTENT, "type": _GET_CONTENT, "cat": _GET_CONTENT,
    "select-string": _SELECT_STRING, "sls": _SELECT_STRING,
    "import-csv": _IMPORT_CSV, "ipcsv": _IMPORT_CSV, "format-hex": _FORMAT_HEX, "fhx": _FORMAT_HEX,
}
_LISTERS = _set("get-childitem gci ls dir get-item gi resolve-path rvpa")

_DOTNET_READ = re.compile(
    r"\[(?:System\.)?IO\.File\]::(?:ReadAllText|ReadAllLines|ReadLines|ReadAllBytes|OpenText|OpenRead)"
    r"\(\s*(?:'(?P<single>[^']*)'|\"(?P<double>[^\"$`]*)\")?", re.I)


def _cmdlet_paths(words: list[Word], cmdlet: Cmdlet) -> tuple[list[Word], bool]:
    """The path arguments of a cmdlet, and whether it shows content at all."""
    bound: dict[str, list[Word]] = {}
    positional: list[list[Word]] = []
    shows_content = True
    position = 0
    while position < len(words):
        word = words[position]
        position += 1
        name = re.match(r"-([A-Za-z]+)(?::(.*))?$", word.text)
        if name is None or word.after_comma:
            if word.after_comma and positional:
                positional[-1].append(word)
            else:
                positional.append([word])
            continue
        given = name[1].lower()
        known = cmdlet.values + cmdlet.switches
        full = given if given in known else next((k for k in known if k.startswith(given)), given)
        if full == "quiet":
            shows_content = False
        if full not in cmdlet.values:
            continue
        values = [Word(name[2], word.dynamic, word.glob)] if name[2] else words[position:position + 1]
        position += 0 if name[2] else 1
        while position < len(words) and words[position].after_comma:
            values.append(words[position])
            position += 1
        bound[full] = values
    taken = "path" if "literalpath" in bound else ""
    free = [name for name in cmdlet.positions if name not in bound and name != taken]
    for name, values in zip(free, positional):
        bound[name] = values
    literal = [Word(w.text, w.dynamic) for w in bound.get("literalpath", [])]
    return bound.get("path", []) + literal, shows_content


# --------------------------------------------------------------------------- code given inline

def _python_reads(code: str) -> tuple[list[str], bool]:
    """Files that inline Python opens by a literal path, and whether it opens others."""
    import ast

    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError):
        return [], re.search(r"open\s*\(|read_\w+\s*\(|glob", code) is not None
    paths, others = [], False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        function = node.func
        name = getattr(function, "id", getattr(function, "attr", ""))
        arguments = list(node.args)
        owner = getattr(function, "value", None)
        if name in ("read_text", "read_bytes") or (name == "open" and _is_path_call(owner)):
            path = owner.args[0] if _is_path_call(owner) and len(owner.args) == 1 else None
        elif name == "open" or (name.startswith("read_") and arguments):
            path = arguments.pop(0) if arguments else None
        elif name in ("glob", "iglob", "rglob", "walk", "scandir") or "fileinput" in ast.dump(function):
            others = True
            continue
        else:
            continue
        mode = next((k.value for k in node.keywords if k.arg == "mode"),
                    arguments[0] if name == "open" and arguments else None)
        if isinstance(getattr(mode, "value", None), str) and re.search("[wax]", mode.value):
            continue
        if isinstance(getattr(path, "value", None), str):
            paths.append(path.value)
        else:
            others = True
    return paths, others


def _is_path_call(node: object) -> bool:
    import ast

    if not isinstance(node, ast.Call):
        return False
    return getattr(node.func, "id", getattr(node.func, "attr", "")) == "Path"


# --------------------------------------------------------------------------- the analysis

class _Analysis:
    """Walks the pipelines of a command, following 'cd', and collects what was read."""

    def __init__(self, cwd: str, found: Found) -> None:
        self.base: str | None = cwd
        self.found = found
        self.dialect = "bash"

    def run(self, command: str, dialect: str, depth: int = 0) -> None:
        if depth > MAX_DEPTH:
            self.found.gap("commands are nested too deeply")
            return
        outer, self.dialect = self.dialect, dialect
        reader = _Reader(command, dialect).read()
        for nested in reader.nested:
            before = self.base
            self.run(nested, dialect, depth + 1)
            self.base = before
        if dialect == "powershell":
            for match in _DOTNET_READ.finditer(command):
                literal = match["single"] or match["double"]
                self._read(self._separated(Word(literal)) if literal else Word("", dynamic=True))
        saved: list[str | None] = []
        for part in reader.pipelines:
            if part == "(":
                saved.append(self.base)
            elif part == ")":
                before = saved.pop() if saved else self.base
                self.base = before if dialect == "bash" else self.base
            else:
                self._pipeline(part, dialect, depth)
        self.dialect = outer

    def _pipeline(self, stages: list[Stage], dialect: str, depth: int) -> None:
        shown = self.found
        if self._hides_output(stages[-1]):
            self.found = Found()         # what was read did not reach the agent
        try:
            upstream = ""
            for number, stage in enumerate(stages):
                for word in stage.inputs:
                    self._read(word)
                words = self._strip_wrappers(stage.words)
                name = _program(words[0]) if words else ""
                if words:
                    self._call(name, words, stage, dialect, depth, number > 0, upstream)
                upstream = name
        finally:
            self.found = shown

    @staticmethod
    def _hides_output(last: Stage) -> bool:
        if last.output_to_file:
            return True
        words = _Analysis._strip_wrappers(last.words)
        name = _program(words[0]) if words else ""
        spec = READERS.get(name)
        if spec and _parse_arguments(words[1:], spec, name).flags & spec.quiet:
            return True
        return name in _CONTENT_SINKS

    @staticmethod
    def _strip_wrappers(words: list[Word]) -> list[Word]:
        words = list(words)
        while words:
            text = words[0].text
            name = _program(words[0])
            if re.match(r"[A-Za-z_]\w*\+?=", text) and not text.startswith("$"):
                words.pop(0)
            elif name in _WRAPPERS:
                words.pop(0)
                while words and words[0].text.startswith("-"):
                    words.pop(0)
                if name == "timeout" and words:
                    words.pop(0)
            else:
                break
        return words

    # ---- one program

    def _call(self, name: str, words: list[Word], stage: Stage, dialect: str, depth: int,
              piped: bool, upstream: str) -> None:
        arguments = words[1:]
        if name in ("cd", "chdir", "pushd", "set-location", "sl", "push-location"):
            self._change_directory(arguments)
        elif name in ("popd", "pop-location"):
            self.base = None
        elif dialect == "powershell" and name in CMDLETS:
            self._cmdlet(CMDLETS[name], arguments, name, piped, upstream)
        elif name == "findstr":
            self._findstr(arguments, piped)
        elif name in READERS:
            self._reader(name, READERS[name], arguments, piped)
        elif name == "git":
            self._git(arguments)
        elif name == "xargs":
            self._delegated(_after_options(arguments, "nIPLdsEa"), "xargs passes the file names")
        elif name in ("find", "fd"):
            marks = ("-exec", "-execdir", "-ok", "-x", "--exec")
            for position, word in enumerate(arguments):
                if word.text in marks:
                    self._delegated(arguments[position + 1:], "a file search passes the file names")
        elif name == "eval":
            self.run(" ".join(word.text for word in arguments), dialect, depth + 1)
        elif name == "cmd":
            rest = [w.text for w in arguments if not re.fullmatch(r"//?[A-Za-z]", w.text)]
            self.run(" ".join(rest), "powershell", depth + 1)
        elif name in _SCRIPT_RUNNERS:
            self._interpreter(name, arguments, stage, piped, depth)
        elif re.search(r"\.(?:sh|bash|py|ps1|bat|cmd|js|rb|pl)$", name) \
                or words[0].text.startswith(("./", ".\\")):
            self.found.gap("a script ran and may have read files")

    def _change_directory(self, arguments: list[Word]) -> None:
        targets = [w for w in arguments if not (w.text.startswith("-") and len(w.text) > 1)]
        target = targets[0] if targets else None
        if target is None or target.dynamic or target.glob or target.text == "-":
            self.base = None
        elif self.base is not None or _is_absolute(target.text):
            self.base = str(Path(self.base or ".") / _native(self._separated(target).text))

    def _delegated(self, words: list[Word], reason: str) -> None:
        """A program that another program starts with file names of its own."""
        name = _program(words[0]) if words else ""
        if name in READERS or name in CMDLETS or name == "findstr" or name in _SCRIPT_RUNNERS:
            quiet = READERS.get(name, _PLAIN).quiet
            if not _parse_arguments(words[1:], READERS.get(name, _PLAIN), name).flags & quiet:
                self.found.gap(reason)

    def _reader(self, name: str, spec: Spec, arguments: list[Word], piped: bool) -> None:
        given = _parse_arguments(arguments, spec, name)
        if given.flags & spec.quiet:
            return
        operands = given.operands
        if spec.program and not given.flags & spec.program_options:
            operands = operands[1:]
        if name in ("awk", "gawk", "mawk", "nawk"):
            operands = [w for w in operands if not re.match(r"[A-Za-z_]\w*=", w.text)]
        recursive = spec.always_recursive or bool(given.flags & spec.recursive)
        if not operands and recursive and not (piped and spec.always_recursive):
            self.found.gap("a search went through a folder")
        for word in operands:
            self._read(word, recursive)

    def _cmdlet(self, cmdlet: Cmdlet, arguments: list[Word], name: str, piped: bool,
                upstream: str) -> None:
        paths, shows_content = _cmdlet_paths(arguments, cmdlet)
        if not shows_content:
            return
        if not paths and piped and (cmdlet is not _SELECT_STRING or upstream in _LISTERS):
            self.found.gap("the file names came through a pipe")
        for word in paths:
            self._read(self._separated(word))

    def _findstr(self, arguments: list[Word], piped: bool) -> None:
        options = [w.text.lower().replace("//", "/") for w in arguments if w.text.startswith("/")]
        if "/m" in options:
            return
        operands = [w for w in arguments if not w.text.startswith("/")]
        if not any(option.startswith(("/c:", "/g:")) for option in options):
            operands = operands[1:]
        if "/s" in options:
            self.found.gap("a search went through a folder")
            return
        for word in operands:
            self._read(self._separated(Word(word.text, word.dynamic, "*" in word.text or "?" in word.text)))

    def _git(self, arguments: list[Word]) -> None:
        texts = [word.text for word in arguments]
        while texts and texts[0].startswith("-"):
            texts = texts[2:] if texts[0] in ("-C", "-c") else texts[1:]
        command = texts[0] if texts else ""
        shows = command in _GIT_CONTENT or (command == "log" and {"-p", "--patch"} & set(texts))
        if shows and not _GIT_SUMMARY & set(texts[1:]):
            self.found.gap("git showed file contents")

    def _interpreter(self, name: str, arguments: list[Word], stage: Stage, piped: bool,
                     depth: int) -> None:
        texts = [word.text for word in arguments]
        is_shell = name in ("bash", "sh", "zsh", "dash", "ksh")
        if name in ("powershell", "pwsh"):
            self._nested_powershell(texts, depth)
            return
        if name.startswith("py") and "-m" in texts:
            following = arguments[texts.index("-m") + 1:]
            if following and following[0].text == "json.tool":
                for word in _parse_arguments(following[1:], _PLAIN, name).operands[:1]:
                    self._read(word)
            return
        inline_option = r"-[a-zA-Z]*c" if is_shell or name.startswith("py") \
            else r"-[a-zA-Z]*e|-p|--eval|--print"
        inline = next((i for i, text in enumerate(texts) if re.fullmatch(inline_option, text)), None)
        if name == "perl" and inline is not None:
            in_place = any(re.match(r"-[a-z]*i", text) for text in texts[:inline + 1])
            for word in [] if in_place else arguments[inline + 2:]:
                self._read(word)
            return
        code = texts[inline + 1] if inline is not None and inline + 1 < len(texts) else None
        if code is None and stage.script is not None and all(t.startswith("-") for t in texts):
            code = stage.script
        if code is not None and is_shell:
            before = self.base
            self.run(code, "bash", depth + 1)
            self.base = before
        elif code is not None and name.startswith("py"):
            paths, others = _python_reads(code)
            for path in paths:
                self._read(Word(path))
            if others:
                self.found.gap("inline code opened files")
        elif code is not None:
            if re.search(r"readFile|createReadStream|File\.|IO\.|file_get_contents|fopen", code):
                self.found.gap("inline code opened files")
        elif any(not text.startswith("-") for text in texts) and name not in ("source", "."):
            self.found.gap("a script ran and may have read files")
        elif piped and "-" not in name and not any(t in ("--version", "-V", "-v") for t in texts):
            self.found.gap("a script ran and may have read files")

    def _nested_powershell(self, texts: list[str], depth: int) -> None:
        for position, text in enumerate(texts):
            option = text.lower()
            if re.fullmatch(r"[-/]e(?:c|n\w*)?", option):
                self.found.gap("the command was encoded")
                return
            if re.fullmatch(r"[-/]f(?:i\w*)?", option):
                self.found.gap("a script ran and may have read files")
                return
            if re.fullmatch(r"[-/]c(?:o\w*)?", option):
                self.run(" ".join(texts[position + 1:]), "powershell", depth + 1)
                return
        values = [t for t in texts if not t.startswith("-")]
        if values:
            self.run(" ".join(values), "powershell", depth + 1)

    # ---- one path

    def _separated(self, word: Word) -> Word:
        """PowerShell takes a backslash as a separator on every system; bash and programs do not."""
        if self.dialect != "powershell" or os.name == "nt":
            return word
        return replace(word, text=word.text.replace("\\", "/"))

    def _read(self, word: Word, recursive: bool = False) -> None:
        text = word.text
        if text.lower() in ("", "-", "/dev/null", "/dev/stdin", "nul", "$null") and not (
                word.dynamic and not text):
            return
        if word.dynamic:
            self.found.gap("a file name was built from a variable or another command")
        elif word.glob:
            self.found.gap("files were named by a wildcard")
        elif self.base is None and not _is_absolute(text):
            self.found.gap("the working folder of the command is not known")
        else:
            self.found.reads.append((self.base, text, recursive))


def _program(word: Word) -> str:
    """The program's name without folder and '.exe', in lower case."""
    name = re.split(r"[/\\]", word.text)[-1].lower() if word.text not in (".", "..") else word.text
    return name.removesuffix(".exe")


def _after_options(words: list[Word], with_value: str) -> list[Word]:
    """The words after leading options; ``with_value`` lists letters whose value is separate."""
    position = 0
    while position < len(words) and words[position].text.startswith("-"):
        text = words[position].text
        position += 2 if len(text) == 2 and text[1] in with_value else 1
    return words[position:]


# --------------------------------------------------------------------------- paths on disk

def _native(text: str) -> str:
    """A path as this system writes it: Git Bash drive paths and '~' are translated."""
    if os.name == "nt":
        text = re.sub(r"^/(?:cygdrive/)?([A-Za-z])(?=/|$)", r"\1:", text)
        text = re.sub(r"^([A-Za-z]:)$", r"\1/", text)
    return os.path.expanduser(text) if re.match(r"~(?:[/\\]|$)", text) else text


def _is_absolute(text: str) -> bool:
    return Path(_native(text)).is_absolute() or text.startswith(("/", "~"))


def _is_network(text: str) -> bool:
    return text.replace("\\", "/").startswith("//")


@dataclass(frozen=True)
class ShellReads:
    """Files a command read, as absolute paths, and why other reads could not be named."""

    paths: tuple[str, ...] = ()
    unresolved: tuple[str, ...] = ()


def _settle(found: Found, cwd: str) -> ShellReads:
    """Check each path on disk. The hook runs after the command, so a file should exist."""
    paths: list[str] = []
    for base, text, recursive in found.reads:
        if _is_network(text):
            found.gap("a file is on a network path")
            continue
        # After "cd docs && cat a.md" the reported working folder may already be docs.
        candidates = [Path(folder) / _native(text) for folder in dict.fromkeys((base or cwd, cwd))]
        try:
            file = next((c for c in candidates if c.is_file()), None)
            is_folder = file is None and any(c.is_dir() for c in candidates)
        except (OSError, ValueError):
            file, is_folder = None, False
        if file is not None:
            paths.append(os.path.normpath(str(file)))
        elif is_folder and recursive:
            found.gap("a search went through a folder")
        elif not is_folder:
            found.gap("a named file was not found")
    return ShellReads(tuple(dict.fromkeys(paths)), tuple(found.unresolved))


_READING_WORD = re.compile(
    r"\b(?:cat|type|head|tail|less|more|sed|awk|grep|rg|findstr|gc|get-content|select-string|sls|"
    r"open|encodedcommand)\b", re.I)


def shell_reads(command: str, cwd: str, dialect: str = "bash") -> ShellReads:
    """The files a completed command read and showed. ``dialect`` is 'bash' or 'powershell'.

    Reads whose output went to a file, or was only counted, are left out.
    """
    found = Found()
    cwd = _native(cwd or ".")
    if len(command) > MAX_COMMAND_CHARS:
        found.gap("the command is too long to interpret")
        return ShellReads((), tuple(found.unresolved))
    try:
        _Analysis(cwd, found).run(command, dialect)
    except (_Unbalanced, RecursionError):
        if _READING_WORD.search(command):
            found.gap("the command could not be interpreted")
    return _settle(found, cwd)


# --------------------------------------------------------------------------- exposure from the trace

#: Tools whose answers name files or judge them without showing their text.
_NO_CONTENT_TOOLS = _set("Glob kb_status kb_check kb_note kb_versions kb_facts status check versions facts")


@dataclass
class Exposure:
    """One scanned file that reached the agent in a session."""

    root_id: int
    root: str
    path: str
    surfaces: list[str] = field(default_factory=list)
    first_at: str = ""
    scan_ids: set[int] = field(default_factory=set)
    #: The file's verdict as the hook last served it, or None when none was served.
    served_verdict: str | None = None
    #: True when a note with that verdict was attached to a read.
    noted: bool = False


@dataclass
class SessionExposure:
    """Everything the trace says about one session, matched to the latest scan."""

    shown: dict[tuple[int, str], Exposure] = field(default_factory=dict)
    named_only: dict[tuple[int, str], Exposure] = field(default_factory=dict)
    not_in_scan: list[str] = field(default_factory=list)
    ambiguous: list[str] = field(default_factory=list)
    unresolved_shell_reads: int = 0
    searches_without_paths: int = 0
    rows: int = 0


def _locate(conn: sqlite3.Connection, path: str, passages: list[str]) -> tuple[int, str] | str:
    """The latest scan's entry for a traced path, or 'not_in_scan' or 'ambiguous'."""
    from kblayer import scan

    absolute = Path(path).is_absolute()
    if absolute:
        place = scan.resolve_path(conn, path)
        known = place is not None and scan.current_item(conn, *place) is not None
        return place if known else "not_in_scan"
    rows = conn.execute(
        "SELECT root_id, path, sha256 FROM item WHERE scan_id = ? AND path = ?",
        (store.latest_scan_id(conn), path),
    ).fetchall()
    if len(rows) > 1:
        # The same relative path in several roots: the passages served tell them apart.
        rows = [row for row in rows if _holds_any(conn, row["sha256"], passages)] or rows
    if len(rows) == 1:
        return rows[0]["root_id"], rows[0]["path"]
    return "ambiguous" if rows else "not_in_scan"


def _holds_any(conn: sqlite3.Connection, sha256: str | None, passages: list[str]) -> bool:
    held = {row[0] for row in conn.execute(
        "SELECT p.body_hash FROM passage p JOIN doc_text d USING (doc_text_id) WHERE d.sha256 = ?",
        (sha256,))}
    return bool(held.intersection(passages))


def exposures(conn: sqlite3.Connection, trace_conn: sqlite3.Connection,
              session_id: str) -> SessionExposure:
    """Read a session's trace and match its paths to the latest scan."""
    result = SessionExposure()
    labels = {row["root_id"]: row["label"] for row in conn.execute("SELECT * FROM root")}
    located: dict[str, tuple[int, str] | str] = {}
    rows = trace_conn.execute("SELECT * FROM trace WHERE session_id = ? ORDER BY seq", (session_id,))
    for row in rows:
        result.rows += 1
        if row["outcome"] == UNRESOLVED:
            result.unresolved_shell_reads += 1
            continue
        paths, passages = json.loads(row["paths_json"]), json.loads(row["passages_json"])
        names_only = row["outcome"] == NAMES_ONLY or row["tool"] in _NO_CONTENT_TOOLS
        if row["tool"] == "Grep" and not paths and not names_only:
            result.searches_without_paths += 1
        for path in paths:
            if path not in located or located[path] == "ambiguous":
                located[path] = _locate(conn, path, passages)
            place = located[path]
            if isinstance(place, str):
                missing = result.ambiguous if place == "ambiguous" else result.not_in_scan
                if path not in missing and not names_only:
                    missing.append(path)
                continue
            group = result.named_only if names_only else result.shown
            entry = group.setdefault(
                place, Exposure(place[0], labels.get(place[0], ""), place[1], first_at=row["ts"]))
            _add_row(entry, row, single=len(paths) == 1)
    for place in result.shown:
        result.named_only.pop(place, None)
    return result


def _add_row(entry: Exposure, row: sqlite3.Row, single: bool) -> None:
    surface = f"{row['surface']}:{row['tool']}"
    if surface not in entry.surfaces:
        entry.surfaces.append(surface)
    if row["scan_id"] is not None:
        entry.scan_ids.add(row["scan_id"])
    verdicts = json.loads(row["verdicts_json"])
    if single and row["surface"] == "hook" and len(verdicts) == 1:
        entry.served_verdict = verdicts[0]
        entry.noted = entry.noted or row["bytes_served"] > 0


# --------------------------------------------------------------------------- the receipt

RECEIPT_LIMITS = (
    "This receipt says what reached the agent, not what it understood or used. A file counts as "
    "exposed when any part of it was shown. Exposure to subagents counts, because they share the "
    "session. Programs the hooks do not know, and files inserted without a tool call, leave no record."
)


def _older_version_shown(conn: sqlite3.Connection, entry: Exposure, scan_id: int) -> bool:
    """True when the scans in force at every exposure held other bytes than the latest scan."""
    if not entry.scan_ids or scan_id in entry.scan_ids:
        return False
    marks = ", ".join("?" for _ in entry.scan_ids)
    then = {row[0] for row in conn.execute(
        f"SELECT sha256 FROM item WHERE root_id = ? AND path = ? AND scan_id IN ({marks})",
        (entry.root_id, entry.path, *entry.scan_ids))}
    now = conn.execute("SELECT sha256 FROM item WHERE root_id = ? AND path = ? AND scan_id = ?",
                       (entry.root_id, entry.path, scan_id)).fetchone()
    return now is not None and now[0] not in then


def _matching_items(conn: sqlite3.Connection, scan_id: int,
                    expect: Iterable[str]) -> tuple[list[sqlite3.Row], list[str]]:
    """Entries of the scan that match a glob, and the globs that match nothing.

    A glob applies to the root-relative path, or to that path with the root's label in front.
    """
    from kblayer import verdicts

    items = conn.execute(
        "SELECT i.*, r.label FROM item i JOIN root r USING (root_id) WHERE i.scan_id = ? "
        "ORDER BY r.label, i.path", (scan_id,)).fetchall()
    matched, without_match = {}, []
    for pattern in expect:
        hits = [item for item in items
                if verdicts.matches_glob(item["path"], pattern)
                or verdicts.matches_glob(f"{item['label']}/{item['path']}", pattern)]
        if not hits:
            without_match.append(pattern)
        matched.update({(item["root_id"], item["path"]): item for item in hits})
    return [matched[key] for key in sorted(matched)], without_match


def receipt(conn: sqlite3.Connection, trace_conn: sqlite3.Connection, session_id: str,
            expect: list[str]) -> dict:
    """The processing coverage receipt for delegated reading in one session."""
    from kblayer import readings, trace

    scan_id = store.latest_scan_id(conn)
    if scan_id is None:
        raise ValueError("no finished scan exists; run 'scan' first")
    if not expect:
        raise ValueError("name at least one glob of files the agent was expected to read")
    seen = exposures(conn, trace_conn, session_id)
    items, without_match = _matching_items(conn, scan_id, expect)

    exposed, named_only, not_exposed, not_captured = [], [], [], []
    for item in items:
        key = (item["root_id"], item["path"])
        entry = {"root": item["label"], "path": item["path"]}
        if item["state"] != "captured":
            not_captured.append({**entry, "state": item["state"], "reason": item["reason"]})
        if key in seen.shown:
            shown = seen.shown[key]
            exposed.append({**entry, "surfaces": shown.surfaces, "first_at": shown.first_at,
                            "older_version_shown": _older_version_shown(conn, shown, scan_id)})
        elif item["state"] == "captured":
            named = seen.named_only.get(key)
            if named:
                named_only.append({**entry, "surfaces": named.surfaces})
            else:
                not_exposed.append(entry)

    summary = trace.summarize(trace_conn, session_id)
    captured = sum(item["state"] == "captured" for item in items)
    shown_captured = captured - len(named_only) - len(not_exposed)
    return {
        "title": "Processing coverage receipt",
        "session_id": session_id,
        "scan_id": scan_id,
        "expected": list(expect),
        "globs_without_match": without_match,
        "message": _receipt_message(shown_captured, captured, seen),
        "captured_files_matched": captured,
        "exposed": exposed,
        "named_only": named_only,
        "not_exposed": not_exposed,
        "matched_but_not_captured": not_captured,
        "uncertain": {
            "unresolved_shell_reads": seen.unresolved_shell_reads,
            "searches_without_file_names": seen.searches_without_paths,
            "paths_in_several_roots": seen.ambiguous,
        },
        "trace_rows": seen.rows,
        "coverage_level": summary["coverage_level"],
        "not_recorded": summary["not_recorded"],
        "limits": RECEIPT_LIMITS,
        **({"assisted_reading": said} if (said := readings.sentence(conn)) else {}),
    }


def _receipt_message(shown: int, captured: int, seen: SessionExposure) -> str:
    if not seen.rows:
        return ("Nothing was recorded for this session, so nothing can be said about what the "
                "agent was shown.")
    text = f"{shown} of {captured} expected files were exposed to the agent."
    gaps = seen.unresolved_shell_reads + seen.searches_without_paths + len(seen.ambiguous)
    if gaps:
        what = "read or search" if gaps == 1 else "reads or searches"
        text += (f" {gaps} {what} could not be matched to a file, so a file listed as not exposed "
                 "may still have been shown.")
    return text
