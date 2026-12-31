"""Versions and revisions: which documents are versions of one another, and what changed.

Version or date of a document
    Read from declared metadata only: a version (``v1.2.3``, ``2.30.3``, ``1.28-rc1``) or an ISO
    date in the path; the front matter keys in ``VERSION_KEYS`` and ``DATE_KEYS``; the same keys
    in a *header*, that is ``Key: value`` lines directly under the title that opens a document;
    and the last token of a file name (``guide_go118.md``) under the rules below.
    File modification times are never used.

Families
    1. *Declared by path*: documents of one root whose path is equal once the version or date
       is removed. The last token of a file name counts as the version when the header states
       the same version (``310`` and ``Version: 3.10``), or when it has a digit and there is no
       header. ``310`` alone may be 3.10 or 31.0, so such a family is inferred and unordered.
    2. *Inferred*: documents with an equal front matter ``title`` or ``document`` that also
       have a doc-level ``near_copy`` or ``exact_copy`` link, or share at least half of their
       passages word for word (``pairing`` skips passages found in many files, so a long
       family may have no link). Text about these always says "probable".

Versions or a series
    Release notes, meeting minutes and numbered chapters also differ only by a number, but they
    are separate documents. A family declared by path is a *series* when the median step
    between neighbours keeps less than ``SERIES_SHARE`` of the smaller document's words, in
    passages that are unchanged or edited in place. Words are counted, not passages, because
    release notes repeat many short stock passages. Release notes that repeat most of their
    text are recognised by name: their titles say "release notes" or the like, or the titles
    name the version and the path says "releases". A series is listed, but its members are never compared.

Order
    By version if every member has a numeric one, else by date if every member has one.
    ``10.x`` stands for any 10.something. Versions that are names, versions of different
    products, and different texts with the same version or date leave the family unordered;
    its ``note`` says why. Unordered versions are neither stale nor contested. The one
    exception is two different texts that claim the same version or date.

Alignment of two members
    Equal passages are matched with ``difflib.SequenceMatcher`` over the body hashes. Of the
    rest, passages with equal words are matched first (moved text, or changed markup, case or
    punctuation), then near copies (``NEAR_COPY`` or more, best first) that
    stand between the same unchanged neighbours. Elsewhere likeness proves nothing: "option a"
    removed here and "option b" added there are often worded alike.
    What is left was removed or added; a passage that was rewritten beyond recognition,
    or moved and edited, therefore counts as removed plus added.

Complexity
    For a family with M members of P passages, of which C differ between neighbours: M sequence
    matches (about linear for mostly distinct passages) and at most M x C x ``MAX_CANDIDATES``
    text comparisons. Passages are never compared all against all beyond ``SMALL_BLOCK``
    pairs per step.
"""

from __future__ import annotations

import re
import sqlite3
import statistics
from bisect import bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace
from datetime import date as calendar_date, datetime, timezone
from difflib import SequenceMatcher
from functools import lru_cache
from typing import Iterable

from kblayer import store

DETECTOR = "revisions"
SPAN_DETECTOR = "revisions.span"
#: ``build`` stores the id of the scan it processed under this meta key.
#: Its number changes with the tables, so that tables of an older build are not read.
SCAN_KEY = "revisions_2_scan_id"

VERSION_KEYS = ("version", "release", "revision")
DATE_KEYS = ("last_modified", "updated", "date", "revision")
TITLE_KEYS = ("title", "document")

#: Share of common words (2 x common / all) from which two passages are the same passage, edited.
#: A one-word change in a three-word passage scores 0.67. In 150 passages of this repository's
#: notes, each compared with 600 others, the closest unrelated one reached 0.6 twice.
NEAR_COPY = 0.6
#: Share of kept words below which neighbours are separate documents of a series. In a corpus
#: of 50 families, 9 of 10 sets of release notes kept 0 to 0.49, and all documentation 0.79 or more.
SERIES_SHARE = 0.5
#: Without a known order and a common title a pair must be closer, because nothing else says it is one text.
CONTESTED_COPY = 0.8
#: Most differing places for a pair without a known order.
MAX_CONTESTED_SPANS = 3
MAX_CONTESTED_SPAN_WORDS = 8
MIN_CONTESTED_WORDS = 8
#: Documents that state the same title need no more proof that they are about one thing.
MIN_SAME_TITLE_WORDS = 3
#: Larger groups of documents with one title are compared through the ``link`` table only.
MAX_SAME_TITLE_DOCUMENTS = 30
#: Shorter passages ("Example:") are not reported when they disappear.
MIN_REMOVED_WORDS = 5

#: Candidates compared word by word per passage, and the pair count below which all are.
MAX_CANDIDATES = 8
SMALL_BLOCK = 400
#: A word held by more changed passages than this does not help to find a counterpart.
MAX_WORD_POSTINGS = 60
#: A same-title group larger than this is linked through the ``link`` table only.
MAX_TITLE_GROUP = 200

MAX_STORED_SPANS = 10
#: Places of one text that are looked at when two texts are contested.
MAX_PLACES = 20
MAX_SPAN_CHARS = 200
MAX_LISTED_UNREADABLE = 200

SKIPPED_KINDS = ("blank", "frontmatter")
PLACEHOLDER = "{version}"


class NotResolved(ValueError):
    """A document or version that could not be resolved. The message is safe to show."""


# --------------------------------------------------------------------------- versions and dates

_PRE = r"(?:[-._]?(?:(?:alpha|beta|preview|pre|dev|snapshot|nightly)(?:[-._]?\d+)*|(?:rc|a|b|post)[-._]?\d+))?"
_VERSION = re.compile(
    rf"(?:v|(?P<product>[a-z]{{2,12}})[-_]?)?(?P<numbers>\d{{1,5}}(?:\.\d{{1,5}}){{0,3}})"
    rf"(?P<wildcard>\.x)?(?P<pre>{_PRE})", re.IGNORECASE)
#: A version that is a name, and words that say a state instead.
_VERSION_NAME = re.compile(r"[A-Za-z][\w.+-]{1,39}")
_STATE_WORDS = frozenset(
    "draft final latest stable current unreleased unknown none null tbd true false yes no".split())
_PATH_VERSION = re.compile(
    rf"(?<![A-Za-z0-9.])(?:v\d{{1,2}}|v?\d{{1,4}}(?:(?:\.\d{{1,5}}){{1,3}}(?:\.x)?|\.x)){_PRE}"
    r"(?![A-Za-z0-9]|\.\d)", re.IGNORECASE
)
_PATH_DATE = re.compile(r"(?<![A-Za-z0-9.])\d{4}-\d{2}(?:-\d{2})?(?![A-Za-z0-9]|-\d)")
_EXTENSION = re.compile(r"\.(?:md|markdown|txt|rst)$", re.IGNORECASE)
_STAGES = {"dev": 0, "snapshot": 0, "nightly": 0, "alpha": 1, "a": 1, "beta": 2, "b": 2,
           "pre": 3, "preview": 3, "rc": 4, "post": 6}
_RELEASED = 5


@lru_cache(maxsize=20_000)
def parse_version(text: str) -> tuple | None:
    """Sort key of a numeric version, or None: ``(numbers, stage, pre-release, is_wildcard)``.

    '1.2' equals '1.2.0' and 'v1.2'; a product name in front ('go1.21') is ignored; pre-releases
    come before releases; the numbers of '1.20.x' are those that are fixed.
    """
    match = _VERSION.fullmatch(text.strip())
    if match is None or (match["product"] or "").lower() in _STAGES:
        return None
    numbers = [int(part) for part in match["numbers"].split(".")]
    while len(numbers) > 1 and numbers[-1] == 0 and not match["wildcard"]:
        numbers.pop()
    word = re.search(r"[a-z]+", match["pre"].lower())
    stage = _STAGES[word[0]] if word else _RELEASED
    pre = tuple(int(n) for n in re.findall(r"\d+", match["pre"]))
    return tuple(numbers), stage, pre, bool(match["wildcard"])


def _product_of(text: str) -> str:
    """The product name in front of a version: 'go' for 'go1.21'."""
    match = _VERSION.fullmatch(text.strip())
    return (match["product"] or "").lower() if match else ""


def _covers(wildcard: tuple, other: tuple) -> bool:
    """True when '10.x' may stand for the other version."""
    if not wildcard[3]:
        return False
    fixed = wildcard[0]
    padded = other[0] + (0,) * (len(fixed) - len(other[0]))
    return padded[:len(fixed)] == fixed


def _is_version_label(text: str) -> bool:
    """True for a numeric version or a single name such as 'humble'."""
    return parse_version(text) is not None or (
        _VERSION_NAME.fullmatch(text) is not None and text.lower() not in _STATE_WORDS)


def _compact(label: str) -> str:
    """A version without separators, 'v' or product name, as file names often write it."""
    text = label.strip().lower()
    product = _product_of(text)
    text = text[len(product):] if product else re.sub(r"^v(?=\d)", "", text)
    return re.sub(r"[^a-z0-9]", "", text)


def parse_date(text: str) -> str | None:
    """An ISO date, month or time in a sortable form (times in UTC), or None."""
    value = text.strip()
    match = re.fullmatch(r"(\d{4})-(\d{2})(?:-(\d{2}))?", value)
    if match:
        try:
            calendar_date(int(match[1]), int(match[2]), int(match[3] or 1))
        except ValueError:
            return None
        return value
    if not re.match(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}", value):
        return None
    try:
        moment = datetime.fromisoformat(value)
        if moment.tzinfo is not None:
            moment = moment.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return None
    return moment.strftime("%Y-%m-%dT%H:%M:%S")


@dataclass(frozen=True)
class _PathMark:
    """A version or date in a path, and the path without it."""

    kind: str            # 'version' or 'date'
    text: str
    key: str             # the path with the mark replaced by the placeholder
    source: str = "path"     # 'file name' for a last token whose reading is uncertain


def path_marks(path: str) -> list[_PathMark]:
    """Every version or date in a path, left to right."""
    marks = []
    offset = 0
    parts = path.split("/")
    for number, part in enumerate(parts):
        name = _EXTENSION.sub("", part) if number == len(parts) - 1 else part
        dates = [m for m in _PATH_DATE.finditer(name) if parse_date(m[0])]
        masked = name
        for match in dates:
            masked = masked[:match.start()] + "~" * len(match[0]) + masked[match.end():]
        found = [("date", m) for m in dates] + [("version", m) for m in _PATH_VERSION.finditer(masked)]
        for kind, match in sorted(found, key=lambda pair: pair[1].start()):
            start, end = offset + match.start(), offset + match.end()
            key = path[:start] + PLACEHOLDER + path[end:]
            marks.append(_PathMark(kind, match[0], key))
        offset += len(part) + 1
    return marks


def front_matter_values(text: str) -> dict[str, str]:
    """Top-level ``key: value`` lines of a front matter block, keys in lower case."""
    values: dict[str, str] = {}
    for line in text.splitlines():
        match = re.match(r"([A-Za-z_][\w-]*)\s*:\s*(.*?)\s*$", line)
        if match is None:
            continue
        value = match[2]
        if value[:1] in ("'", '"'):
            closing = value.find(value[0], 1)
            value = value[1:closing] if closing > 0 else value[1:]
        else:
            value = re.sub(r"\s+#.*$", "", value)
        values.setdefault(match[1].lower().replace("-", "_"), value.strip())
    return values


# --------------------------------------------------------------------------- words and spans

#: A number keeps its separators and a directly attached sign; everything else splits on punctuation.
_WORD = re.compile(r"(?<![\w)])[-\u2212]\d[\d.,:]*\d|(?<![\w)])[-\u2212]\d|\d[\d.,:]*\d|\w+")
_LINK_TARGET = re.compile(r"(?<=\])\([^()\s]*(?:\s+\"[^\"]*\")?\)")


@dataclass(frozen=True)
class Words:
    """The words of a passage without case, punctuation or Markdown markup."""

    words: tuple[str, ...]
    starts: tuple[int, ...]
    ends: tuple[int, ...]


@lru_cache(maxsize=20_000)
def words_of(text: str) -> Words:
    """Split a passage into comparable words. Link targets count as markup."""
    plain = _LINK_TARGET.sub(lambda match: " " * len(match[0]), text)
    words, starts, ends = [], [], []
    for match in _WORD.finditer(plain):
        word = match[0].strip("_")
        if word:
            start = match.start() + match[0].index(word)
            words.append(word.casefold())
            starts.append(start)
            ends.append(start + len(word))
    return Words(tuple(words), tuple(starts), tuple(ends))


def _differences(left: tuple[str, ...], right: tuple[str, ...]) -> tuple[int, list[tuple]]:
    """Number of common words, and the differing ranges ``(i1, i2, j1, j2)``."""
    shortest = min(len(left), len(right))
    head = 0
    while head < shortest and left[head] == right[head]:
        head += 1
    tail = 0
    while tail < shortest - head and left[-1 - tail] == right[-1 - tail]:
        tail += 1
    middle_left = left[head: len(left) - tail]
    middle_right = right[head: len(right) - tail]
    common, ranges = head + tail, []
    # difflib's shortcut for frequent words keeps very long changed regions affordable.
    matcher = SequenceMatcher(None, middle_left, middle_right,
                              autojunk=len(middle_left) * len(middle_right) > 1_000_000)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            common += i2 - i1
        else:
            ranges.append((head + i1, head + i2, head + j1, head + j2))
    return common, ranges


@lru_cache(maxsize=50_000)
def similarity(left: str, right: str) -> float:
    """Share of common words in order: 2 x common / all words of both texts."""
    a, b = words_of(left).words, words_of(right).words
    if not a or not b:
        return 0.0
    # Cheap upper bound first: the words in common regardless of order.
    shared = sum((Counter(a) & Counter(b)).values())
    if 2 * shared / (len(a) + len(b)) < NEAR_COPY:
        return 0.0
    return 2 * _differences(a, b)[0] / (len(a) + len(b))


def _merged(ranges: list[tuple]) -> list[tuple]:
    """Join differences that are at most one word apart, so that a name stays whole."""
    merged: list[tuple] = []
    for i1, i2, j1, j2 in ranges:
        if merged and i1 - merged[-1][1] <= 1 and j1 - merged[-1][3] <= 1:
            merged[-1] = (merged[-1][0], i2, merged[-1][2], j2)
        else:
            merged.append((i1, i2, j1, j2))
    return merged


def _slice(text: str, words: Words, first: int, last: int, with_context: bool) -> dict:
    """The words [first, last) as written, with up to two words before and one after them."""
    if first == last:
        return {"text": "", "start": None, "end": None}
    start, end = words.starts[first], words.ends[last - 1]
    shown_start, shown_end = start, end
    if with_context:
        for position in range(first - 1, max(first - 3, -1), -1):
            if "\n" in text[words.starts[position]:start]:
                break
            shown_start = words.starts[position]
        if last < len(words.words) and "\n" not in text[end:words.ends[last]]:
            shown_end = words.ends[last]
    # A cut in the context would hide the difference itself, so the context goes first.
    if shown_end - shown_start > MAX_SPAN_CHARS:
        shown_start, shown_end = start, min(end, start + MAX_SPAN_CHARS)
    return {"text": text[shown_start:shown_end], "start": start, "end": end}


def spans_between(left: str, right: str) -> list[dict]:
    """The places where two texts differ, ignoring case, punctuation and markup.

    Each entry has ``left`` and ``right`` (the words as written, '' when a side has none) and
    the character ranges of the differing words themselves. One differing word is shown with
    a little context, because "30" alone says nothing.
    """
    a, b = words_of(left), words_of(right)
    spans = []
    for i1, i2, j1, j2 in _merged(_differences(a.words, b.words)[1]):
        with_context = 0 < i2 - i1 <= 1 and 0 < j2 - j1 <= 1
        one = _slice(left, a, i1, i2, with_context)
        two = _slice(right, b, j1, j2, with_context)
        spans.append({
            "left": one["text"], "right": two["text"],
            "left_start": one["start"], "left_end": one["end"],
            "right_start": two["start"], "right_end": two["end"],
        })
    return spans


def same_words(left: str, right: str) -> bool:
    """True when two texts differ at most in whitespace, punctuation, case or markup."""
    return words_of(left).words == words_of(right).words


# --------------------------------------------------------------------------- aligning two members

@dataclass(frozen=True)
class Passage:
    """One passage of a member, without its text."""

    body_hash: str
    kind: str
    heading: str
    start_line: int
    end_line: int

    @property
    def is_content(self) -> bool:
        return self.kind != "heading"


@dataclass(frozen=True)
class Change:
    """One aligned pair. ``left`` or ``right`` is None for an added or removed passage."""

    kind: str               # 'unchanged', 'changed', 'added', 'removed'
    left: int | None        # position in the earlier member
    right: int | None


class _Texts:
    """Passage bodies by hash, read once."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        self._cache: dict[str, str] = {}

    def __getitem__(self, body_hash: str) -> str:
        if body_hash not in self._cache:
            self._cache[body_hash] = store.get_body(self._conn, body_hash) or ""
        return self._cache[body_hash]


def _last_heading(heading_path: str) -> str:
    return " ".join(words_of(heading_path.rsplit(" > ", 1)[-1]).words)


def align(left: list[Passage], right: list[Passage], texts: _Texts) -> list[Change]:
    """Match the passages of two members; see the module docstring for the rules."""
    matcher = SequenceMatcher(
        None, [p.body_hash for p in left], [p.body_hash for p in right], autojunk=False)
    pairs: dict[int, int] = {}
    changed: set[int] = set()
    blocks = matcher.get_matching_blocks()
    for i, j, size in blocks:
        pairs.update(zip(range(i, i + size), range(j, j + size)))
    taken = set(pairs.values())
    gone = [i for i in range(len(left)) if i not in pairs]
    new = [j for j in range(len(right)) if j not in taken]

    for i, j in _equal_words(left, right, gone, new, texts):
        pairs[i] = j
    taken = set(pairs.values())
    gone = [i for i in gone if i not in pairs]
    new = [j for j in new if j not in taken]
    gaps = [i for i, _, _ in blocks], [j for _, j, _ in blocks]
    for i, j in _near_copies(left, right, gone, new, gaps, texts):
        pairs[i] = j
        changed.add(i)

    changes = [
        Change("changed" if i in changed else "unchanged", i, pairs[i]) if i in pairs
        else Change("removed", i, None)
        for i in range(len(left))
    ]
    taken = set(pairs.values())
    return changes + [Change("added", None, j) for j in range(len(right)) if j not in taken]


def _equal_words(left: list[Passage], right: list[Passage], gone: list[int], new: list[int],
                 texts: _Texts) -> list[tuple[int, int]]:
    """Pairs with the same words, under the same heading if possible; then anywhere."""
    found, used_left, used_right = [], set(), set()
    for with_heading in (True, False):
        waiting: dict[tuple, list[int]] = defaultdict(list)
        for j in reversed(new):
            if j not in used_right:
                waiting[_word_key(right[j], texts, with_heading)].append(j)
        for i in gone:
            queue = waiting.get(_word_key(left[i], texts, with_heading)) if i not in used_left else None
            if queue:
                j = queue.pop()
                found.append((i, j))
                used_left.add(i)
                used_right.add(j)
    return found


def _word_key(passage: Passage, texts: _Texts, with_heading: bool) -> tuple:
    text = texts[passage.body_hash]
    # A passage without any word ("---") is identified by its characters.
    words = words_of(text).words or (text.strip(),)
    return words, passage.is_content, _last_heading(passage.heading) if with_heading else ""


def _near_copies(left: list[Passage], right: list[Passage], gone: list[int], new: list[int],
                 gaps: tuple[list[int], list[int]], texts: _Texts) -> list[tuple[int, int]]:
    """Edited passages: the most similar pairs first, each passage used once.

    ``gaps`` holds the starts of the blocks of equal passages in both members. Two passages
    stand between the same neighbours when as many blocks start before each.
    """
    new_by_gap: dict[int, list[int]] = defaultdict(list)
    for j in new:
        new_by_gap[bisect_right(gaps[1], j)].append(j)
    gone_by_gap: dict[int, list[int]] = defaultdict(list)
    for i in gone:
        gone_by_gap[bisect_right(gaps[0], i)].append(i)

    scored = []
    for gap, members in gone_by_gap.items():
        for i, candidates in _candidates(left, right, members, new_by_gap.get(gap, []), texts):
            for j in candidates:
                if left[i].is_content != right[j].is_content:
                    continue
                score = similarity(texts[left[i].body_hash], texts[right[j].body_hash])
                if score >= NEAR_COPY:
                    other_heading = _last_heading(left[i].heading) != _last_heading(right[j].heading)
                    scored.append((-score, other_heading, abs(i - j), i, j))
    found, used_left, used_right = [], set(), set()
    for *_, i, j in sorted(scored):
        if i not in used_left and j not in used_right:
            found.append((i, j))
            used_left.add(i)
            used_right.add(j)
    return found


def _candidates(left: list[Passage], right: list[Passage], gone: list[int], new: list[int],
                texts: _Texts) -> Iterable[tuple[int, Iterable[int]]]:
    """For each removed passage, the added ones worth a word-by-word comparison."""
    if len(gone) * len(new) <= SMALL_BLOCK:
        yield from ((i, new) for i in gone)
        return
    holders: dict[str, list[int]] = defaultdict(list)
    for j in new:
        for word in set(words_of(texts[right[j].body_hash]).words):
            holders[word].append(j)
    for i in gone:
        weights: dict[int, float] = defaultdict(float)
        for word in set(words_of(texts[left[i].body_hash]).words):
            held_by = holders.get(word, ())
            if len(held_by) <= MAX_WORD_POSTINGS:
                for j in held_by:
                    weights[j] += 1 / len(held_by)
        best = sorted(weights, key=lambda j: (-weights[j], abs(i - j), j))[:MAX_CANDIDATES]
        # Text made of frequent words only is found through its position.
        nearest = bisect_right(new, i)
        yield i, dict.fromkeys(best + new[max(0, nearest - 1): nearest + 1])


# --------------------------------------------------------------------------- storage

def ensure_schema(conn: sqlite3.Connection) -> None:
    """Create this module's tables. They always describe one scan, named in ``meta``."""
    statements = (
        """CREATE TABLE IF NOT EXISTS revisions_family (
               family_id TEXT PRIMARY KEY, name TEXT NOT NULL,
               basis TEXT NOT NULL,        -- 'declared_path', 'declared_in_header' or 'inferred'
               order_by TEXT NOT NULL,     -- 'version', 'date', or '' when unordered
               note TEXT NOT NULL,         -- why it is unordered
               is_series INTEGER NOT NULL) -- separate documents, not versions of one text""",
        # Every document with a readable version or date; family_id is NULL when it is alone.
        """CREATE TABLE IF NOT EXISTS revisions_member (
               member_id INTEGER PRIMARY KEY, root_id INTEGER NOT NULL, path TEXT NOT NULL,
               sha256 TEXT NOT NULL, title TEXT NOT NULL, version TEXT NOT NULL, date TEXT NOT NULL,
               declared_in TEXT NOT NULL,  -- 'path' or the front matter key that gave the label
               family_id TEXT, position INTEGER, is_latest INTEGER,
               UNIQUE (root_id, path))""",
        "CREATE INDEX IF NOT EXISTS revisions_member_family ON revisions_member(family_id)",
        """CREATE TABLE IF NOT EXISTS revisions_unreadable (
               root_id INTEGER NOT NULL, path TEXT NOT NULL, reason TEXT NOT NULL,
               PRIMARY KEY (root_id, path))""",
        # What changed between a member and the one before it.
        """CREATE TABLE IF NOT EXISTS revisions_step (
               member_id INTEGER PRIMARY KEY, unchanged INTEGER NOT NULL, changed INTEGER NOT NULL,
               added INTEGER NOT NULL, removed INTEGER NOT NULL)""",
        # Where a 'stale' finding applies. One finding covers every member with that passage.
        """CREATE TABLE IF NOT EXISTS revisions_stale (
               member_id INTEGER NOT NULL, start_line INTEGER NOT NULL, body_hash TEXT NOT NULL,
               finding_id TEXT NOT NULL, PRIMARY KEY (member_id, start_line))""",
        "CREATE INDEX IF NOT EXISTS revisions_stale_body ON revisions_stale(body_hash)",
        # Passages of versions without a known order that not every version has.
        """CREATE TABLE IF NOT EXISTS revisions_differs (
               member_id INTEGER NOT NULL, start_line INTEGER NOT NULL, body_hash TEXT NOT NULL,
               PRIMARY KEY (member_id, start_line))""",
    )
    columns = {row[1] for row in conn.execute("PRAGMA table_info(revisions_family)")}
    if columns and "is_series" not in columns:      # tables of an older build; all derived data
        for table in ("revisions_stale", "revisions_step", "revisions_unreadable", "revisions_member",
                      "revisions_family"):
            conn.execute(f"DROP TABLE IF EXISTS {table}")
    for statement in statements:
        conn.execute(statement)


_TABLES = ("revisions_differs", "revisions_stale", "revisions_step", "revisions_unreadable", "revisions_member",
           "revisions_family")


def is_built(conn: sqlite3.Connection) -> bool:
    """True when the tables exist and describe the latest finished scan."""
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (SCAN_KEY,)).fetchone()
    return row is not None and row[0] == str(store.latest_scan_id(conn))


# --------------------------------------------------------------------------- documents

@dataclass
class _Document:
    """A captured document and the version or date it declares."""

    root_id: int
    root: str
    path: str
    sha256: str
    title: str = ""                 # from front matter
    heading: str = ""               # the heading that opens the document
    header_version: str = ""
    version: str = ""
    date: str = ""
    sources: dict[str, str] = field(default_factory=dict)   # 'version' / 'date' -> where it stands
    problem: str = ""
    path_mark: _PathMark | None = None
    passages: list[Passage] = field(default_factory=list)

    def label(self, kind: str) -> str:
        return self.version if kind == "version" else self.date

    @property
    def any_label(self) -> str:
        return self.version or self.date

    @property
    def stem(self) -> str:
        """The file name without folder and extension, in lower case."""
        return _EXTENSION.sub("", self.path.rsplit("/", 1)[-1]).casefold()

    def at(self, passage: Passage | None = None) -> dict:
        """A place in the form used by finding details."""
        return {"root_id": self.root_id, "root": self.root, "path": self.path,
                "line": passage.start_line if passage else None}


@dataclass
class _Family:
    """Documents that are versions of one another, oldest first when ordered."""

    family_id: str
    name: str
    basis: str
    members: list[_Document]
    order_by: str = ""
    note: str = ""
    is_series: bool = False
    by_title: bool = False
    steps: list[list[Change]] = field(default_factory=list)

    @property
    def is_inferred(self) -> bool:
        return self.basis == "inferred"

    def is_latest(self, position: int) -> bool:
        """The last member, or an identical copy of it under the same label."""
        return self.members[position].sha256 == self.members[-1].sha256 and \
            _sort_key(self.members[position], self.order_by) == _sort_key(self.members[-1], self.order_by)

    def describe(self, position: int) -> dict:
        """One member as it is named in a finding's detail."""
        member = self.members[position]
        own = _sort_key(member, self.order_by)
        later = {repr(key) for key in (_sort_key(m, self.order_by) for m in self.members[position:]) if key != own}
        return {"version": member.label(self.order_by), "root": member.root,
                "root_id": member.root_id, "path": member.path, "later": len(later)}


def _sort_key(document: _Document, kind: str) -> tuple | str | None:
    return parse_version(document.version) if kind == "version" else parse_date(document.date)


def _load_documents(conn: sqlite3.Connection, scan_id: int) -> list[_Document]:
    rows = conn.execute(
        """
        SELECT i.root_id, r.label, i.path, i.sha256 FROM item i JOIN root r USING (root_id)
        WHERE i.scan_id = ? AND i.state = 'captured' AND i.kind = 'doc' ORDER BY i.root_id, i.path
        """,
        (scan_id,),
    ).fetchall()
    documents = []
    for row in rows:
        document = _Document(*row)
        _read_metadata(conn, document)
        documents.append(document)
    return documents


#: One ``Key: value`` line of a header, possibly in bold.
_HEADER_LINE = re.compile(r"\s*\*{0,2}([A-Za-z][A-Za-z _-]{0,30}?)\*{0,2}:\*{0,2}\s+(\S.*?)\s*$")


def _header_values(text: str) -> dict[str, str]:
    """The ``Key: value`` lines at the start of the passage under the title."""
    values: dict[str, str] = {}
    for line in text.splitlines():
        match = _HEADER_LINE.match(line)
        if match is None:
            break
        values.setdefault(re.sub(r"[ -]", "_", match[1].lower()), match[2].strip("*` "))
    return values


def _read_metadata(conn: sqlite3.Connection, document: _Document) -> None:
    """Take title, version and date from the front matter and from the header."""
    opening = conn.execute(
        """
        SELECT p.kind, b.text FROM passage p JOIN body b ON b.body_hash = p.body_hash
        WHERE p.doc_text_id = (SELECT MAX(doc_text_id) FROM doc_text WHERE sha256 = ?)
          AND p.ord < 6 AND p.kind <> 'blank' ORDER BY p.ord LIMIT 3
        """,
        (document.sha256,),
    ).fetchall()
    if opening and opening[0]["kind"] == "frontmatter":
        _read_values(document, front_matter_values(opening[0]["text"]), "")
        opening = opening[1:]
    if opening and opening[0]["kind"] == "heading":
        document.heading = opening[0]["text"].strip().strip("#").strip()
        if len(opening) > 1 and opening[1]["kind"] == "para":
            _read_values(document, _header_values(opening[1]["text"]), "header")


def first_content(conn: sqlite3.Connection, sha256: str) -> str | None:
    """The first passage of a document that is not metadata or a heading."""
    return next((p.body_hash for p in _passages(conn, sha256) if p.is_content), None)


def metadata_of(conn: sqlite3.Connection, sha256: str) -> dict[str, str]:
    """Title, version and date that a captured document declares about itself; '' if absent."""
    document = _Document(0, "", "", sha256)
    _read_metadata(conn, document)
    return {"title": document.title or document.heading, "version": document.version, "date": document.date}


def _read_values(document: _Document, values: dict[str, str], source: str) -> None:
    """Fill what is still unknown from one block of metadata; note a value that cannot be read.

    ``source`` is 'header', or '' for front matter, whose key is recorded instead.
    """
    if not source:
        document.title = next((values[key] for key in TITLE_KEYS if values.get(key)), "")
    unread = []
    for kind, keys, is_readable in (("version", VERSION_KEYS, _is_version_label),
                                    ("date", DATE_KEYS, lambda text: parse_date(text) is not None)):
        for key in keys:
            value = values.get(key, "")
            if value and is_readable(value):
                if kind == "version" and source:
                    document.header_version = value
                if not document.label(kind):
                    setattr(document, kind, value)
                    document.sources[kind] = source or key
                break
            if value and key not in ("revision", "release"):
                unread.append(key)
    if unread and not document.sources:
        document.problem = f"{source or 'front matter'} '{unread[0]}' is not a version or ISO date"


def _use_path_mark(document: _Document, mark: _PathMark) -> None:
    """Let the path speak for a document, over its front matter.

    When the header states the same version, its spelling is used: '3.10', not '310'.
    """
    document.path_mark = mark
    label, source = mark.text, mark.source
    if mark.kind == "version" and document.header_version \
            and _compact(document.header_version) == _compact(mark.text):
        label, source = document.header_version, "header"
    document.version = label if mark.kind == "version" else ""
    document.date = label if mark.kind == "date" else ""
    document.sources = {mark.kind: source}


_LAST_TOKEN = re.compile(r"(.+[_-])([A-Za-z0-9.]{1,20})")


def _token_mark(document: _Document) -> _PathMark | None:
    """The last token of the file name as a version, where that is plausible.

    With a version in the header, the token must repeat it. Without one it needs a digit, so
    ``install_linux.md`` and ``install_windows.md`` are never versions of one another.
    """
    folder, _, file = document.path.rpartition("/")
    match = _LAST_TOKEN.fullmatch(_EXTENSION.sub("", file))
    if match is None:
        return None
    token = match[2]
    if document.header_version:
        if _compact(token) != _compact(document.header_version):
            return None
        source = "header"
    elif document.version or not re.search(r"\d", token):
        return None
    else:
        source = "file name"
    extension = file[len(match[0]):]
    key = f"{folder}/" if folder else ""
    return _PathMark("version", token, f"{key}{match[1]}{PLACEHOLDER}{extension}", source)


# --------------------------------------------------------------------------- families

def _path_families(documents: list[_Document]) -> list[_Family]:
    """Documents of one root with an equal path apart from one version or date.

    A path with several marks (``k8s/1.28/api/v1/pod.md``) belongs to the largest group.
    """
    marks = {}
    for document in documents:
        found = path_marks(document.path)
        token = _token_mark(document)
        if token is not None and token.key not in {mark.key for mark in found}:
            found.append(token)
        marks[id(document)] = found
    sizes = Counter((d.root_id, mark.key) for d in documents for mark in marks[id(d)])
    groups: dict[tuple[int, str], list[_Document]] = defaultdict(list)
    for document in documents:
        if not marks[id(document)]:
            continue
        mark = max(marks[id(document)], key=lambda m: sizes[(document.root_id, m.key)])
        document.path_mark = mark
        groups[(document.root_id, mark.key)].append(document)
    families = []
    for (root_id, key), members in groups.items():
        if len(members) < 2:
            if not members[0].sources and members[0].path_mark.source == "path":
                _use_path_mark(members[0], members[0].path_mark)
            continue
        # Where siblings write dots, "27" is version 27 and not 2.7.
        has_dots = any(member.path_mark.source == "path" for member in members)
        for member in members:
            if has_dots and member.path_mark.source == "file name":
                member.path_mark = replace(member.path_mark, source="path")
            _use_path_mark(member, member.path_mark)
        sources = {source for member in members for source in member.sources.values()}
        basis = "inferred" if "file name" in sources else \
            "declared_in_header" if sources == {"header"} else "declared_path"
        families.append(_Family(store.digest(["path", root_id, key])[:16], key, basis, members))
    return families


def _title_families(conn: sqlite3.Connection, documents: list[_Document]) -> list[_Family]:
    """Documents with an equal title that are also near copies of one another."""
    by_title: dict[str, list[_Document]] = defaultdict(list)
    for document in documents:
        if document.title and document.sources:
            by_title[" ".join(document.title.casefold().split())].append(document)
    families = []
    for title, group in sorted(by_title.items()):
        if len(group) < 2:
            continue
        for members in _connected(conn, group):
            places = [[m.root_id, m.path] for m in members]
            families.append(_Family(store.digest(["title", title, places[0]])[:16],
                                    members[0].title, "inferred", members, by_title=True))
    return families


def _connected(conn: sqlite3.Connection, group: list[_Document]) -> list[list[_Document]]:
    """Split same-title documents into sets connected by near or exact copies."""
    parent = list(range(len(group)))

    def find(position: int) -> int:
        while parent[position] != position:
            parent[position] = parent[parent[position]]
            position = parent[position]
        return position

    by_blob: dict[str, list[int]] = defaultdict(list)
    for position, document in enumerate(group):
        by_blob[document.sha256].append(position)
    for positions in by_blob.values():      # identical files are exact copies
        for other in positions[1:]:
            parent[find(other)] = find(positions[0])
    for blob, positions in by_blob.items():
        for row in conn.execute(
            "SELECT b_id FROM link WHERE level = 'doc' AND a_id = ? AND relation = 'near_copy'", (blob,)
        ):
            if row["b_id"] in by_blob:
                parent[find(by_blob[row["b_id"]][0])] = find(positions[0])
    if len(group) <= MAX_TITLE_GROUP:
        _join_by_shared_text(conn, group, parent, find)
    sets: dict[int, list[_Document]] = defaultdict(list)
    for position, document in enumerate(group):
        sets[find(position)].append(document)
    return [members for members in sets.values() if len(members) > 1]


def _join_by_shared_text(conn: sqlite3.Connection, group: list[_Document], parent: list[int], find) -> None:
    """Join documents that share at least half of the smaller one's passages word for word."""
    contents = [
        {p.body_hash for p in _passages(conn, document.sha256) if p.is_content} for document in group
    ]
    for one in range(len(group)):
        for two in range(one + 1, len(group)):
            smaller = min(len(contents[one]), len(contents[two]))
            if smaller and find(one) != find(two) \
                    and 2 * len(contents[one] & contents[two]) >= smaller:
                parent[find(two)] = find(one)


def _passages(conn: sqlite3.Connection, sha256: str) -> list[Passage]:
    """The passages of a captured file that take part in the alignment, in order.

    Front matter and a header describe the document. They differ in every version, so they
    take no part.
    """
    rows = conn.execute(
        """
        SELECT body_hash, kind, heading_path, start_line, end_line FROM passage
        WHERE doc_text_id = (SELECT MAX(doc_text_id) FROM doc_text WHERE sha256 = ?) ORDER BY ord
        """,
        (sha256,),
    )
    passages = [Passage(*row) for row in rows if row["kind"] not in SKIPPED_KINDS]
    if len(passages) > 1 and passages[0].kind == "heading" and passages[1].kind == "para":
        text = store.get_body(conn, passages[1].body_hash) or ""
        if text.strip() and all(_HEADER_LINE.match(line) for line in text.splitlines() if line.strip()):
            del passages[1]
    return passages


def _order(family: _Family) -> None:
    """Sort the members, or leave ``order_by`` empty and say why in ``note``."""
    kinds = [kind for kind in ("version", "date") if all(m.label(kind) for m in family.members)]
    notes = [] if kinds else ["some members state a version and others a date"]
    for kind in kinds:
        problem = _order_problem(family.members, kind)
        if not problem:
            family.members.sort(key=lambda m: (_sort_key(m, kind), m.root_id, m.path))
            family.order_by = kind
            return
        notes.append(problem)
    family.members.sort(key=lambda m: (m.root_id, m.path))
    family.note = notes[0]


def _order_problem(members: list[_Document], kind: str) -> str:
    """Why the labels do not say which member is newer; '' when they do."""
    if any(member.sources.get(kind) == "file name" for member in members):
        return "the file names write versions without separators"
    if any(_sort_key(member, kind) is None for member in members):
        return "their versions are names, not numbers"
    if kind == "version" and len({_product_of(m.version) for m in members} - {""}) > 1:
        return "their versions name different products"
    ordered = sorted(members, key=lambda m: _sort_key(m, kind))
    if any(_is_tie(a, b, kind) for a, b in zip(ordered, ordered[1:])):
        return f"different texts state the same {kind}"
    if kind == "version":
        keys = {_sort_key(m, kind) for m in members}
        if any(_covers(one, two) for one in keys if one[3] for two in keys if one != two):
            return "one version includes another, such as 10.x and 10.2"
    return ""


def _is_tie(one: _Document, two: _Document, kind: str) -> bool:
    """True when neighbours differ in text but their labels do not say which is newer."""
    if one.sha256 == two.sha256:
        return False
    a, b = _sort_key(one, kind), _sort_key(two, kind)
    # '2024-06' may lie before or after '2024-06-15'.
    return a == b or (kind == "date" and b.startswith(a))


def _align_family(conn: sqlite3.Connection, family: _Family, texts: _Texts) -> None:
    """Fill in the steps between neighbours and tell versions from a series."""
    for member in family.members:
        member.passages = _passages(conn, member.sha256)
    family.steps = [
        align(one.passages, two.passages, texts)
        for one, two in zip(family.members, family.members[1:])
    ]
    share = statistics.median(_kept_share(family, n, texts) for n in range(len(family.steps)))
    # Documents grouped by title were already found to be near copies.
    family.is_series = not family.by_title and (share < SERIES_SHARE or _are_release_notes(family))


def _differing(family: _Family, texts: _Texts) -> list[tuple]:
    """``(member, line, body)`` of each passage that not every member has in the same words."""
    keys = [[_word_key(p, texts, False) for p in member.passages] for member in family.members]
    everywhere = set.intersection(*(set(member_keys) for member_keys in keys))
    return [
        (position, passage.start_line, passage.body_hash)
        for position, member in enumerate(family.members)
        for passage, key in zip(member.passages, keys[position]) if key not in everywhere
    ]


def _kept_share(family: _Family, step: int, texts: _Texts) -> float:
    """Share of the smaller document's words that the other one still has at the same place."""
    before, after = family.members[step].passages, family.members[step + 1].passages
    kept = 0.0
    for change in family.steps[step]:
        if change.left is None or change.right is None or not before[change.left].is_content:
            continue
        left = texts[before[change.left].body_hash]
        likeness = 1.0 if change.kind == "unchanged" else similarity(left, texts[after[change.right].body_hash])
        kept += likeness * len(words_of(left).words)
    smaller = min(sum(len(words_of(texts[p.body_hash]).words) for p in side if p.is_content)
                  for side in (before, after))
    return min(1.0, kept / smaller) if smaller else 1.0


#: Names under which a project publishes one document per release.
RELEASE_NOTES = re.compile(r"release[ _-]?notes?|releases?(?![a-z])|change[ _-]?logs?|what.?s.?new", re.IGNORECASE)
_NOTES_TITLE = re.compile(r"release notes?\b|change-?log\b|what.?s new\b", re.IGNORECASE)


def _are_release_notes(family: _Family) -> bool:
    """True when every title says so, or names its own version while the path says "releases"."""
    return all(
        _NOTES_TITLE.search(f"{member.heading} {member.title}")
        or _names_version(member.heading or member.title, member.any_label) and RELEASE_NOTES.search(member.path)
        for member in family.members
    )


def _names_version(text: str, label: str) -> bool:
    """True when a text contains a version as a whole, with or without its 'v'."""
    plain = re.escape(re.sub(r"^v(?=\d)", "", label.lower()))
    return re.search(rf"(?<![\d.]){plain}(?!\.?\d)", text.lower()) is not None


# --------------------------------------------------------------------------- stale passages

@dataclass(frozen=True)
class _Fate:
    """What becomes of a passage in later members."""

    member: int | None      # position of the first later member where it differs; None = never
    passage: int | None     # its counterpart there; None = gone
    final: int | None       # its counterpart in the latest member; None = gone


def _fates(family: _Family) -> list[list[_Fate]]:
    """The fate of every passage of every member, carried back from the latest member."""
    last = len(family.members) - 1
    fates = [[_Fate(None, None, n) for n in range(len(family.members[last].passages))]]
    for step in range(last - 1, -1, -1):
        following, current = fates[-1], []
        for change in family.steps[step]:
            if change.left is None:
                continue
            if change.kind == "removed":
                current.append(_Fate(step + 1, None, None))
            elif change.kind == "changed":
                current.append(_Fate(step + 1, change.right, following[change.right].final))
            else:
                current.append(following[change.right])
        fates.append(current)       # align() lists the left passages in order
    return fates[::-1]


def _stale(family: _Family, texts: _Texts) -> tuple[dict[str, dict], list[tuple]]:
    """Findings for passages that differ in a later version, and ``(member, line, body, finding)`` for each place."""
    findings: dict[str, dict] = {}
    places = []
    fates = _fates(family)
    latest = family.members[-1]
    in_latest = {p.body_hash for p in latest.passages}
    # Newest first, so that a finding names the last member that still had the passage.
    for position in range(len(family.members) - 2, -1, -1):
        for passage, fate in zip(family.members[position].passages, fates[position]):
            if fate.member is None or not passage.is_content:
                continue
            text = texts[passage.body_hash]
            if fate.final is None:
                if passage.body_hash in in_latest:
                    continue
            elif same_words(text, texts[latest.passages[fate.final].body_hash]):
                continue        # changed and changed back
            if fate.passage is None and len(words_of(text).words) < MIN_REMOVED_WORDS:
                continue
            right = None if fate.passage is None else family.members[fate.member].passages[fate.passage]
            identity = [family.family_id, passage.body_hash, right.body_hash if right else "",
                        fate.member, passage.heading]
            finding_id = store.digest([DETECTOR, identity])
            if finding_id not in findings:
                findings[finding_id] = _stale_finding(
                    finding_id, family, position, passage, fate, right, texts)
            findings[finding_id]["detail"]["revision"]["members_with_this_text"] += 1
            places.append((position, passage.start_line, passage.body_hash, finding_id))
    return findings, places


def _stale_finding(finding_id: str, family: _Family, position: int, passage: Passage, fate: _Fate,
                   right: Passage | None, texts: _Texts) -> dict:
    """One finding, described from the newest member that still has the passage."""
    member, later, last = family.members[position], family.members[fate.member], len(family.members) - 1
    text = texts[passage.body_hash]
    detail: dict = {
        "basis": "inferred" if family.is_inferred else "declared",
        "change": "changed" if right else "removed",
        "heading": passage.heading,
        "left_at": member.at(passage),
        "right_at": later.at(right),
        "revision": {
            "family": family.family_id, "order_by": family.order_by,
            "declared_in": family.members[-1].sources.get(family.order_by, ""),
            "here": family.describe(position), "changed_in": family.describe(fate.member),
            "latest": family.describe(last), "members_with_this_text": 0,
        },
    }
    display = 1
    if right is not None:
        _add_spans(detail, text, texts[right.body_hash])
        if fate.final is None:
            detail["revision"]["gone_from_latest"] = True
        else:
            final = family.members[last].passages[fate.final]
            detail["latest_at"] = family.members[last].at(final)
            if final.body_hash != right.body_hash:
                detail["latest_spans"] = _stored_spans(spans_between(text, texts[final.body_hash]))
        if _only_own_labels(spans_between(text, texts[right.body_hash]), family, position, fate.member):
            detail["hidden_because"] = "only the version or date of the document itself changed"
            display = 0
    return {"finding_id": finding_id, "type": "stale", "left_hash": passage.body_hash,
            "right_hash": right.body_hash if right else "", "detail": detail,
            "detector": DETECTOR, "display": display}


def _stored_spans(spans: list[dict]) -> list[dict]:
    return spans[:MAX_STORED_SPANS]


def _add_spans(detail: dict, left: str, right: str) -> None:
    """Store the differing spans, and the first one in the shape of a compared value."""
    spans = spans_between(left, right)
    detail["spans"] = _stored_spans(spans)
    detail["spans_total"] = len(spans)
    for side in ("left", "right"):
        if spans:
            detail[side] = {"type": "text", "raw": spans[0][side], "norm": "", "unit": "", "label": "",
                            "start": spans[0][f"{side}_start"], "end": spans[0][f"{side}_end"]}


def _only_own_labels(spans: list[dict], family: _Family, here: int, there: int) -> bool:
    """True when each side only names its own version or date ("This is version 2.30")."""
    def names_itself(span_text: str, label: str) -> bool:
        return label.lower().lstrip("v") in span_text.lower() and \
            not set(re.findall(r"\d+", span_text)) - set(re.findall(r"\d+", label))

    left = family.members[here].label(family.order_by)
    right = family.members[there].label(family.order_by)
    return all(names_itself(s["left"], left) and names_itself(s["right"], right) for s in spans)


# --------------------------------------------------------------------------- near copies without an order

#: Replacing one of these by another is a matter of wording. Negations and modal verbs are not here.
_FUNCTION_WORDS = frozenset(
    "a an the this that these those it its is are was were be been being has have had of in on at to "
    "for from by with and or as so then than also just very".split()
)
_WEIGHTY_WORDS = frozenset("not no never cannot must shall should may can only always deprecated".split())


def _contested(conn: sqlite3.Connection, scan_id: int, documents: list[_Document],
               families: list[_Family], texts: _Texts) -> list[dict]:
    """Near copies about one thing, in documents without a known order, that differ."""
    superseded: set[tuple[int, str]] = set()
    family_of: dict[tuple[int, str], str] = {}
    for family in families:
        for position, member in enumerate(family.members):
            family_of[(member.root_id, member.path)] = family.family_id
            if family.order_by and not family.is_series and not family.is_latest(position):
                superseded.add((member.root_id, member.path))
    by_file = {(d.root_id, d.path): d for d in documents}
    subjects = _SubjectCheck(conn, documents)

    def may_conflict(one: _Document, two: _Document) -> bool:
        """Versions of one document do not conflict, unless both claim the same version."""
        family = family_of.get((one.root_id, one.path))
        same_family = family is not None and family == family_of.get((two.root_id, two.path))
        return not same_family or bool(one.any_label) and one.any_label == two.any_label

    findings: dict[tuple[str, str], dict] = {}
    for left, right, left_at, right_at in _title_pairs(conn, documents, superseded, may_conflict, texts):
        finding = _contest(conn, left, right, left_at, right_at, by_file, texts, subjects)
        if finding and (left, right) not in findings:
            findings[(left, right)] = finding

    rows = conn.execute(
        "SELECT DISTINCT a_id, b_id FROM link WHERE level = 'passage' AND relation = 'near_copy' "
        "AND direction = 'unknown' AND a_id <> b_id ORDER BY a_id, b_id"
    ).fetchall()
    for row in rows:
        left, right = sorted((row["a_id"], row["b_id"]))
        if (left, right) in findings:
            continue
        # An older version is reported as stale; only current texts can disagree.
        sides = [[(key, at) for key, at in _doc_places(conn, scan_id, body_hash) if key not in superseded]
                 for body_hash in (left, right)]
        if {key for key, _ in sides[0]} & {key for key, _ in sides[1]}:
            continue
        pairs = [(a, b) for key_a, a in sides[0][:MAX_PLACES] for key_b, b in sides[1][:MAX_PLACES]
                 if may_conflict(by_file[key_a], by_file[key_b])]
        # A shared family elsewhere means the two texts are versions of each other.
        if not pairs or len(pairs) < len(sides[0][:MAX_PLACES]) * len(sides[1][:MAX_PLACES]):
            continue
        left_at, right_at = max(pairs, key=lambda p: subjects.by_name(by_file[_file(p[0])], by_file[_file(p[1])]))
        finding = _contest(conn, left, right, left_at, right_at, by_file, texts, subjects)
        if finding:
            findings[(left, right)] = finding
    return list(findings.values())


def _file(place: dict) -> tuple[int, str]:
    return place["root_id"], place["path"]


#: File names that say nothing about the subject.
_GENERIC_STEMS = frozenset(("readme", "index", "overview", "main", "home", "notes"))


def _title_key(document: _Document) -> str:
    return " ".join(document.title.casefold().split())


def _heading_key(document: _Document) -> str:
    return " ".join(words_of(document.heading).words)


#: From so many different texts on, a file name with an unremarkable heading is a template's.
TEMPLATE_COPIES = 3


def _name_key(document: _Document) -> tuple[str, str]:
    return document.stem, _heading_key(document)


def _in_parallel_folders(one: _Document, two: _Document) -> bool:
    """``a/runbook.md`` and ``b/runbook.md`` of one root: one page each for two things."""
    if one.root_id != two.root_id:
        return False
    a, b = one.path.split("/")[:-1], two.path.split("/")[:-1]
    return len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1


def _same_subject(one: _Document, two: _Document, name_counts: Counter | None = None) -> bool:
    """True when two documents are about one thing: equal titles, else equal names.

    The title is the one in the front matter, else the heading that opens the document. Two
    different titles outweigh an equal file name. "Runbook" at the head of ``runbook.md`` says
    no more than the file name does. That is what pages from one template have in common, so it
    does not count in parallel folders of one root, nor when several texts have it.
    """
    if one.title and two.title:
        return _title_key(one) == _title_key(two)
    if one.stem != two.stem:
        return False
    headings = _heading_key(one), _heading_key(two)
    if all(headings) and headings[0] != headings[1]:
        return False
    if one.stem in _GENERIC_STEMS and not all(headings):
        return False
    if all(headings) and headings[0] != " ".join(re.split(r"[\W_]+", one.stem)):
        return True
    return not _in_parallel_folders(one, two) \
        and (name_counts is None or name_counts[_name_key(one)] < TEMPLATE_COPIES)


@dataclass(frozen=True)
class DocumentSubject:
    """What a document is about by its title and name, for other modules."""

    document: _Document
    name_counts: Counter

    def is_same(self, other: "DocumentSubject") -> bool:
        return _same_subject(self.document, other.document, self.name_counts)


def _count_names(documents: list[_Document]) -> Counter:
    """How many different texts share a file name and opening heading."""
    return Counter(_name_key(d) for d in {d.sha256: d for d in documents}.values())


def document_subjects(conn: sqlite3.Connection, scan_id: int) -> dict[tuple[int, str], DocumentSubject]:
    """The subject of every captured document, by ``(root_id, path)``."""
    documents = _load_documents(conn, scan_id)
    counts = _count_names(documents)
    return {(d.root_id, d.path): DocumentSubject(d, counts) for d in documents}


def _title_pairs(conn: sqlite3.Connection, documents: list[_Document], superseded: set[tuple[int, str]],
                 may_conflict, texts: _Texts) -> Iterable[tuple[str, str, dict, dict]]:
    """Edited passages between documents with an equal front matter title.

    Aligning the documents finds pairs that the ``link`` table lacks: passages too short for a
    sketch, and passages that share more values than wording.
    """
    by_title: dict[str, dict[str, _Document]] = defaultdict(dict)
    for document in documents:
        if document.title and (document.root_id, document.path) not in superseded:
            by_title[_title_key(document)].setdefault(document.sha256, document)
    for _, group in sorted(by_title.items()):
        members = list(group.values())
        if not 2 <= len(members) <= MAX_SAME_TITLE_DOCUMENTS:
            continue
        passages = [_passages(conn, member.sha256) for member in members]
        for one in range(len(members)):
            for two in range(one + 1, len(members)):
                if not may_conflict(members[one], members[two]):
                    continue
                for change in align(passages[one], passages[two], texts):
                    if change.kind != "changed":
                        continue
                    sides = sorted(
                        ((passage.body_hash, {**document.at(passage), "heading": passage.heading,
                                              "sha256": document.sha256})
                         for document, passage in ((members[one], passages[one][change.left]),
                                                   (members[two], passages[two][change.right]))
                         if passage.is_content), key=lambda side: side[0])
                    if len(sides) == 2:
                        yield sides[0][0], sides[1][0], sides[0][1], sides[1][1]


def _doc_places(conn: sqlite3.Connection, scan_id: int, body_hash: str) -> list[tuple[tuple, dict]]:
    """Places of a body in current documents: ``((root_id, path), place)``."""
    rows = conn.execute(
        """
        SELECT i.root_id, r.label AS root, i.path, i.sha256, p.start_line AS line, p.heading_path AS heading
        FROM passage p CROSS JOIN doc_text d ON d.doc_text_id = p.doc_text_id
        CROSS JOIN item i ON i.sha256 = d.sha256 JOIN root r ON r.root_id = i.root_id
        WHERE p.body_hash = ? AND i.scan_id = ? AND i.state = 'captured' AND i.kind = 'doc'
          AND p.kind NOT IN ('blank', 'heading', 'frontmatter') ORDER BY i.root_id, i.path, p.ord
        """,
        (body_hash, scan_id),
    )
    return [((row["root_id"], row["path"]), dict(row)) for row in rows]


def _contest(conn: sqlite3.Connection, left: str, right: str, left_at: dict, right_at: dict,
             by_file: dict[tuple[int, str], _Document], texts: _Texts,
             subjects: "_SubjectCheck") -> dict | None:
    """A finding for two near copies, None when they are not close or have the same words.

    An equal title says that both are about one thing, so any differing content word counts.
    Without it the pair must be closer, and the difference must be a number, a name or the like.
    """
    one, two = texts[left], texts[right]
    documents = by_file[_file(left_at)], by_file[_file(right_at)]
    same_title = bool(documents[0].title) and _title_key(documents[0]) == _title_key(documents[1])
    closeness = similarity(one, two)
    shortest = min(len(words_of(one).words), len(words_of(two).words))
    if same_words(one, two) or closeness < (NEAR_COPY if same_title else CONTESTED_COPY) \
            or shortest < (MIN_SAME_TITLE_WORDS if same_title else MIN_CONTESTED_WORDS):
        return None
    spans = spans_between(one, two)
    if not same_title:
        longest = max(len(words_of(s[side]).words) for s in spans for side in ("left", "right"))
        if len(spans) > MAX_CONTESTED_SPANS or longest > MAX_CONTESTED_SPAN_WORDS:
            return None
        telling = [s for s in spans if s["left"] and s["right"] and _is_telling(s, one, two)
                   and not _same_numbers(s["left"], s["right"])]
    else:
        telling = sorted((s for s in spans if _content_words(s["left"]) != _content_words(s["right"])),
                         key=lambda s: (not (s["left"] and s["right"]), not _is_telling(s, one, two)))
        telling = [s for s in telling if not _same_numbers(s["left"], s["right"])]
    hidden_because = ""
    if not subjects.by_name(*documents) or subjects.are_different_services(left, right):
        hidden_because = "different subjects"
    elif not telling:
        hidden_because = "only the wording differs"
    elif _is_retold(conn, left, right, telling):
        hidden_because = "one text retells the other, and no single statement is replaced"
    elif _different_environments(one, two, left_at, right_at):
        hidden_because = "different stated scope"
    elif not same_title and _last_heading(left_at["heading"]) != _last_heading(right_at["heading"]) \
            and not _are_near_copies(conn, left_at["sha256"], right_at["sha256"]):
        hidden_because = "the passages stand under different headings of unlike documents"

    place = ("root_id", "root", "path", "line")
    detail: dict = {
        "basis": "inferred", "similarity_percent": int(100 * closeness),
        "left_at": {key: left_at[key] for key in place},
        "right_at": {key: right_at[key] for key in place},
    }
    _add_spans(detail, one, two)
    # The first span shown should be one that matters.
    first = (telling or spans)[0]
    detail["spans"] = [first] + [s for s in detail["spans"] if s != first]
    for side in ("left", "right"):
        detail[side].update(raw=first[side], start=first[f"{side}_start"], end=first[f"{side}_end"])
    if hidden_because:
        detail["hidden_because"] = hidden_because
    return {"finding_id": store.digest([SPAN_DETECTOR, left, right]), "type": "contested",
            "left_hash": left, "right_hash": right, "detail": detail, "detector": SPAN_DETECTOR,
            "display": int(not hidden_because)}


class _SubjectCheck:
    """Whether two near copies are about one thing, by their documents and by the system map."""

    def __init__(self, conn: sqlite3.Connection, documents: list[_Document]) -> None:
        self._conn = conn
        self._name_counts = _count_names(documents)
        self._services = None

    def by_name(self, one: _Document, two: _Document) -> bool:
        return _same_subject(one, two, self._name_counts)

    def are_different_services(self, left: str, right: str) -> bool:
        """True when the map or the texts give both passages services, and none in common."""
        from kblayer import subjects, verdicts  # imported late: both use this module

        if self._services is None:
            self._services = subjects.Subjects(self._conn)
        scan_id = store.latest_scan_id(self._conn)
        sides = []
        for body_hash in (left, right):
            text = store.get_body(self._conn, body_hash) or ""
            sides.append([self._services.of_passage(place, text)
                          for place in verdicts.places_of(self._conn, scan_id, body_hash)
                          if place.item_kind == "doc"])
        return bool(sides[0] and sides[1]) and all(
            self._services.relation(a, b) == subjects.DIFFERENT for a in sides[0] for b in sides[1])


def _is_retold(conn: sqlite3.Connection, left: str, right: str, telling: list[dict]) -> bool:
    """A checklist and a paragraph with one content: no short piece of one replaces one of the other."""
    kinds = [{row[0] for row in conn.execute("SELECT DISTINCT kind FROM passage WHERE body_hash = ?", (h,))}
             for h in (left, right)]
    if kinds[0] & kinds[1]:
        return False
    return not any(0 < len(words_of(s["left"]).words) <= MAX_CONTESTED_SPAN_WORDS
                   and 0 < len(words_of(s["right"]).words) <= MAX_CONTESTED_SPAN_WORDS for s in telling)


_NUMBER_WORDS = {word: number for number, word in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve".split())}
_TIME_OF_DAY = re.compile(r"\b(?:afternoon|evening|night|morning|o'clock|[ap]\.?m)\b", re.IGNORECASE)
_CLOCK = re.compile(r"\b(\d{1,2}):00\b")


def _same_numbers(left: str, right: str) -> bool:
    """True for one number in digits and in words, beside equal words.

    "3 days" and "three days" are the same, and so are "15:00" and "three in the afternoon".
    """
    in_words = [text for text in (left, right) if not re.search(r"\d", text)]
    in_digits = [text for text in (left, right) if re.search(r"\d", text)]
    if len(in_words) != 1:
        return False
    is_time = _TIME_OF_DAY.search(in_words[0]) is not None and _CLOCK.search(in_digits[0]) is not None
    spoken = [_NUMBER_WORDS[word] for word in words_of(in_words[0]).words if word in _NUMBER_WORDS]
    written = [int(n) for n in re.findall(r"\d+", _CLOCK.sub(r"\1", in_digits[0]))]
    if is_time:
        late = re.search(r"\b(?:afternoon|evening|p\.?m)\b", in_words[0], re.IGNORECASE)
        spoken = [n + 12 if late and n < 12 else n for n in spoken]
    beside = [{word for word in _content_words(_TIME_OF_DAY.sub(" ", text))
               if word not in _NUMBER_WORDS and not word[0].isdigit()} for text in (left, right)]
    return bool(spoken) and spoken == written and beside[0] == beside[1]


def _content_words(text: str) -> list[str]:
    return [word for word in words_of(text).words if word not in _FUNCTION_WORDS]


def _is_telling(span: dict, left: str, right: str) -> bool:
    """True when a difference holds a number, a name, an identifier, a negation or a modal verb."""
    for text, side in ((left, "left"), (right, "right")):
        start, end = span[f"{side}_start"], span[f"{side}_end"]
        if start is None:
            continue
        for match in _WORD.finditer(text[start:end]):
            word = match[0]
            before = text[:start + match.start()].rstrip(" \t*_`\"'(")
            starts_sentence = not before or before[-1] in ".!?:\n|-"
            is_name = word[0].isupper() and not starts_sentence and word.casefold() not in _FUNCTION_WORDS
            if word.casefold() in _WEIGHTY_WORDS or is_name or re.search(r"\d|\w_\w", word):
                return True
    return False





def _different_environments(left: str, right: str, left_at: dict, right_at: dict) -> bool:
    """True when the passages, or else their headings and paths, name different environments."""
    from kblayer import compare  # imported late: compare imports verdicts, which imports this module

    for one, two in ((left, right), (left_at["heading"], right_at["heading"]), (left_at["path"], right_at["path"])):
        a, b = compare.environments(one), compare.environments(two)
        if a or b:
            return bool(a and b) and not a & b
    return False


def _are_near_copies(conn: sqlite3.Connection, one: str, two: str) -> bool:
    """True when at least half of the smaller document has a counterpart in the other."""
    row = conn.execute(
        "SELECT 1 FROM link WHERE level = 'doc' AND relation = 'near_copy' AND score_milli >= 500 "
        "AND ((a_id = ? AND b_id = ?) OR (a_id = ? AND b_id = ?)) LIMIT 1", (one, two, two, one)
    ).fetchone()
    return row is not None


# --------------------------------------------------------------------------- build

def build(conn: sqlite3.Connection) -> dict:
    """Rebuild families and findings for the latest finished scan. The caller commits.

    Returns counts, the unordered families with the reason, and the documents without a
    readable version or date (at most ``MAX_LISTED_UNREADABLE``; all are in the table
    ``revisions_unreadable``).
    """
    ensure_schema(conn)
    scan_id = store.latest_scan_id(conn)
    if scan_id is None:
        return {"scan_id": None, "note": "No finished scan; no versions were looked for"}
    texts = _Texts(conn)
    documents = _load_documents(conn, scan_id)
    families = _path_families(documents)
    in_family = {id(member) for family in families for member in family.members}
    families += _title_families(conn, [d for d in documents if id(d) not in in_family])
    for family in families:
        _order(family)

    for table in _TABLES:
        conn.execute(f"DELETE FROM {table}")
    findings: dict[str, dict] = {}
    changes: Counter[str] = Counter()
    placed: set[int] = set()
    for family in families:
        _align_family(conn, family, texts)
        comparable = family.order_by and not family.is_series
        found, places = _stale(family, texts) if comparable else ({}, [])
        findings.update(found)
        differing = [] if family.order_by or family.is_series else _differing(family, texts)
        _save_family(conn, family, places, differing)
        if not comparable:
            family.steps = []
        for step in family.steps:
            changes.update(change.kind for change in step)
        placed |= {id(member) for member in family.members}
        for member in family.members:
            member.passages = []        # not needed any more; keeps memory bounded
    unreadable = _save_others(conn, [d for d in documents if id(d) not in placed])
    for finding in _contested(conn, scan_id, documents, families, texts):
        findings[finding["finding_id"]] = finding
    _save_findings(conn, scan_id, findings)
    conn.execute("INSERT INTO meta(key, value) VALUES (?, ?) "
                 "ON CONFLICT(key) DO UPDATE SET value = excluded.value", (SCAN_KEY, str(scan_id)))

    ordered = [family for family in families if family.order_by and not family.is_series]
    return {
        "scan_id": scan_id,
        "families": len(families), "families_ordered": len(ordered),
        "families_inferred": sum(family.is_inferred for family in families),
        "members": sum(len(family.members) for family in families),
        "unordered": [{"name": f.name, "members": len(f.members), "reason": f.note}
                      for f in families if not f.order_by and not f.is_series],
        "series": [{"name": f.name, "members": len(f.members)} for f in families if f.is_series],
        "documents_with_version": len(documents) - len(unreadable),
        "passage_changes": {kind: changes[kind] for kind in ("unchanged", "changed", "added", "removed")},
        "stale": sum(f["type"] == "stale" for f in findings.values()),
        "contested": sum(f["type"] == "contested" for f in findings.values()),
        "shown": sum(f["display"] for f in findings.values()),
        "without_version": unreadable[:MAX_LISTED_UNREADABLE],
        "without_version_total": len(unreadable),
    }


def _save_member(conn: sqlite3.Connection, document: _Document, kind: str, family_id: str | None,
                 position: int | None, is_latest: bool | None) -> int:
    declared_in = document.sources.get(kind) or next(iter(document.sources.values()), "")
    return conn.execute(
        "INSERT INTO revisions_member(root_id, path, sha256, title, version, date, declared_in, family_id, "
        "position, is_latest) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (document.root_id, document.path, document.sha256, document.title or document.heading, document.version,
         document.date, declared_in, family_id, position, is_latest),
    ).lastrowid


def _save_family(conn: sqlite3.Connection, family: _Family, places: list[tuple],
                 differing: list[tuple]) -> None:
    conn.execute("INSERT INTO revisions_family VALUES (?, ?, ?, ?, ?, ?)",
                 (family.family_id, family.name, family.basis, family.order_by, family.note, family.is_series))
    ids = []
    for position, member in enumerate(family.members):
        ordered = bool(family.order_by)
        ids.append(_save_member(conn, member, family.order_by, family.family_id,
                                position if ordered else None,
                                family.is_latest(position) if ordered and not family.is_series else None))
    for position, step in enumerate(family.steps if family.order_by else [], 1):
        counts = Counter(change.kind for change in step)
        conn.execute("INSERT INTO revisions_step VALUES (?, ?, ?, ?, ?)",
                     (ids[position], *(counts[k] for k in ("unchanged", "changed", "added", "removed"))))
    conn.executemany("INSERT INTO revisions_stale VALUES (?, ?, ?, ?)",
                     [(ids[position], line, body, finding) for position, line, body, finding in places])
    conn.executemany("INSERT INTO revisions_differs VALUES (?, ?, ?)",
                     [(ids[position], line, body) for position, line, body in differing])


def _save_others(conn: sqlite3.Connection, documents: list[_Document]) -> list[str]:
    """Store documents outside every family; return the paths of those without a version."""
    unreadable = []
    for document in documents:
        if document.sources:
            _save_member(conn, document, "version" if document.version else "date", None, None, None)
            continue
        reason = document.problem or "no version or date in the path or front matter"
        conn.execute("INSERT INTO revisions_unreadable VALUES (?, ?, ?)",
                     (document.root_id, document.path, reason))
        unreadable.append(f"{document.root}/{document.path}")
    return unreadable


def _save_findings(conn: sqlite3.Connection, scan_id: int, findings: dict[str, dict]) -> None:
    """Make this module's rows in ``finding`` equal to the given set."""
    old = conn.execute("SELECT finding_id FROM finding WHERE detector IN (?, ?)",
                       (DETECTOR, SPAN_DETECTOR)).fetchall()
    conn.executemany("DELETE FROM finding WHERE finding_id = ?",
                     [(row[0],) for row in old if row[0] not in findings])
    conn.executemany(
        """
        INSERT INTO finding(finding_id, type, left_hash, right_hash, detail_json, detector, display, scan_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(finding_id) DO UPDATE SET detail_json = excluded.detail_json,
            display = excluded.display, scan_id = excluded.scan_id
        """,
        [(f["finding_id"], f["type"], f["left_hash"], f["right_hash"], store.canonical_json(f["detail"]),
          f["detector"], f["display"], scan_id) for f in findings.values()],
    )


# --------------------------------------------------------------------------- reading: one document

_MEMBER_SQL = """
    SELECT m.*, r.label AS root, f.name AS family_name, f.basis, f.order_by, f.note, f.is_series
    FROM revisions_member m JOIN root r USING (root_id) LEFT JOIN revisions_family f USING (family_id)
"""


def member_at(conn: sqlite3.Connection, root_id: int, rel_path: str) -> sqlite3.Row | None:
    """The stored row of a document that states a version or date, or None."""
    if not is_built(conn):
        return None
    return conn.execute(f"{_MEMBER_SQL} WHERE m.root_id = ? AND m.path = ?", (root_id, rel_path)).fetchone()


def _family_members(conn: sqlite3.Connection, family_id: str) -> list[sqlite3.Row]:
    return conn.execute(
        f"{_MEMBER_SQL} WHERE m.family_id = ? ORDER BY m.position, m.root_id, m.path", (family_id,)
    ).fetchall()


def label_of(member: sqlite3.Row) -> str:
    """The version or date a member is ordered by; whichever it states when unordered."""
    if member["order_by"] == "date":
        return member["date"]
    return member["version"] or member["date"]


def later_versions(conn: sqlite3.Connection, member: sqlite3.Row) -> int:
    """Number of distinct later versions of an ordered member."""
    column = "date" if member["order_by"] == "date" else "version"
    return conn.execute(
        f"SELECT COUNT(DISTINCT {column}) FROM revisions_member WHERE family_id = ? AND position > ? "
        f"AND {column} <> ?", (member["family_id"], member["position"], member[column])).fetchone()[0]


def differs_at(conn: sqlite3.Connection, root_id: int, rel_path: str, body_hash: str) -> bool:
    """True when a passage of an unordered version is not in every other version."""
    member = member_at(conn, root_id, rel_path)
    return member is not None and conn.execute(
        "SELECT 1 FROM revisions_differs WHERE member_id = ? AND body_hash = ? LIMIT 1",
        (member["member_id"], body_hash)).fetchone() is not None


def status(conn: sqlite3.Connection, root_id: int, rel_path: str) -> dict | None:
    """Version, order and latest member of a document; None when it belongs to no family.

    ``is_latest`` and ``latest`` are None when there is no latest member: for versions whose
    order is not known (``order_unknown`` gives the reason) and for a series (``kind``).
    """
    member = member_at(conn, root_id, rel_path)
    if member is None or member["family_id"] is None:
        return None
    members = conn.execute("SELECT COUNT(*) FROM revisions_member WHERE family_id = ?",
                           (member["family_id"],)).fetchone()[0]
    result = {
        "family": member["family_name"], "kind": "series" if member["is_series"] else "versions",
        "version": label_of(member), "date": member["date"],
        "basis": member["basis"], "is_latest": None, "latest": None, "members": members,
        "declared_in": member["declared_in"],
    }
    if member["is_series"]:
        return {**result, "title": member["title"]}
    if not member["order_by"]:
        differs = conn.execute("SELECT 1 FROM revisions_differs WHERE member_id = ? LIMIT 1",
                               (member["member_id"],)).fetchone() is not None
        return {**result, "order_unknown": member["note"], "differs_between_versions": differs}
    latest = conn.execute(f"{_MEMBER_SQL} WHERE m.family_id = ? ORDER BY m.position DESC LIMIT 1",
                          (member["family_id"],)).fetchone()
    result["is_latest"] = bool(member["is_latest"])
    result["later_versions"] = later_versions(conn, member)
    result["latest"] = {"root": latest["root"], "path": latest["path"], "version": label_of(latest)}
    return result


def stale_findings_at(conn: sqlite3.Connection, root_id: int, rel_path: str, body_hash: str,
                      start_line: int | None = None) -> set[str]:
    """Ids of the ``stale`` findings that apply to a passage as it stands in one document.

    A text that occurs twice in the document may differ at one place only. Without a
    recorded line that decides it, a finding applies only when every occurrence does.
    """
    member = member_at(conn, root_id, rel_path)
    if member is None or member["position"] is None or member["is_latest"]:
        return set()
    rows = conn.execute("SELECT start_line, finding_id FROM revisions_stale WHERE member_id = ? AND body_hash = ?",
                        (member["member_id"], body_hash)).fetchall()
    if not rows:
        return set()
    occurrences = [p.start_line for p in _passages(conn, member["sha256"]) if p.body_hash == body_hash] \
        if len(rows) > 1 or rows[0]["start_line"] != start_line else [start_line]
    if start_line in occurrences:
        return {row["finding_id"] for row in rows if row["start_line"] == start_line}
    return {row["finding_id"] for row in rows} if len(rows) == len(occurrences) else set()


class Membership:
    """Family and order of files, asked many times by ``compare`` and ``api``."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._files: dict[tuple[int, str], tuple[str, bool, int]] = {}
        if is_built(conn):
            rows = conn.execute("SELECT root_id, path, family_id, is_latest, position FROM revisions_member "
                                "WHERE family_id IS NOT NULL")
            self._files = {(r["root_id"], r["path"]): (r["family_id"], r["is_latest"] == 0, r["position"] or 0)
                           for r in rows}

    def age(self, file: tuple[int, str]) -> tuple[bool, int]:
        """Sorts files so that current ones come first, then newer versions before older ones."""
        entry = self._files.get(file)
        return (False, 0) if entry is None else (entry[1], -entry[2])

    def families(self, files: Iterable[tuple[int, str]]) -> set[str]:
        """The families that any of the files belongs to."""
        return {self._files[key][0] for key in files if key in self._files}

    def all_superseded(self, files: Iterable[tuple[int, str]]) -> bool:
        """True when a later version of every one of the files is known."""
        found = [self._files.get(key) for key in files]
        return bool(found) and all(entry is not None and entry[1] for entry in found)


# --------------------------------------------------------------------------- reading: versions and changes

def _resolve_family(conn: sqlite3.Connection, document: str) -> list[sqlite3.Row]:
    """All members of the document an agent names, or the document alone.

    Accepted: a path (absolute, root-relative, or with the root's label in front), the family
    name as other results give it, a title, or a file name. Several matches are refused.
    """
    if not is_built(conn):
        raise NotResolved("Versions were not worked out for the latest scan.")
    given = document.strip().replace("\\", "/").removeprefix("./")
    if not given:
        raise NotResolved("The document is empty.")
    forms = {given.casefold()}
    for root in conn.execute("SELECT path, label FROM root"):
        for prefix in (root["path"].rstrip("/") + "/", root["label"] + "/"):
            if given.casefold().startswith(prefix.casefold()):
                forms.add(given[len(prefix):].casefold())
    title = " ".join(given.casefold().split())
    rows = conn.execute(_MEMBER_SQL).fetchall()
    is_absolute = re.match(r"[A-Za-z]:/|/", given) is not None
    if is_absolute:
        roots = {r["root_id"]: r["path"].rstrip("/") for r in conn.execute("SELECT root_id, path FROM root")}
        named = store.spellings(given)
        folded = {name.casefold() for name in named}
        tests = [lambda row: f"{roots[row['root_id']]}/{row['path']}" in named,     # exact first: names may differ only in case
                 lambda row: f"{roots[row['root_id']]}/{row['path']}".casefold() in folded]
    else:
        tests = [
            lambda row: row["path"] == given,
            lambda row: row["path"].casefold() in forms,
            lambda row: (row["family_name"] or "").casefold() in forms,
            lambda row: " ".join(row["title"].casefold().split()) == title,
            lambda row: row["path"].rsplit("/", 1)[-1].casefold() == given.casefold(),
        ]
    for test in tests:
        found = [row for row in rows if test(row)]
        groups = {row["family_id"] or f"member {row['member_id']}" for row in found}
        if len(groups) > 1:
            raise NotResolved(f"The name fits {len(groups)} different documents; give the full path.")
        if found:
            family = found[0]["family_id"]
            return _family_members(conn, family) if family else found
    raise NotResolved("No document with a readable version or date has this path, title or name.")


def versions(conn: sqlite3.Connection, document: str) -> list[dict]:
    """Every captured version of a document, oldest first.

    ``is_latest`` is None when the order is not known; ``order_unknown`` then says why.
    Raises :class:`NotResolved` when the document cannot be identified.
    """
    result = []
    members = _resolve_family(conn, document)
    for member in members:
        alone = member["family_id"] is None
        entry = {
            "root": member["root"], "path": member["path"], "version": label_of(member),
            "date": member["date"], "declared_in": member["declared_in"],
            "basis": member["basis"] or "only_version",
            "kind": "series" if member["is_series"] else "versions",
            "is_latest": True if alone else None if member["is_latest"] is None else bool(member["is_latest"]),
        }
        if member["note"]:
            entry["order_unknown"] = member["note"]
        step = conn.execute("SELECT changed, added, removed FROM revisions_step WHERE member_id = ?",
                            (member["member_id"],)).fetchone()
        if step is not None:
            entry["passages_changed_from_previous"] = dict(step)
        result.append(entry)
    return result


def matching_members(members: Iterable[sqlite3.Row], asked: str) -> tuple[list[sqlite3.Row], str]:
    """Members with the version or date asked for, and how they match.

    ``exact`` first (also 'humble', and '3.10' for a file name that writes 310); then
    ``includes``: 10.x for '10.2'; then ``prefix``: '2.30' finds 2.30.3, '2024-06' finds 2024-06-15.
    """
    members = list(members)
    version, date, wanted = parse_version(asked), parse_date(asked), _compact(asked)
    numeric = [(m, parse_version(m["version"])) for m in members
               if m["version"] and m["declared_in"] != "file name"]
    exact = [m for m, key in numeric if version and key == version]
    exact += [m for m, key in numeric if key is None and wanted and m["version"].lower() == asked.strip().lower()]
    exact += [m for m in members if wanted and m["declared_in"] == "file name" and _compact(m["version"]) == wanted]
    exact += [m for m in members if date and m["date"] and parse_date(m["date"]) == date]
    if exact:
        return exact, "exact"
    if version:
        including = [m for m, key in numeric if key and _covers(key, version)]
        if including:
            return including, "includes"
        fixed = re.match(r"\d+(?:\.\d+)*", asked.strip().lower().removeprefix(_product_of(asked)).lstrip("v-_"))
        parts = [int(part) for part in fixed[0].split(".")] if fixed and version[1] == _RELEASED else None
        found = [m for m, key in numeric if key and parts and _starts_with(m["version"], parts)]
        return found, "prefix" if found else ""
    day = asked.strip()
    found = [m for m in members if date and m["date"].startswith((day + "-", day + "T", day + " "))]
    return found, "prefix" if found else ""


def _starts_with(label: str, parts: list[int]) -> bool:
    match = _VERSION.fullmatch(label.strip())
    numbers = [int(part) for part in match["numbers"].split(".")] if match else []
    return len(numbers) >= len(parts) and numbers[:len(parts)] == parts


def _choose(members: list[sqlite3.Row], asked: str) -> int:
    """Position in the list of the one member with the version asked for."""
    if asked.strip().lower() == "latest" and members[-1]["order_by"]:
        return len(members) - 1
    found, _ = matching_members(members, asked)
    if len({m["sha256"] for m in found}) == 1:
        return members.index(found[-1])
    if found:
        raise NotResolved("Several versions fit; give one of: " + ", ".join(label_of(m) for m in found[:20]))
    known = [label_of(m) for m in members]
    raise NotResolved("No such version was captured. Captured: " + ", ".join(known[-20:]))


def choose_members(conn: sqlite3.Connection, document: str, from_version: str | None = None,
                   to_version: str | None = None) -> tuple[sqlite3.Row, sqlite3.Row]:
    """The two members to compare. Default: the latest, and the one before the other side."""
    members = _resolve_family(conn, document)
    if len(members) < 2:
        raise NotResolved("Only one version of this document was captured.")
    if not members[0]["order_by"] and not (from_version and to_version):
        raise NotResolved(f"The order of these versions is not known ({members[0]['note']}); "
                          "name both versions.")
    end = _choose(members, to_version) if to_version else len(members) - 1
    start = _choose(members, from_version) if from_version else end - 1
    if start < 0:
        raise NotResolved("This is the oldest captured version; name the version to compare it with.")
    return members[start], members[end]


def changes_between(conn: sqlite3.Connection, older: sqlite3.Row, newer: sqlite3.Row) -> list[dict]:
    """Every added, removed or changed passage between two members, in document order."""
    texts = _Texts(conn)
    left, right = _passages(conn, older["sha256"]), _passages(conn, newer["sha256"])
    result = []
    for change in align(left, right, texts):
        if change.kind == "unchanged":
            continue
        one = None if change.left is None else left[change.left]
        two = None if change.right is None else right[change.right]
        entry = {"kind": change.kind, "heading": (two or one).heading,
                 "from": _change_side(older, one), "to": _change_side(newer, two)}
        if one and two:
            spans = spans_between(texts[one.body_hash], texts[two.body_hash])
            entry["spans"] = [{"from": s["left"], "to": s["right"]} for s in spans[:MAX_STORED_SPANS]]
            entry["spans_total"] = len(spans)
        else:
            entry["text"] = texts[(one or two).body_hash]
        result.append((two or one, change.left is None, entry))
    result.sort(key=lambda row: (row[0].start_line, not row[1]))
    return [entry for *_, entry in result]


def _change_side(member: sqlite3.Row, passage: Passage | None) -> dict:
    """One side of a change. A side without the passage still names the document."""
    side = {"root": member["root"], "path": member["path"], "version": label_of(member)}
    if passage is not None:
        side.update(lines=f"{passage.start_line}-{passage.end_line}", body_hash=passage.body_hash)
    return side


def changes(conn: sqlite3.Connection, document: str, from_version: str | None = None,
            to_version: str | None = None, limit: int = 50) -> list[dict]:
    """Passage-level changes between two versions; by default from the previous to the latest.

    Only the first ``limit`` changes are returned. Raises :class:`NotResolved` when the
    document or a version cannot be identified.
    """
    older, newer = choose_members(conn, document, from_version, to_version)
    return changes_between(conn, older, newer)[:max(1, limit)]


# --------------------------------------------------------------------------- reading: search filters

def select_members(conn: sqlite3.Connection, asked: str) -> tuple[list[sqlite3.Row], str]:
    """Members that a search limited to ``latest``, a version or a date may return.

    A document that is the only one of its kind counts as the latest, and so does every member
    of a series, because no later version of it exists. Per family an exact
    match wins over a prefix match. The second value says how the versions matched.
    """
    if not is_built(conn):
        return [], ""
    rows = conn.execute(_MEMBER_SQL).fetchall()
    if asked.strip().lower() == "latest":
        return [r for r in rows if r["family_id"] is None or r["is_latest"] or r["is_series"]], "latest"
    groups: dict[str, list[sqlite3.Row]] = defaultdict(list)
    for row in rows:
        groups[row["family_id"] or f"member {row['member_id']}"].append(row)
    chosen, ways = [], set()
    for group in groups.values():
        found, how = matching_members(group, asked)
        chosen += found
        ways.add(how)
    return chosen, _weakest(ways)


def _weakest(ways: set[str]) -> str:
    """The least certain of the ways in which versions matched."""
    return next((how for how in ("prefix", "includes", "exact") if how in ways), "")


# --------------------------------------------------------------------------- versions named in a query

_QUERY_MARK = re.compile(
    r"(?<![\w.-])(?:(?P<date>\d{4}-\d{2}(?:-\d{2})?)"
    r"|(?P<version>(?:v|[A-Za-z]{2,12}[-_]?)?\d+(?:(?:\.\d+)+(?:\.x)?|\.x)|v\d{1,2}"
    rf"|(?P<whole>\d{{1,2}}))(?P<pre>{_PRE}))(?![\w]|\.\d|-\d)", re.IGNORECASE
)
#: Words that may stand before a version without naming what it is a version of.
_NOT_A_NAME = _FUNCTION_WORDS | frozenset(
    "version versions v release releases released revision edition since until before after between "
    "what which when how does did do changed changes change new latest upgrade upgrading update "
    "using use via as both only not".split())
#: Words found in the paths and titles of any documentation.
_GENERIC_NAMES = frozenset(
    "doc docs documentation release releases changelog change changes note notes news guide guides "
    "manual page pages file files version versions reference api html index readme overview what new "
    "about introduction the wiki kb".split()) | _FUNCTION_WORDS


def _name_words(text: str) -> set[str]:
    """Words of a name, and neighbours joined: 'Node.js' gives node, js and nodejs."""
    words = re.findall(r"[^\W_]+", text.casefold())
    empty = _GENERIC_NAMES | _NOT_A_NAME
    return set(words) | {one + two for one, two in zip(words, words[1:]) if not {one, two} & empty}


def _names(word: str, names: set[str]) -> bool:
    """True when a word is one of the names, or a clear beginning of one ('node', 'nodejs')."""
    if word in names:
        return True
    return len(word) >= 4 and any(
        len(name) >= 4 and (name.startswith(word) or word.startswith(name)) for name in names)


def version_hint(conn: sqlite3.Connection, query: str) -> list[dict]:
    """Versions named in a query, for the documents or projects that the query also names.

    Only a hint: nothing is filtered. A version counts only for the families whose path and
    titles fit the other words of the query best. The word directly before it, as in "Python
    3.10", must be among them. When nothing fits, there is no hint, because a wrong one is
    worse than none. For a date without its own member the member in force then is named.
    """
    if not is_built(conn):
        return []
    marks = list(_QUERY_MARK.finditer(query))[:5]
    other_words = _QUERY_MARK.sub(" ", query)
    words = {w for w in _name_words(other_words) if w not in _GENERIC_NAMES and w not in _NOT_A_NAME and len(w) > 1}
    groups: dict[str, list[sqlite3.Row]] = defaultdict(list)
    for row in conn.execute(f"{_MEMBER_SQL} ORDER BY m.family_id, m.position, m.path"):
        groups[row["family_id"] or f"member {row['member_id']}"].append(row)
    named_groups = [(members, _group_names(members)) for members in groups.values()]

    hints = []
    for match in marks:
        asked = match["date"] or match["version"] + (match["pre"] or "")
        subject = _words_before(query[:match.start()]) | ({_product_of(asked)} - {""})
        if match["whole"] and not subject:
            continue        # a bare number is a version only after a name: "Java 17"
        _add_hint(hints, asked, match["date"], _best_groups(named_groups, words, subject))
    # Versions that are names: "humble" counts when the query also names the document.
    for members, names in _best_groups(named_groups, words, set()):
        labels = {m["version"].casefold(): m["version"] for m in members if m["version"].isalpha()}
        for word in sorted(words & set(labels)):
            if any(_names(other, names) for other in words - {word}):
                _add_hint(hints, labels[word], None, [(members, names)])
    return hints[:5]


def _group_names(members: list[sqlite3.Row]) -> set[str]:
    """What a family can be called: words of its path, its titles and its product name."""
    path = _EXTENSION.sub("", (members[0]["family_name"] if members[0]["order_by"] is not None
                               and PLACEHOLDER in (members[0]["family_name"] or "")
                               else members[0]["path"])).replace(PLACEHOLDER, " ")
    names = set().union(*(_name_words(part) for part in path.split("/")))
    for member in members[:3]:
        names |= _name_words(member["title"])
    names |= {_product_of(member["version"]) for member in members[:3]}
    return {name for name in names if name not in _GENERIC_NAMES and len(name) > 1 and not name.isdigit()}


def _words_before(text: str) -> set[str]:
    """The name directly before a version, whole and joined with the word before it."""
    words = re.findall(r"[^\W_]+", text.casefold()[-80:])
    while words and words[-1] in ("version", "v", "release", "versions", "releases"):
        words.pop()
    # A name stands right before the version; punctuation other than "." or "-" ends it.
    if not words or words[-1] in _NOT_A_NAME or re.search(r"[,;:!?()]\s*$", text):
        return set()
    return {words[-1], "".join(words[-2:])}


def _best_groups(groups: list[tuple], words: set[str], subject: set[str]) -> list[tuple]:
    """The families that the most words of the query name; none when no word names one."""
    scored = []
    for members, names in groups:
        if subject and not any(_names(word, names) for word in subject):
            continue
        score = sum(_names(word, names) for word in words | subject)
        if score:
            scored.append((score, members, names))
    best = max((score for score, *_ in scored), default=0)
    return [(members, names) for score, members, names in scored if score == best]


def _add_hint(hints: list[dict], asked: str, date: str | None, groups: list[tuple]) -> None:
    """Add the members of the given families that have the version, if any."""
    matches = []
    for members, _ in groups:
        found, how = matching_members(members, asked)
        if not found and date:
            found, how = _in_force(members, asked), "in force on that date"
        matches += [{"version": label_of(m), "root": m["root"], "path": m["path"], "match": how} for m in found]
    if matches and asked not in {hint["asked"] for hint in hints}:
        hints.append({"asked": asked, "matches": matches[:5], "matches_total": len(matches)})


def _in_force(members: list[sqlite3.Row], asked: str) -> list[sqlite3.Row]:
    """The newest member of a date-ordered family that is not later than the date asked for."""
    day = parse_date(asked)
    if not day or members[0]["order_by"] != "date" or members[0]["is_series"]:
        return []
    earlier = [m for m in members if (parse_date(m["date"]) or "~") <= day]
    return earlier[-1:]
