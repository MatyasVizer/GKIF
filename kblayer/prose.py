"""What the words of a file say: who must not call whom, and which error codes it writes.

Fixed rules over the captured text, applied when a question asks. Nothing here is stored or
compared, so it cannot create a finding. Every regular expression has bounded gaps or
repeats over separators that it cannot split in two ways, so none takes super-linear time.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass

from kblayer import records

#: Longest piece of text that is read as one sentence.
MAX_UNIT_CHARS = 2_000
_COMMENT = re.compile(r"\s*(?:#|//|--|;|/\*|\*|<!--)\s?")
_HEADING = re.compile(r"\s{0,3}(#{1,6})\s+(.*)")
_ITEM = re.compile(r"\s*(?:[-*+]|\d{1,3}[.)])\s+")


@dataclass(frozen=True)
class Unit:
    """A paragraph, list item, table row, comment or line, with the lines it came from."""

    text: str
    starts: tuple[tuple[int, int], ...]     # (offset in ``text``, line number)
    heading: str                            # the headings above, lower case
    shape: str                              # "text", "item", "row", "head" (of a table) or "line"
    header: tuple[str, ...] = ()            # the head of the table of a row, lower case

    def line_of(self, offset: int) -> int:
        return next(line for start, line in reversed(self.starts) if start <= offset)


def _cells(line: str) -> tuple[str, ...]:
    return tuple(cell.strip() for cell in line.strip().strip("|").split("|"))


def units(lines: list[str], is_doc: bool) -> Iterator[Unit]:
    """The pieces of a file that are read one by one.

    In a page, the lines of a paragraph are joined; in another file, the lines of a comment are.
    """
    headings: list[tuple[int, str]] = []
    open_text: list[tuple[str, int]] = []
    header: tuple[str, ...] = ()
    shape = "text"

    def flush() -> Iterator[Unit]:
        if open_text:
            starts, at = [], 0
            for text, number in open_text:
                starts.append((at, number))
                at += len(text) + 1
            joined = " ".join(text for text, _ in open_text)
            yield Unit(joined, tuple(starts), " > ".join(title for _, title in headings), shape)
            open_text.clear()

    for number, raw in enumerate(lines, start=1):
        line = raw.strip()
        if is_doc:
            heading = _HEADING.match(raw)
            if heading:
                yield from flush()
                level = len(heading[1])
                headings[:] = [(n, title) for n, title in headings if n < level] + [(level, heading[2].strip().lower())]
                header = ()
            elif line.startswith("|"):
                yield from flush()
                if re.fullmatch(r"[|:\- ]+", line):
                    continue
                cells = _cells(line)
                first = not header
                if first:
                    header = tuple(cell.lower() for cell in cells)
                yield Unit(line, ((0, number),), " > ".join(t for _, t in headings), "head" if first else "row", header)
            else:
                header = ()
                item = _ITEM.match(raw)
                if item or not line:
                    yield from flush()
                if not line:
                    continue
                if item:
                    shape, line = "item", raw[item.end():].strip()
                elif not open_text:
                    shape = "text"
                if sum(len(text) for text, _ in open_text) > MAX_UNIT_CHARS:
                    yield from flush()
                open_text.append((line, number))
        else:
            comment = _COMMENT.match(raw)
            if comment:
                if sum(len(text) for text, _ in open_text) > MAX_UNIT_CHARS:
                    yield from flush()
                shape = "text"
                open_text.append((raw[comment.end():].strip(), number))
                continue
            yield from flush()
            if line:
                yield Unit(line[:MAX_UNIT_CHARS], ((0, number),), "", "line")
    yield from flush()


# --------------------------------------------------------------------------- who must not call whom

_N = r"§\d+§"
_L = rf"{_N}(?:(?:, and |, or |, | and | or | nor ){_N})*"
_NEG = (r"(?:(?:must|may|shall|should|can|will) ?(?:not|never)|mustn['’]t|shan['’]t|shouldn['’]t|cannot|can['’]t|never"
        r"|(?:is|are) (?:strictly )?(?:not (?:allowed|permitted|supposed) to|(?:forbidden|barred|prohibited|banned|disallowed)"
        r" (?:to|from))|do not|don['’]t)")
_VERB = (r"(?:call(?:s|ing)?(?: out to| into)?|invok(?:e|es|ing)|contact(?:s|ing)?|reach(?:es|ing)?(?: out to)?"
         r"|talk(?:s|ing)? to|connect(?:s|ing)? to|access(?:es|ing)?|depend(?:s|ing)? (?:up)?on|quer(?:y|ies|ying)"
         r"|send(?:s|ing)? (?:[\w-]+ ){0,2}?to)")
_FILL = r"(?: (?:directly|ever|itself|the|any|service|app))*"
_DIRECT = tuple(re.compile(pattern) for pattern in (
    rf"(?:(?P<c>{_L})(?: service| app)?(?: itself)? )?(?<![\w-]){_NEG}(?: [a-z]+ly)? {_VERB}{_FILL} (?P<e>{_L})",
    rf"(?P<e>{_L})(?: service| app)? (?:must|may|shall|should|can) ?(?:not|never) be (?:directly )?"
    rf"(?:called|invoked|contacted|reached|accessed|queried|used)(?: directly)? (?:by|from){_FILL} (?P<c>{_L})",
    rf"(?P<e>{_L})(?: service| app)? (?:is|are|stays?|remains?) (?:strictly )?"
    rf"(?:off[ -]limits|forbidden|not allowed|banned|prohibited) (?:to|for|from){_FILL} (?P<c>{_L})",
    rf"no (?:direct )?(?:calls?|requests?|traffic|access|connections?)(?: (?:are|is) (?:allowed|permitted))?"
    rf" from{_FILL} (?P<c>{_L}) (?:to|into){_FILL} (?P<e>{_L})",
    rf"no (?:direct )?(?:calls?|requests?|traffic|access|connections?) (?:to|into){_FILL} (?P<e>{_L}) from{_FILL} (?P<c>{_L})",
    rf"keep (?P<c>{_L}) (?:well )?away from{_FILL} (?P<e>{_L})",
    rf"(?P<c>{_L}) (?:is|are) (?:barred|banned|blocked) from{_FILL} (?P<e>{_L})",
))
_THROUGH = re.compile(
    rf"(?P<c>{_N}) (?:must|has to|have to|should|may only|can only) (?:only )?(?:go|route|pass) (?:only )?(?:through|via)"
    rf"{_FILL} (?P<z>{_N})(?: (?:to (?:reach|call|get to|talk to)|instead of(?: calling)?){_FILL} (?P<e>{_N}))?")
_VIA = re.compile(
    rf"(?P<c>{_N}) (?:(?:must|may|should) (?:only )?)?(?:calls?|reach(?:es)?|talks? to) (?P<e>{_N}) only (?:through|via)"
    rf"{_FILL} (?P<z>{_N})")
_CONDITION = re.compile(r"(?<![\w-])(?:during|unless|when|whenever|except|while|if|after|before|until|outside)(?![\w-])")
_LIFTED = re.compile(r"no longer|not (?:forbidden|barred|banned|prohibited)")
#: A heading, label or head of a table under which names are barred.
_FORBIDS = re.compile(r"forbidden|not allowed|(?:must|may) (?:not|never)|never call|off[ -]limits|banned|prohibited|denied|do not call")
_CALLERS = re.compile(r"(?:forbidden|barred|banned) (?:callers?|consumers?|clients?)|(?:must|may) not be called by"
                      r"|not (?:allowed|permitted) to call (?:this|it|us)|who must not call")
_CALLEES = re.compile(r"(?:must|may) (?:not|never) call|never calls?|do not call|forbidden (?:calls|dependencies|services)"
                      r"|not allowed to call|off[ -]limits")
CONDITION_DOUBT = "only under a condition, which the line states"


@dataclass(frozen=True)
class Ban:
    """``caller`` must not call ``callee``."""

    caller: int
    callee: int
    line: int
    doubt: str = ""


def prohibitions(lines: list[str], is_doc: bool, find: Callable[[str], list], subject: int | None) -> Iterator[Ban]:
    """What the words of a file forbid.

    ``find`` gives the service names in a text (``conformance._Names.find``). ``subject`` is the
    service that the file is about, for "never call X" and for lists under a heading.
    """
    for unit in units(lines, is_doc):
        if unit.shape in ("row", "head"):
            if unit.shape == "row":
                yield from _in_row(unit, find, subject)
            continue
        plain = re.sub(r"[`*\[\]_\"]", " ", unit.text)
        names = find(plain)
        if not names and subject is None:
            continue
        for start, sentence, services in _sentences(plain, names):
            yield from _in_sentence(unit, start, sentence, services, subject)
        if names and unit.shape in ("item", "text", "line"):
            yield from _in_list(unit, plain, names, subject)


def _sentences(plain: str, names: list) -> Iterator[tuple[int, str, list[int]]]:
    """(offset, lower-case sentence with "§0§" for each name, the services of the names)."""
    offset = 0
    for piece in re.split(r"(?<=[.!?;]) +", plain):
        start = plain.index(piece, offset)
        offset = start + len(piece)
        services: list[int] = []
        parts, at = [], start
        for name in names:
            if start <= name.start and name.end <= offset:
                parts += [plain[at:name.start], f"§{len(services)}§"]
                services.append(name.service)
                at = name.end
        parts.append(plain[at:offset])
        yield start, " ".join("".join(parts).lower().split()), services


def _in_sentence(unit: Unit, start: int, sentence: str, services: list[int], subject: int | None) -> Iterator[Ban]:
    if _LIFTED.search(sentence):
        return
    line = unit.line_of(start)
    doubt = CONDITION_DOUBT if _CONDITION.search(sentence) else ""

    def named(group: str | None) -> list[int]:
        return [services[int(number)] for number in re.findall(r"§(\d+)§", group or "")]

    for pattern in _DIRECT:
        for match in pattern.finditer(sentence):
            callers = named(match["c"])
            if not callers:
                # "Never call X": the file's own service, when nothing else is the subject.
                before = sentence[:match.start()]
                if subject is None or not re.search(r"(?:^|[:,(\-] ?|(?<![\w-])(?:we|it|this (?:service|app)) )$", before):
                    continue
                callers = [subject]
            for caller in callers:
                for callee in named(match["e"]):
                    if caller != callee:
                        yield Ban(caller, callee, line, doubt)
    for pattern in (_THROUGH, _VIA):
        for match in pattern.finditer(sentence):
            caller, through = named(match["c"])[0], named(match["z"])[0]
            callee = named(match["e"])
            way = "directly: the line names another way"
            if not callee and subject is not None and subject not in (caller, through):
                callee, way = [subject], "directly; read from the page being about the service that is not to be called"
            if callee and callee[0] not in (caller, through):
                yield Ban(caller, callee[0], line, doubt or f"only {way}")


def _in_list(unit: Unit, plain: str, names: list, subject: int | None) -> Iterator[Ban]:
    """"Must not call: a, b", and the items under such a heading."""
    label, colon, _ = plain.partition(":")
    if colon and len(label) < 60 and _FORBIDS.search(label.lower()):
        head, named = label.lower(), [name for name in names if name.start > len(label)]
        own = [name.service for name in names if name.end <= len(label)]
        subject = own[0] if len(own) == 1 else subject
    elif unit.shape == "item":
        head, named = unit.heading.rsplit(" > ", 1)[-1], names
    else:
        return
    if subject is None or not _FORBIDS.search(head):
        return
    towards = _CALLERS.search(head) is not None
    if not towards and not _CALLEES.search(head):
        return
    for name in named:
        if name.service != subject:
            caller, callee = (name.service, subject) if towards else (subject, name.service)
            yield Ban(caller, callee, unit.line_of(name.start))


def _in_row(unit: Unit, find: Callable[[str], list], subject: int | None) -> Iterator[Ban]:
    header = unit.header
    forbidding = _FORBIDS.search(unit.heading) or any(_FORBIDS.search(cell) for cell in header)
    if not forbidding:
        return
    cells = [list(dict.fromkeys(name.service for name in find(cell.replace("`", " ").replace("*", " "))))
             for cell in _cells(unit.text)]
    line = unit.starts[0][1]
    heading = unit.heading.rsplit(" > ", 1)[-1]
    barred = next((at for at, cell in enumerate(header) if _CALLERS.search(cell)), None)
    target = next((at for at, cell in enumerate(header) if at != barred and (
        _CALLEES.search(cell) or _FORBIDS.search(cell) or re.fullmatch(r"to|callee|target|calls?", cell))), None)
    source = next((at for at, cell in enumerate(header) if re.fullmatch(r"from|caller|source|service", cell)), 0)
    pairs: list[tuple[int, int]] = []
    if barred is not None and barred < len(cells):
        own = cells[source] if source != barred and source < len(cells) and cells[source] else [subject]
        pairs = [(caller, callee) for caller in cells[barred] for callee in own]
    elif target is not None and target < len(cells) and source < len(cells):
        pairs = [(caller, callee) for caller in (cells[source] or [subject]) for callee in cells[target]]
    else:
        named = [cell for cell in cells if cell]
        if len(named) >= 2:
            pairs = [(caller, callee) for caller in named[0] for callee in named[1]]
        elif named and subject is not None:
            towards = _CALLERS.search(heading) is not None
            pairs = [(one, subject) if towards else (subject, one) for one in named[0]]
    for caller, callee in pairs:
        if caller is not None and callee is not None and caller != callee:
            yield Ban(caller, callee, line)


_DENY = re.compile(r"ingressDeny|egressDeny|action[\"']?\s*:\s*[\"']?(?:DENY|Deny|deny)")


def denying_policies(path: str, text: str, find: Callable[[str], list]) -> Iterator[Ban]:
    """Network or authorisation policies that deny: who is selected, and from or to whom."""
    if not _DENY.search(text) or records.format_of(path) not in ("yaml", "json"):
        return
    try:
        documents = records.read(path, text)
    except (ValueError, RecursionError):
        return

    def leaves(node, keys: tuple[str, ...]) -> Iterator[tuple[tuple[str, ...], str, int]]:
        if node.kind == "scalar":
            yield keys, node.text, node.line
        for item in node.items:
            yield from leaves(item, keys)
        for key, value in node.entries:
            yield from leaves(value, (*keys, key.text.lower()))

    for document in documents:
        selected: list[int] = []
        sources: list[tuple[int, int]] = []
        targets: list[tuple[int, int]] = []
        whole = list(leaves(document, ()))
        denies_all = any(keys[-1:] == ("action",) and value.lower() == "deny" and len(keys) <= 2 for keys, value, _ in whole)
        for keys, value, line in whole:
            names = [name.service for name in find(value)]
            if not names or "metadata" in keys[:1]:
                continue
            if "ingressdeny" in keys or denies_all and {"from", "source"} & set(keys):
                sources += [(service, line) for service in names]
            elif "egressdeny" in keys or denies_all and {"to", "destination"} & set(keys):
                targets += [(service, line) for service in names]
            elif any("selector" in key for key in keys):
                selected += names
        for own in dict.fromkeys(selected):
            yield from (Ban(caller, own, line) for caller, line in sources if caller != own)
            yield from (Ban(own, callee, line) for callee, line in targets if callee != own)


# --------------------------------------------------------------------------- error codes

_PREFIXED = re.compile(r"(?<![\w-])(?!(?:UTF|SHA|ISO|RFC|AES|MD|CVE|HTTP|ADR|UTC|GMT|TLS|SSL|IPV|ES)-)"
                       r"[A-Z]{2,10}-E?\d{2,6}(?![\w-])")
_NUMBERED = re.compile(r"(?<![\w-])(?!(?:SHA|UTF|ISO|RFC|AES|UTC|MD)\d)[A-Z]{2,6}\d{3,5}(?![\w-])")
_UPPER = re.compile(r"(?<![\w.-])[A-Z][A-Z0-9]{0,30}(?:_[A-Z0-9]{1,30}){1,8}(?![\w-])")
_SNAKE = re.compile(r"(?<![\w.-])[a-z][a-z0-9]{0,30}(?:_[a-z0-9]{1,30}){1,7}(?![\w-])")
_PASCAL = re.compile(r"(?<![\w.-])(?:[A-Z][a-z0-9]{1,20}){2,8}(?![\w-])")
_TELLING = re.compile(r"(?:^|_)(?:e|err|error|errors|fail|failed|failure|timeout|timed|exceeded|unavailable|invalid|denied"
                      r"|rejected|too|not|conflict|expired|missing|unreachable|refused|throttled|limited)(?:_|$)", re.I)
_PASCAL_TELLING = re.compile(r"(?:Error|Exception|TimedOut|Exceeded|Failed|Failure|TooLarge|TooMany[A-Za-z]{0,20}"
                             r"|Unavailable|Rejected|Denied|Invalid|NotFound|Conflict|Expired|Refused)$")
_BUILT_IN = frozenset("BaseException Exception ValueError TypeError KeyError IndexError RuntimeError OSError IOError "
                      "AttributeError ImportError ModuleNotFoundError FileNotFoundError NotImplementedError AssertionError "
                      "StopIteration RuntimeException IllegalArgumentException IllegalStateException NullPointerException "
                      "IOException InterruptedException TypeNotFound RangeError SyntaxError ReferenceError LookupError "
                      "ArithmeticError ZeroDivisionError PermissionError ConnectionError TimeoutError".split())
_NOT_A_CODE = re.compile(r"_(?:LEVEL|URL|URI|PATH|DIR|FILE|HOST|PORT|ENABLED|CODE|CODES|HANDLER|TOPIC|QUEUE|FORMAT|MS"
                         r"|SECONDS|BYTES|KEY)$", re.I)
_CONTEXT = re.compile(r"err|code|exception|fault|raise|throw|\blog|\.(?:warn|warning|fatal|critical|info|panic)\(", re.I)
#: A line that opens a block of which every constant is a code.
_BLOCK = re.compile(r"^\s*(?:export |public |private |internal |static |final )*(?:"
                    r"(?:class|enum|interface|type|object)\s+\w*(?:Error|Fault|Failure|Exception)\w*(?:Code|Kind|Type)?s?\b"
                    r"|(?:const|var|val|let)?\s*\w*(?:[Ee]rror|ERROR|[Ff]ault)\w*(?:[Cc]odes?|CODES?|S)\b\s*[:=]?"
                    r"|[\"']?(?:x-)?error[_-]?codes?[\"']?\s*:)", re.I)
_LITERAL = re.compile(r"\"([^\"\n]{1,80})\"|'([^'\n]{1,80})'|`([^`\n]{1,80})`")


def _codes_in(text: str, in_block: bool) -> list[str]:
    """The words of a line, which is known to be about errors, that are codes."""
    found = [*_PREFIXED.findall(text), *_NUMBERED.findall(text)]
    literal = " ".join(next(filter(None, groups)) for groups in _LITERAL.findall(text))
    named = re.match(r"\s*([A-Z][A-Z0-9_]*)\s*[=:(]\s*[\"'][^\"']*\d", text)    # its value is the code
    for word in _UPPER.findall(text):
        if not (named and word == named[1]) and (in_block or _TELLING.search(word)) and not _NOT_A_CODE.search(word):
            found.append(word)
    bare = re.match(r"\s*(?:- )?([a-z]\w*)\s*[,;:]?\s*$", text) if in_block else None    # an item of a list
    for word in [*_SNAKE.findall(literal), *(_SNAKE.findall(bare[1]) if bare else ())]:
        if (in_block or _TELLING.search(word)) and not _NOT_A_CODE.search(word):
            found.append(word)
    raised = re.findall(r"(?:raise|throw(?: new)?)\s+([A-Z]\w{3,60})", text)
    for word in [*raised, *_PASCAL.findall(literal), *(_PASCAL.findall(text) if in_block else ())]:
        if _PASCAL.fullmatch(word) and _PASCAL_TELLING.search(word) and word not in _BUILT_IN:
            found.append(word)
    return list(dict.fromkeys(found))


def error_codes(lines: list[str], kind: str) -> Iterator[tuple[str, int, str]]:
    """(code, line, the words around it) for a file of the kind "doc", "source" or "code"."""
    if kind == "doc":
        for unit in units(lines, True):
            about = f"{unit.heading} {' '.join(unit.header)}"
            in_block = re.search(r"error|fault|exception|(?<![\w-])codes?(?![\w-])", about) is not None
            if unit.shape == "head" or not (in_block or _CONTEXT.search(unit.text)):
                continue
            text = unit.text
            # In a page, names with underscores or capitals count in backticks, or in a table of codes.
            if unit.shape == "row" and in_block:
                text = " ".join(f"`{cell}`" if " " not in cell else cell for cell in (c.strip("`") for c in _cells(text)))
            for code in _codes_in(text, in_block and unit.shape == "row"):
                yield code, unit.line_of(max(unit.text.find(code), 0)), unit.text
        return
    block_indent = -1
    for number, line in enumerate(lines, start=1):
        stripped = line.strip()
        indent = len(line) - len(line.lstrip())
        if block_indent >= 0 and stripped and indent <= block_indent:
            if stripped[0] in "}])":
                block_indent = -1
                continue
            block_indent = -1
        opens = _BLOCK.match(line) is not None
        in_block = block_indent >= 0 and bool(stripped)
        if opens:
            block_indent = indent
        if not (in_block or opens or _CONTEXT.search(line)):
            continue
        codes = _codes_in(line[:MAX_UNIT_CHARS], in_block)
        if not codes:
            continue
        around = [stripped]
        for other in (number - 2, number):      # the comment above and the message below
            if 0 <= other < len(lines) and (_COMMENT.match(lines[other]) or re.search(r"message|summary|description", lines[other])):
                around.append(lines[other].strip())
        for code in codes:
            yield code, number, " | ".join(around)


#: What an asker may want a code for: words of the question, and words of the code or its line.
SUBJECTS: dict[str, tuple[re.Pattern[str], tuple[str, ...]]] = {name: (re.compile(pattern, re.I), terms) for name, pattern, terms in (
    ("time", r"time[sd]?[ _-]?out|time[ _-]?limit|deadline|too long|how long|gives?[ _-]up|abort|cut[ _-]?off|expired"
             r"|(?:time )?budget|slow|wait",
     ("timeout", "timed", "time", "deadline", "abort", "expired", "budget", "wait", "long", "slow")),
    ("size", r"large|size|body|payload|upload|too big|bytes", ("large", "size", "body", "payload", "upload", "bytes")),
    ("rate", r"rate|throttl|too many|quota|per (?:second|minute|hour)", ("rate", "throttl", "quota", "many")),
    ("retry", r"retr(?:y|ie)|again|attempt|back[ _-]?off", ("retry", "retries", "again", "attempt", "backoff")),
    ("down", r"unavailable|unreachable|(?<![\w-])down(?![\w-])|refused|outage",
     ("unavailable", "unreachable", "down", "refused", "outage")),
    ("auth", r"auth|denied|permission|unauthori|token|credential", ("auth", "denied", "permission", "token")),
    ("missing", r"not[ _-]?found|missing|unknown", ("missing", "found", "unknown")),
    ("invalid", r"invalid|malformed|reject|validat", ("invalid", "malformed", "reject", "valid")),
)}


def subjects_of(text: str) -> list[str]:
    return [name for name, (pattern, _) in SUBJECTS.items() if pattern.search(text)]
