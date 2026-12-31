"""Pairing: which passage or document is the probable counterpart of another one.

Four separately measurable candidate methods sit behind :func:`candidates`:

``sketch``         shared entries among the smallest three-word shingle hashes
``fts``            text search with the passage's rarest words, ranked by bm25
``shared_values``  shared rare typed values (numbers, identifiers, ...)
``map``            shared rare system-map names

:func:`propose_links` combines them and writes rows into ``link``. Declared and
inferred links are always separate rows.

Which bodies take part
    Only bodies of the latest finished scan. Headings, blanks and front matter are never
    candidates. *Boilerplate* is a body found in more than ``max(5, 1% of documents)``
    distinct documents (never more than 20); it is neither queried nor proposed.
    A "document" is a distinct blob, so identical files count once.

Scores (all ``score_milli``)
    sketch         1000 x shared / size of the smaller sketch (size counted as at least 12);
                   a single shared entry is ignored
    fts            1000 x bm25(candidate) / bm25(the passage against itself);
                   passages of fewer than eight words neither search nor are found
    shared_values  1000 x sum of rarity weights. A value held by no third body weighs 1.0,
                   and less the more bodies hold it. A value without a word in it (a bare
                   number, a date) counts half, because small numbers coincide by chance.
    map            the same sum over shared map names, never halved

Combination rule (see ``ALONE``, ``SUPPORT`` and ``_decide``)
    Each prose passage proposes at most three counterparts. One is kept when
    1. one method reaches its ``ALONE`` threshold, or
    2. two methods reach their ``SUPPORT`` threshold; ``shared_values`` with ``map`` does not
       count as two, since both can rest on the same single name, or
    3. a declaration already connects the two documents and one method reaches
       ``WITH_DECLARATION``.

Complexity
    Nothing compares all pairs. Per queried passage the work is bounded: 32 index lookups of at
    most ``MAX_HASH_POSTINGS`` rows, one text query over at most 24 words whose frequency is
    capped, and index lookups of values and names whose posting lists are capped. The caps rise
    with the corpus up to 10,000 bodies and are fixed beyond, so the number of rows visited is
    then linear in the number of passages; before that, cost per passage grows. When no input changed
    since the previous run, ``propose_links`` returns without recomputing; otherwise it
    recomputes every inferred link, because rarity depends on the whole corpus.
"""

from __future__ import annotations

import hashlib
import heapq
import json
import math
import posixpath
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Callable, Hashable, Iterable
from urllib.parse import unquote

from kblayer import store

METHODS = ("sketch", "fts", "shared_values", "map")
RULE_VERSION = "1"

SKETCH_SIZE = 32
SHINGLE_WORDS = 3
MIN_WORDS = 8

# The fts and shared_values thresholds were loosened after looking at 25 rows of this repository's
# own notes (experiments/pairing), where true sources scored 150-300 on text. Figures measured on
# that same truth set are therefore optimistic. Text alone stays strict: at 300 it linked unrelated
# passages, and a wrong source does more harm than a missing one.

#: One method alone is enough at or above this score. ``map`` never is.
ALONE = {"sketch": 250, "fts": 400, "shared_values": 1500}
#: A method counts towards agreement at or above this score.
#: 600 for values means more than one bare number, or one fairly rare name.
SUPPORT = {"sketch": 60, "fts": 150, "shared_values": 600, "map": 900}
#: Enough for one method when a declaration already connects the two documents.
WITH_DECLARATION = {"sketch": 60, "fts": 250, "shared_values": 600, "map": 900}
#: Scores at which a method contributes fully to the combined score.
FULL_STRENGTH = {**ALONE, "map": 3000}

TOP_PER_PASSAGE = 3
CANDIDATES_PER_METHOD = 10
MIN_SKETCH_DENOMINATOR = 12
MAX_HASH_POSTINGS = 200
MAX_SEARCH_WORDS = 12
#: A lone passage link carries a document link only from this combined score upwards.
DOC_LINK_SINGLE_SCORE = 500
#: A source_glob matching more files than this gives direction evidence but no link per file.
MAX_GLOB_SOURCES = 20

#: Page cache while links are computed. Lookups are random, and SQLite's default is only 2 MB.
CACHE_KIB = 128 * 1024

IGNORED_ATOM_TYPES = ("negation", "modal")
STRUCTURAL_KINDS = ("blank", "heading", "frontmatter")
SOURCE_KEYS = ("derived_from", "source", "sources", "generated_from")

DETECTOR_PASSAGE = "pairing.combined"
DETECTOR_DOC = "pairing.doc_aggregate"
DETECTOR_BLOB = "pairing.same_blob"
DETECTOR_CITES = "pairing.markdown_link"
DETECTOR_FRONT_MATTER = "pairing.front_matter"
DETECTOR_DECLARATION = "pairing.declaration"
DETECTORS = (
    DETECTOR_PASSAGE, DETECTOR_DOC, DETECTOR_BLOB,
    DETECTOR_CITES, DETECTOR_FRONT_MATTER, DETECTOR_DECLARATION,
)

_WORD = re.compile(r"\w+")
_FTS_WORD = re.compile(r"[^\W_]+")
_LETTERS = re.compile(r"[^\W\d_]{3}")


# --------------------------------------------------------------------------- storage

def ensure_schema(conn: sqlite3.Connection) -> None:
    """Create this module's own tables, plus one index used to look up names by passage."""
    statements = (
        "CREATE TABLE IF NOT EXISTS pairing_state (key TEXT PRIMARY KEY, value TEXT NOT NULL)",
        # Inverted form of sketch.hashes. Hashes are shifted to SQLite's signed 64-bit range.
        """CREATE TABLE IF NOT EXISTS pairing_sketch_entry (
               hash INTEGER NOT NULL, body_id INTEGER NOT NULL,
               PRIMARY KEY (hash, body_id)) WITHOUT ROWID""",
        # Declared sources that could not be linked, with the reason. Rewritten on every run.
        """CREATE TABLE IF NOT EXISTS pairing_unresolved (
               root_id INTEGER, path TEXT NOT NULL, key TEXT NOT NULL,
               value TEXT NOT NULL, reason TEXT NOT NULL)""",
        "CREATE VIRTUAL TABLE IF NOT EXISTS pairing_vocab USING fts5vocab(passage_fts, 'row')",
        "CREATE INDEX IF NOT EXISTS pairing_mention_body ON map_mention(body_hash)",
    )
    for statement in statements:
        conn.execute(statement)


def _get_state(conn: sqlite3.Connection, key: str, default: str = "") -> str:
    row = conn.execute("SELECT value FROM pairing_state WHERE key = ?", (key,)).fetchone()
    return default if row is None else row[0]


def _set_state(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute("INSERT OR REPLACE INTO pairing_state(key, value) VALUES (?, ?)", (key, value))


# --------------------------------------------------------------------------- sketches

def sketch_of(text: str) -> list[int]:
    """The smallest distinct shingle hashes of a text, ascending; [] below eight words."""
    words = _WORD.findall(text.lower())
    if len(words) < MIN_WORDS:
        return []
    hashes = set()
    for start in range(len(words) - SHINGLE_WORDS + 1):
        shingle = " ".join(words[start:start + SHINGLE_WORDS])
        value = hashlib.blake2b(shingle.encode("utf-8"), digest_size=8).digest()
        hashes.add(int.from_bytes(value, "big"))
    return heapq.nsmallest(SKETCH_SIZE, hashes)


def build_sketches(conn: sqlite3.Connection) -> int:
    """Write a sketch row for every body that lacks one. Returns the number written."""
    ensure_schema(conn)
    missing = conn.execute(
        "SELECT body_hash, text FROM body WHERE body_hash NOT IN (SELECT body_hash FROM sketch)"
    )
    written = 0
    while batch := missing.fetchmany(1000):
        rows = [(row[0], json.dumps(sketch_of(row[1]))) for row in batch]
        conn.executemany("INSERT INTO sketch(body_hash, hashes) VALUES (?, ?)", rows)
        written += len(rows)
    _sync_sketch_entries(conn)
    return written


def _signed(value: int) -> int:
    """Shift an unsigned 64-bit integer into SQLite's signed range."""
    return value - (1 << 63)


def _sync_sketch_entries(conn: sqlite3.Connection) -> None:
    """Bring the inverted sketch table up to date with rows added to ``sketch``."""
    last = int(_get_state(conn, "sketch_rowid", "0"))
    newest = conn.execute("SELECT COALESCE(MAX(rowid), 0) FROM sketch").fetchone()[0]
    if newest <= last:
        return
    rows = conn.execute(
        "SELECT b.body_id, s.hashes FROM sketch s JOIN body b ON b.body_hash = s.body_hash"
        " WHERE s.rowid > ?", (last,)
    )
    entries = ((_signed(value), row[0]) for row in rows for value in json.loads(row[1]))
    conn.executemany(
        "INSERT OR IGNORE INTO pairing_sketch_entry(hash, body_id) VALUES (?, ?)", entries
    )
    _set_state(conn, "sketch_rowid", str(newest))


# --------------------------------------------------------------------------- candidates

@dataclass(frozen=True)
class _BodyInfo:
    """Where a body occurs in the latest scan."""

    docs: frozenset[str]     # blob hashes
    kinds: frozenset[str]    # item kinds of those blobs
    is_content: bool         # occurs at least once as something other than a heading etc.


def _is_long_enough(text: str) -> bool:
    """True when a text has enough words for its wording to mean anything."""
    return len(_WORD.findall(text)) >= MIN_WORDS


def _is_wordy(norm: str) -> bool:
    """True when a value contains a word, so an accidental match is unlikely."""
    return _LETTERS.search(norm) is not None


class _Matcher:
    """Candidate lookup against one state of the index, with caches for repeated use."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        ensure_schema(conn)
        _sync_sketch_entries(conn)
        self.conn = conn
        self.scan_id = store.latest_scan_id(conn)
        self.body_count = conn.execute("SELECT COUNT(*) FROM body").fetchone()[0]
        documents = conn.execute(
            "SELECT COUNT(DISTINCT sha256) FROM item WHERE scan_id = ? AND state = 'captured'",
            (self.scan_id,),
        ).fetchone()[0]
        self.boilerplate_docs = min(20, max(5, documents // 100))
        self.max_value_bodies = max(10, min(200, self.body_count // 50))
        self.max_word_bodies = max(10, min(500, self.body_count // 20))
        self._infos: dict[str, _BodyInfo] = {}
        self._postings: dict[Hashable, list[str]] = {}
        self._word_counts: dict[str, int] = {}
        self._searchable_bodies: dict[int, str] = {}
        self._methods: dict[str, Callable[[str], Iterable[tuple[str, int]]]] = {
            "sketch": self._by_sketch,
            "fts": self._by_words,
            "shared_values": self._by_values,
            "map": self._by_names,
        }

    # -- which bodies take part

    def info(self, body_hash: str) -> _BodyInfo:
        """Occurrences of a body in the latest scan (cached)."""
        cached = self._infos.get(body_hash)
        if cached is None:
            rows = self.conn.execute(
                "SELECT DISTINCT d.sha256, i.kind, p.kind FROM passage p"
                " JOIN doc_text d ON d.doc_text_id = p.doc_text_id"
                " JOIN item i ON i.sha256 = d.sha256 AND i.scan_id = ? AND i.state = 'captured'"
                " WHERE p.body_hash = ?", (self.scan_id, body_hash)
            ).fetchall()
            cached = _BodyInfo(
                docs=frozenset(row[0] for row in rows),
                kinds=frozenset(row[1] for row in rows),
                is_content=any(row[2] not in STRUCTURAL_KINDS for row in rows),
            )
            self._infos[body_hash] = cached
        return cached

    def is_boilerplate(self, body_hash: str) -> bool:
        return len(self.info(body_hash).docs) > self.boilerplate_docs

    def takes_part(self, body_hash: str) -> bool:
        """True for a current content passage that is not boilerplate."""
        info = self.info(body_hash)
        return bool(info.docs) and info.is_content and not self.is_boilerplate(body_hash)

    # -- the four methods

    def candidates(self, body_hash: str, method: str, limit: int) -> list[tuple[str, int]]:
        """Best counterparts by one method, excluding the body's own documents."""
        if method not in self._methods:
            raise ValueError(f"unknown pairing method {method!r}; expected one of {METHODS}")
        own = self.info(body_hash)
        if self.is_boilerplate(body_hash):
            return []
        found: list[tuple[str, int]] = []
        ranked = sorted(self._methods[method](body_hash), key=lambda pair: (-pair[1], pair[0]))
        for other, score in ranked:
            if len(found) >= limit:
                break
            if other == body_hash or score <= 0 or not self.takes_part(other):
                continue
            if own.docs & self.info(other).docs:
                continue
            found.append((other, score))
        return found

    def _by_sketch(self, body_hash: str) -> list[tuple[str, int]]:
        row = self.conn.execute(
            "SELECT hashes FROM sketch WHERE body_hash = ?", (body_hash,)
        ).fetchone()
        own = json.loads(row[0]) if row else []
        shared: Counter[int] = Counter()
        for value in own:
            holders = self.conn.execute(
                "SELECT body_id FROM pairing_sketch_entry WHERE hash = ? LIMIT ?",
                (_signed(value), MAX_HASH_POSTINGS + 1),
            ).fetchall()
            if len(holders) <= MAX_HASH_POSTINGS:   # otherwise a stock phrase
                shared.update(holder[0] for holder in holders)
        scored = []
        for body_id, count in shared.items():
            if count < 2:
                continue
            other, size = self.conn.execute(
                "SELECT b.body_hash, json_array_length(s.hashes) FROM body b"
                " JOIN sketch s ON s.body_hash = b.body_hash WHERE b.body_id = ?", (body_id,)
            ).fetchone()
            smaller = max(MIN_SKETCH_DENOMINATOR, min(len(own), size))
            scored.append((other, 1000 * count // smaller))
        return scored

    def _word_count(self, word: str) -> int:
        """Number of bodies containing a word (cached)."""
        count = self._word_counts.get(word)
        if count is None:
            row = self.conn.execute(
                "SELECT doc FROM pairing_vocab WHERE term = ?", (word,)
            ).fetchone()
            count = 0 if row is None else row[0]
            self._word_counts[word] = count
        return count

    def _search_words(self, text: str) -> list[str]:
        """The rarest words others also use, plus words unique to this text.

        The unique words find nothing, but they raise the score of the text against itself,
        so sharing one word out of twenty cannot look like a full match.
        """
        counts = {word: self._word_count(word) for word in _fts_words(text)}
        unique = sorted(word for word, count in counts.items() if count == 1)
        known = [w for w, count in counts.items() if 2 <= count <= self.max_word_bodies]
        known.sort(key=lambda word: (counts[word], word))
        if not known:
            return []
        return known[:MAX_SEARCH_WORDS] + unique[:MAX_SEARCH_WORDS]

    def _searchable(self, body_id: int) -> str:
        """Hash of a body, or '' when it is too short to be found; bm25 favours short texts."""
        body_hash = self._searchable_bodies.get(body_id)
        if body_hash is None:
            row = self.conn.execute(
                "SELECT body_hash, text FROM body WHERE body_id = ?", (body_id,)
            ).fetchone()
            body_hash = row["body_hash"] if _is_long_enough(row["text"]) else ""
            self._searchable_bodies[body_id] = body_hash
        return body_hash

    def _by_words(self, body_hash: str) -> list[tuple[str, int]]:
        body = self.conn.execute(
            "SELECT body_id, text FROM body WHERE body_hash = ?", (body_hash,)
        ).fetchone()
        if body is None or not _is_long_enough(body["text"]):
            return []
        words = self._search_words(body["text"])
        if not words:
            return []
        query = " OR ".join(f'"{word}"' for word in words)
        rows = self.conn.execute(
            "SELECT rowid, bm25(passage_fts) FROM passage_fts WHERE passage_fts MATCH ?"
            " ORDER BY rank LIMIT 60", (query,)
        ).fetchall()
        # The passage normally tops its own search; the best hit stands in if it does not.
        own = next((-row[1] for row in rows if row[0] == body["body_id"]), -rows[0][1])
        if own <= 0:
            return []
        scored = []
        for body_id, rank in rows:
            other = self._searchable(body_id)
            if other:
                scored.append((other, min(1000, int(1000 * -rank / own))))
        return scored

    def values_of(self, body_hash: str) -> list[tuple[str, str]]:
        """Distinct ``(type, norm)`` values of a body, without negations and modal words."""
        rows = self.conn.execute(
            "SELECT DISTINCT type, norm FROM atom WHERE body_hash = ? AND type NOT IN (?, ?)"
            " ORDER BY type, norm", (body_hash, *IGNORED_ATOM_TYPES)
        )
        return [(row[0], row[1]) for row in rows]

    def _names_of(self, body_hash: str) -> list[int]:
        rows = self.conn.execute(
            "SELECT DISTINCT node_id FROM map_mention WHERE body_hash = ? ORDER BY node_id",
            (body_hash,),
        )
        return [row[0] for row in rows]

    def _holders(self, key: Hashable, sql: str, parameters: tuple) -> list[str]:
        """Participating bodies that hold a value or name; [] when it is too common (cached)."""
        cached = self._postings.get(key)
        if cached is None:
            # Old versions of a body still have rows, so read more than the cap before filtering.
            raw_limit = 4 * self.max_value_bodies + 1
            rows = self.conn.execute(f"{sql} LIMIT {raw_limit}", parameters).fetchall()
            cached = [] if len(rows) == raw_limit else [r[0] for r in rows if self.takes_part(r[0])]
            if len(cached) > self.max_value_bodies:
                cached = []
            self._postings[key] = cached
        return cached

    def _rarity(self, holders: int) -> float:
        """1.0 for something only two bodies hold, falling to 0 when every body holds it."""
        corpus = max(10, self.body_count)
        return max(0.0, 1.0 - math.log(max(1, holders - 1)) / math.log(corpus))

    def _by_values(self, body_hash: str) -> list[tuple[str, int]]:
        totals: dict[str, float] = defaultdict(float)
        for value in self.values_of(body_hash):
            holders = self._holders(
                value, "SELECT DISTINCT body_hash FROM atom WHERE type = ? AND norm = ?", value
            )
            weight = self._rarity(len(holders)) * (1.0 if _is_wordy(value[1]) else 0.5)
            for other in holders:
                totals[other] += weight
        return [(other, round(1000 * total)) for other, total in totals.items()]

    def _by_names(self, body_hash: str) -> list[tuple[str, int]]:
        totals: dict[str, float] = defaultdict(float)
        for node_id in self._names_of(body_hash):
            holders = self._holders(
                ("map", node_id),
                "SELECT DISTINCT body_hash FROM map_mention WHERE node_id = ?", (node_id,),
            )
            for other in holders:
                totals[other] += self._rarity(len(holders))
        return [(other, round(1000 * total)) for other, total in totals.items()]

    # -- the combination

    def combined(
        self,
        body_hash: str,
        methods: Iterable[str],
        limit: int,
        is_declared: Callable[[str, str], bool] = lambda own, other: False,
    ) -> list["_Match"]:
        """Counterparts that pass the combination rule, best first."""
        scores: dict[str, dict[str, int]] = defaultdict(dict)
        for method in methods:
            for other, score in self.candidates(body_hash, method, CANDIDATES_PER_METHOD):
                scores[other][method] = score
        matches = []
        for other, by_method in scores.items():
            reason = _decide(by_method, is_declared(body_hash, other))
            if reason:
                matches.append(_Match(other, _combined_score(by_method), by_method, reason))
        matches.sort(key=lambda match: (-match.score, match.other))
        return matches[:limit]


@dataclass(frozen=True)
class _Match:
    """A counterpart that passed the combination rule."""

    other: str
    score: int
    by_method: dict[str, int]
    reason: str


def _fts_words(text: str) -> set[str]:
    """Words as FTS5's unicode61 tokenizer sees them: split on punctuation, no diacritics."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    plain = "".join(char for char in decomposed if not unicodedata.combining(char))
    return set(_FTS_WORD.findall(plain))


def _decide(by_method: dict[str, int], declared: bool) -> str:
    """Why a pair is kept, or '' when it is not. The rule is described in the module docstring."""
    if any(score >= ALONE.get(method, math.inf) for method, score in by_method.items()):
        return "one_method_alone"
    supporting = {method for method, score in by_method.items() if score >= SUPPORT[method]}
    if len(supporting) >= 2 and supporting != {"shared_values", "map"}:
        return "two_methods_agree"
    if declared and any(score >= WITH_DECLARATION[m] for m, score in by_method.items()):
        return "declared_document_and_one_method"
    return ""


def _combined_score(by_method: dict[str, int]) -> int:
    """Mean strength over all four methods, 0 to 1000. A ranking aid, not a probability."""
    strength = sum(
        min(1.0, score / FULL_STRENGTH[method]) for method, score in by_method.items()
    )
    return round(1000 * strength / len(METHODS))


def candidates(
    conn: sqlite3.Connection, body_hash: str, method: str, limit: int = 10
) -> list[tuple[str, int]]:
    """Possible counterparts of a body by one method: ``(other_body_hash, score_milli)``."""
    return _Matcher(conn).candidates(body_hash, method, limit)


def combined_candidates(
    conn: sqlite3.Connection,
    body_hash: str,
    methods: tuple[str, ...] = METHODS,
    limit: int = TOP_PER_PASSAGE,
) -> list[tuple[str, int]]:
    """Counterparts that pass the combination rule, ignoring declarations. Used for measurement."""
    matches = _Matcher(conn).combined(body_hash, methods, limit)
    return [(match.other, match.score) for match in matches]


# --------------------------------------------------------------------------- documents and declarations

@dataclass
class _Estate:
    """The captured files of the latest scan, held in memory for path resolution."""

    items: dict[tuple[int, str], sqlite3.Row]
    roots: dict[int, sqlite3.Row]
    paths_by_blob: dict[str, list[tuple[int, str]]] = field(default_factory=dict)
    kinds_by_blob: dict[str, set[str]] = field(default_factory=dict)

    @classmethod
    def load(cls, conn: sqlite3.Connection, scan_id: int) -> "_Estate":
        rows = conn.execute(
            "SELECT root_id, path, state, kind, sha256 FROM item WHERE scan_id = ?"
            " ORDER BY root_id, path", (scan_id,)
        ).fetchall()
        roots = conn.execute("SELECT root_id, path, label FROM root ORDER BY root_id").fetchall()
        estate = cls({(row["root_id"], row["path"]): row for row in rows},
                     {row["root_id"]: row for row in roots})
        for row in estate.captured():
            place = (row["root_id"], row["path"])
            estate.paths_by_blob.setdefault(row["sha256"], []).append(place)
            estate.kinds_by_blob.setdefault(row["sha256"], set()).add(row["kind"])
        return estate

    def captured(self, kind: str | None = None) -> list[sqlite3.Row]:
        return [
            row for row in self.items.values()
            if row["state"] == "captured" and row["sha256"] and kind in (None, row["kind"])
        ]

    def places(self, blob: str) -> list[dict]:
        """Paths of a blob, in the form used inside evidence records."""
        return [{"root_id": r, "path": p} for r, p in self.paths_by_blob.get(blob, [])]


@dataclass
class _Declared:
    """What owners declared: exact pairs of blobs, and rules covering sets of blobs."""

    pairs: set[tuple[str, str]] = field(default_factory=set)
    groups: list[tuple[set[str], set[str]]] = field(default_factory=list)

    def is_from(self, derived: str, source: str) -> bool:
        if (derived, source) in self.pairs:
            return True
        return any(derived in left and source in right for left, right in self.groups)

    def any_from(self, derived: Iterable[str], sources: Iterable[str]) -> bool:
        sources = tuple(sources)
        return any(self.is_from(d, s) for d in derived for s in sources)


def front_matter_sources(text: str) -> list[tuple[str, str]]:
    """``(key, value)`` for each declared source in a leading ``---`` block.

    Reads plain scalars, ``[a, b]`` lists (also over several lines) and ``- a`` lists.
    Anything else is returned as written, so that it is reported as unresolvable.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return []
    end = next((n for n, line in enumerate(lines[1:], 1) if line.strip() in ("---", "...")), None)
    if end is None:
        return []
    raw_values: dict[str, str] = {}
    key = ""
    for line in lines[1:end]:
        top_level = re.match(r"([A-Za-z_][\w-]*)\s*:(?:\s+(.*))?$", line)
        if top_level:
            key = top_level.group(1)
            raw_values[key] = top_level.group(2) or ""
        elif key and line.strip() and not line.lstrip().startswith("#"):
            raw_values[key] += "\n" + line.strip()
    found = []
    for key in SOURCE_KEYS:
        found.extend((key, value) for value in _yaml_values(raw_values.get(key, "")))
    return found


def _yaml_values(raw: str) -> list[str]:
    """Split the raw text of one front matter key into its string values."""
    lines = [re.sub(r"(^|\s)#.*$", "", line).strip() for line in raw.splitlines()]
    joined = " ".join(line for line in lines if line)
    if joined.startswith("["):
        parts = re.findall(r'\s*("[^"]*"|\'[^\']*\'|[^,\[\]\s][^,\[\]]*)', joined)
    elif any(line.startswith("- ") for line in lines):
        parts = [line[2:] if line.startswith("- ") else line for line in lines]
    else:
        parts = [joined]
    values = [part.strip().strip("\"'").strip() for part in parts]
    return [value for value in values if value and value not in ("null", "~", "|", ">")]


def _resolve_source(
    estate: _Estate, root_id: int, doc_path: str, value: str
) -> tuple[sqlite3.Row | None, str]:
    """Find the item a declared source names. Returns ``(item, how)`` or ``(None, reason)``.

    Order: relative to the same root, then to the document's folder and each folder above it,
    then to the other roots. A value matching several other roots is ambiguous, not guessed.
    """
    if re.match(r"[A-Za-z][A-Za-z0-9+.-]+://", value):
        return None, "external address, not a captured file"
    path = value.replace("\\", "/").split("#", 1)[0]
    for root in estate.roots.values():
        prefix = root["path"].rstrip("/") + "/"
        if path.lower().startswith(prefix.lower()):
            item = estate.items.get((root["root_id"], path[len(prefix):]))
            return _captured_or_reason(item, "absolute path")
    folder = posixpath.dirname(doc_path)
    bases = [""]
    while folder:
        bases.append(folder)
        folder = posixpath.dirname(folder)
    for base in bases:
        relative = posixpath.normpath(posixpath.join(base, path.lstrip("/")))
        item = estate.items.get((root_id, relative))
        if item is not None:
            how = "same root" if not base else f"relative to {base}"
            return _captured_or_reason(item, how)
    above = _resolve_above_root(estate, root_id, path)
    if above is not None:
        return _captured_or_reason(above, "relative to a folder above the document's root")
    relative = posixpath.normpath(path.lstrip("/"))
    others = []
    for other_id, root in estate.roots.items():
        if other_id == root_id:
            continue
        without_label = relative.removeprefix(root["label"] + "/")
        item = estate.items.get((other_id, relative)) or estate.items.get((other_id, without_label))
        if item is None:
            item = _after_root_segment(estate, other_id, root["label"], relative)
        if item is not None:
            others.append(item)
    if len(others) > 1:
        return None, f"ambiguous: found in {len(others)} other roots"
    if others:
        return _captured_or_reason(others[0], "other root")
    return None, "no such file in any scanned root"


def _after_root_segment(estate: _Estate, other_id: int, label: str, relative: str) -> sqlite3.Row | None:
    """Resolve ``repos/<root name>/path`` when ``<root name>`` is a scanned root kept elsewhere.

    A wiki names its sources by the layout its authors had, for example
    ``repos/gate-keeper/CODEOWNERS``. Where the wiki and the repositories are separate
    checkouts, no folder above the wiki holds ``repos/``. The path still names the root: one
    of its folders equals the root's name, and what follows is a file of that root. Only a
    whole folder name counts, and a path matching several roots stays ambiguous for the caller.
    Added by the lead before freeze 2, on the development estate.
    """
    if not label:
        return None
    segments = relative.split("/")
    for n, segment in enumerate(segments[:-1]):
        if segment == label:
            item = estate.items.get((other_id, "/".join(segments[n + 1:])))
            if item is not None:
                return item
    return None


#: How many folders above a document's root a declared source path may start from.
_LEVELS_ABOVE_ROOT = 3


def _resolve_above_root(estate: _Estate, root_id: int, path: str) -> sqlite3.Row | None:
    """Resolve a declared source written relative to a folder above the document's root.

    A wiki kept beside the repositories it describes names its sources as
    ``repos/<repository>/services/x/README.md``. That path is relative to the folder that
    holds both the wiki root and the repository roots, so it is tried against each folder
    above the document's root and matched to whichever scanned root contains the result.
    Added by the lead at integration: without it, such declarations were reported as
    unresolved and every finding fell back to inferred links.
    """
    base = posixpath.dirname(estate.roots[root_id]["path"].rstrip("/"))
    for _ in range(_LEVELS_ABOVE_ROOT):
        if not base or base.endswith(":"):
            break
        absolute = posixpath.normpath(posixpath.join(base, path.lstrip("/")))
        for other_id, root in estate.roots.items():
            prefix = root["path"].rstrip("/") + "/"
            if absolute.lower().startswith(prefix.lower()):
                item = estate.items.get((other_id, absolute[len(prefix):]))
                if item is not None:
                    return item
        parent = posixpath.dirname(base)
        if parent == base:
            break
        base = parent
    return None


def _captured_or_reason(item: sqlite3.Row | None, how: str) -> tuple[sqlite3.Row | None, str]:
    if item is None:
        return None, "no such file in any scanned root"
    if item["state"] != "captured":
        return None, f"file exists but was not captured (state {item['state']})"
    return item, how


def _glob_regex(pattern: str) -> re.Pattern[str]:
    """Path glob: ``*`` and ``?`` stay within one folder, ``**`` spans folders."""
    translated = ""
    for token in re.findall(r"\*\*/|\*\*|\*|\?|[^*?]+", pattern.replace("\\", "/")):
        wildcard = {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*", "?": "[^/]"}
        translated += wildcard.get(token, re.escape(token))
    return re.compile(translated + r"\Z")


# --------------------------------------------------------------------------- links

@dataclass
class _LinkSet:
    """Links wanted after this run, keyed like the table's uniqueness rule."""

    rows: dict[tuple[str, str, str, str, str], tuple[str, str, int, str]] = field(
        default_factory=dict
    )

    def add(self, *, level: str, a: str, b: str, relation: str, detector: str,
            direction: str = "unknown", basis: str = "inferred", score: int = 1000,
            evidence: dict) -> None:
        """Keep one link; the first one added for a key wins."""
        key = (level, a, b, relation, detector)
        self.rows.setdefault(key, (direction, basis, score, store.canonical_json(evidence)))

    def save(self, conn: sqlite3.Connection) -> None:
        """Make the stored links of this module equal to this set, keeping unchanged rows."""
        marks = ", ".join("?" for _ in DETECTORS)
        existing = {
            tuple(row)[1:6]: (row["link_id"], tuple(row)[6:])
            for row in conn.execute(
                "SELECT link_id, level, a_id, b_id, relation, detector,"
                f" direction, basis, score_milli, evidence_json FROM link WHERE detector IN ({marks})",
                DETECTORS,
            )
        }
        for key, (link_id, values) in existing.items():
            if key not in self.rows:
                conn.execute("DELETE FROM link WHERE link_id = ?", (link_id,))
            elif self.rows[key] != values:
                conn.execute(
                    "UPDATE link SET direction = ?, basis = ?, score_milli = ?, evidence_json = ?"
                    " WHERE link_id = ?", (*self.rows[key], link_id)
                )
        conn.executemany(
            "INSERT INTO link(level, a_id, b_id, relation, detector,"
            " direction, basis, score_milli, evidence_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(*key, *values) for key, values in self.rows.items() if key not in existing],
        )


def propose_links(conn: sqlite3.Connection, methods: tuple[str, ...] = METHODS) -> dict:
    """Write declared and inferred links for the latest finished scan and return a summary.

    After a run, this module's rows in ``link`` describe the latest scan only: links of
    vanished or changed text are removed. ``unresolved`` in the summary (also kept in
    ``pairing_unresolved``) lists declared sources that could not be linked, and why.
    """
    unknown = [method for method in methods if method not in METHODS]
    if unknown:
        raise ValueError(f"unknown pairing methods {unknown}; expected a subset of {METHODS}")
    matcher = _Matcher(conn)
    if matcher.scan_id is None:
        return {**_summary(conn), "unchanged": False, "note": "no finished scan"}
    fingerprint = _fingerprint(conn, matcher.scan_id, methods)
    if _get_state(conn, "fingerprint") == fingerprint:
        return {**_summary(conn), "unchanged": True}

    cache_size = conn.execute("PRAGMA cache_size").fetchone()[0]
    conn.execute(f"PRAGMA cache_size = -{CACHE_KIB}")
    try:
        _recompute(conn, matcher, methods)
    finally:
        conn.execute(f"PRAGMA cache_size = {cache_size}")
    _set_state(conn, "fingerprint", _fingerprint(conn, matcher.scan_id, methods))
    return {**_summary(conn), "unchanged": False}


def _recompute(conn: sqlite3.Connection, matcher: _Matcher, methods: tuple[str, ...]) -> None:
    """Work out every link of the latest scan and store the difference."""
    estate = _Estate.load(conn, matcher.scan_id)
    links = _LinkSet()
    conn.execute("DELETE FROM pairing_unresolved")
    declared = _Declared()
    _front_matter_links(conn, estate, declared, links)
    _declaration_links(conn, estate, declared, links)
    _markdown_links(conn, estate, links)
    _same_blob_links(estate, links)
    passage_pairs = _passage_links(matcher, estate, declared, methods, links)
    _document_links(matcher, estate, declared, passage_pairs, links)
    links.save(conn)


#: Identifiers are folded before they are summed. A plain SUM over large identifiers overflowed
#: SQLite's 64-bit integers on the first real repository of a thousand files (2026-12-23).
_FOLD = 1_000_003


def _fingerprint(conn: sqlite3.Connection, scan_id: int, methods: tuple[str, ...]) -> str:
    """Digest of everything the links depend on, including this module's stored links."""
    def numbers(sql: str) -> list[int]:
        return [int(value or 0) for value in conn.execute(sql).fetchone()]

    marks = ", ".join(f"'{name}'" for name in DETECTORS)
    manifest = conn.execute(
        "SELECT manifest_digest FROM scan WHERE scan_id = ?", (scan_id,)
    ).fetchone()[0]
    return store.digest({
        "rule": RULE_VERSION,
        "methods": sorted(methods),
        "scan": manifest or f"scan {scan_id}",
        "sketch": numbers("SELECT COUNT(*), MAX(rowid) FROM sketch"),
        "atom": numbers("SELECT COUNT(*), MAX(atom_id) FROM atom"),
        "map": numbers(f"SELECT COUNT(*), SUM(node_id % {_FOLD}), SUM(start % {_FOLD}) FROM map_mention"),
        "declaration": [list(row) for row in conn.execute("SELECT * FROM declaration ORDER BY 1")],
        "link": numbers(f"SELECT COUNT(*), SUM(link_id % {_FOLD}) FROM link WHERE detector IN ({marks})"),
    })


def _summary(conn: sqlite3.Connection) -> dict:
    """Counts of this module's links, read back from the table."""
    counts = {
        row[0]: row[1]
        for row in conn.execute("SELECT detector, COUNT(*) FROM link GROUP BY detector")
    }
    unresolved = conn.execute(
        "SELECT root_id, path, key, value, reason FROM pairing_unresolved ORDER BY 1, 2, 3, 4"
    )
    return {
        "declared": counts.get(DETECTOR_FRONT_MATTER, 0) + counts.get(DETECTOR_DECLARATION, 0),
        "inferred_passage": counts.get(DETECTOR_PASSAGE, 0),
        "inferred_doc": counts.get(DETECTOR_DOC, 0),
        "exact_copy": counts.get(DETECTOR_BLOB, 0),
        "cites": counts.get(DETECTOR_CITES, 0),
        "unresolved": [dict(row) for row in unresolved],
    }


def _doc_text(conn: sqlite3.Connection, blob: str) -> str:
    row = conn.execute(
        "SELECT text FROM doc_text WHERE sha256 = ? ORDER BY doc_text_id DESC LIMIT 1", (blob,)
    ).fetchone()
    return "" if row is None else row[0]


def _report_unresolved(
    conn: sqlite3.Connection, root_id: int | None, path: str, key: str, value: str, reason: str
) -> None:
    conn.execute(
        "INSERT INTO pairing_unresolved(root_id, path, key, value, reason) VALUES (?, ?, ?, ?, ?)",
        (root_id, path, key, value, reason),
    )


def _front_matter_links(
    conn: sqlite3.Connection, estate: _Estate, declared: _Declared, links: _LinkSet
) -> None:
    """Links from ``derived_from`` and similar front matter keys."""
    for doc in estate.captured("doc"):
        for key, value in front_matter_sources(_doc_text(conn, doc["sha256"])):
            source, how = _resolve_source(estate, doc["root_id"], doc["path"], value)
            if source is not None and source["sha256"] == doc["sha256"]:
                source, how = None, "names the document itself or an identical copy"
            if source is None:
                _report_unresolved(conn, doc["root_id"], doc["path"], key, value, how)
                continue
            declared.pairs.add((doc["sha256"], source["sha256"]))
            evidence = {
                "rule": "declaration", "declared_by": "front_matter", "key": key, "value": value,
                "resolved_by": how,
                "derived": {"root_id": doc["root_id"], "path": doc["path"]},
                "source": {"root_id": source["root_id"], "path": source["path"]},
            }
            links.add(level="doc", a=doc["sha256"], b=source["sha256"],
                      relation="declared_source", detector=DETECTOR_FRONT_MATTER,
                      direction="a_from_b", basis="declared", evidence=evidence)


def _declaration_links(
    conn: sqlite3.Connection, estate: _Estate, declared: _Declared, links: _LinkSet
) -> None:
    """Links from ``declaration`` rows that say where the sources of derived files live."""
    rows = conn.execute(
        "SELECT * FROM declaration WHERE origin = 'declared_derived' AND source_glob <> ''"
        " ORDER BY decl_id"
    ).fetchall()
    captured = estate.captured()
    for row in rows:
        pattern = _glob_regex(row["pattern"])
        source_pattern = _glob_regex(row["source_glob"])
        source_items = [item for item in captured if source_pattern.match(item["path"])]
        for root_id in estate.roots:
            if row["root_id"] not in (None, root_id):
                continue
            derived = [i for i in captured if i["root_id"] == root_id and pattern.match(i["path"])]
            if not derived:
                continue
            same_root = [item for item in source_items if item["root_id"] == root_id]
            _link_declared_group(conn, row, root_id, derived, same_root or source_items,
                                 declared, links)


def _link_declared_group(
    conn: sqlite3.Connection, row: sqlite3.Row, root_id: int,
    derived: list[sqlite3.Row], sources: list[sqlite3.Row],
    declared: _Declared, links: _LinkSet,
) -> None:
    """Record one declaration for one root: always as evidence, as links when it is specific."""
    def report(reason: str) -> None:
        _report_unresolved(conn, root_id, row["pattern"], "source_glob", row["source_glob"], reason)

    if not sources:
        report("matches no captured file")
        return
    declared.groups.append(({i["sha256"] for i in derived}, {i["sha256"] for i in sources}))
    if len(sources) > MAX_GLOB_SOURCES:
        report(f"matches {len(sources)} files; used as direction evidence, not linked one by one")
        return
    for item in derived:
        for source in sources:
            if item["sha256"] == source["sha256"]:
                continue
            evidence = {
                "rule": "declaration", "declared_by": row["declared_by"],
                "decl_id": row["decl_id"], "source_glob": row["source_glob"],
                "sources_matched": len(sources),
                "derived": {"root_id": root_id, "path": item["path"]},
                "source": {"root_id": source["root_id"], "path": source["path"]},
            }
            links.add(level="doc", a=item["sha256"], b=source["sha256"],
                      relation="declared_source", detector=DETECTOR_DECLARATION,
                      direction="a_from_b", basis="declared", evidence=evidence)


_FENCE = re.compile(r"^(```|~~~).*?^\1", re.MULTILINE | re.DOTALL)
_MARKDOWN_TARGET = re.compile(r"\]\(\s*<?([^)\s>]+)>?[^)]*\)|^\s*\[[^\]]+\]:\s*<?([^\s>]+)", re.MULTILINE)


def _markdown_links(conn: sqlite3.Connection, estate: _Estate, links: _LinkSet) -> None:
    """``cites`` links (a cites b). A citation says nothing about derivation."""
    for doc in estate.captured("doc"):
        text = _FENCE.sub("", _doc_text(conn, doc["sha256"]))
        for match in _MARKDOWN_TARGET.finditer(text):
            target = unquote(match.group(1) or match.group(2)).split("#", 1)[0]
            if not target or re.match(r"[A-Za-z][A-Za-z0-9+.-]+:", target):
                continue
            base = "" if target.startswith("/") else posixpath.dirname(doc["path"])
            path = posixpath.normpath(posixpath.join(base, target.lstrip("/")))
            item = estate.items.get((doc["root_id"], path))
            if item is None or item["state"] != "captured" or item["sha256"] == doc["sha256"]:
                continue
            evidence = {
                "rule": "markdown_link", "target": target,
                "citing": {"root_id": doc["root_id"], "path": doc["path"]},
                "cited": {"root_id": item["root_id"], "path": item["path"]},
            }
            links.add(level="doc", a=doc["sha256"], b=item["sha256"], relation="cites",
                      detector=DETECTOR_CITES, evidence=evidence)


def _same_blob_links(estate: _Estate, links: _LinkSet) -> None:
    """One ``exact_copy`` row per blob found at several paths. Both ends are that blob."""
    for blob, places in estate.paths_by_blob.items():
        if len(places) > 1:
            evidence = {"rule": "same_bytes", "paths": estate.places(blob)}
            links.add(level="doc", a=blob, b=blob, relation="exact_copy",
                      detector=DETECTOR_BLOB, evidence=evidence)


@dataclass(frozen=True)
class _PassagePair:
    """A kept passage link, used again for document links."""

    left: str
    right: str
    relation: str
    score: int


def _orient(
    left: str, right: str, left_kinds: Iterable[str], right_kinds: Iterable[str],
    left_from_right: bool, right_from_left: bool,
) -> tuple[str, str, str, str]:
    """Order two ends as ``(a, b, direction, rule)``; the derived end comes first when known.

    Evidence for direction is a declaration, or that exactly one end is machine-readable
    truth or code. Anything else, including contradicting declarations, stays unknown.
    """
    if left_from_right != right_from_left:
        a, b = (left, right) if left_from_right else (right, left)
        return a, b, "a_from_b", "declaration"
    left_is_prose = set(left_kinds) == {"doc"}
    right_is_prose = set(right_kinds) == {"doc"}
    if left_is_prose and "doc" not in right_kinds:
        return left, right, "a_from_b", "source_kind"
    if right_is_prose and "doc" not in left_kinds:
        return right, left, "a_from_b", "source_kind"
    return min(left, right), max(left, right), "unknown", "none"


def _passage_links(
    matcher: _Matcher, estate: _Estate, declared: _Declared,
    methods: tuple[str, ...], links: _LinkSet,
) -> list[_PassagePair]:
    """Query every prose passage and record the pairs that pass the combination rule."""
    def is_declared(own: str, other: str) -> bool:
        own_docs, other_docs = matcher.info(own).docs, matcher.info(other).docs
        return declared.any_from(own_docs, other_docs) or declared.any_from(other_docs, own_docs)

    best: dict[tuple[str, str], _Match] = {}
    for body_hash in _prose_bodies(matcher):
        if not matcher.takes_part(body_hash):
            continue
        for match in matcher.combined(body_hash, methods, TOP_PER_PASSAGE, is_declared):
            key = (min(body_hash, match.other), max(body_hash, match.other))
            if key not in best or match.score > best[key].score:
                best[key] = match   # the pair may be found from both sides; keep the stronger view

    pairs = []
    for (left, right), match in best.items():
        shared = sorted(set(matcher.values_of(left)) & set(matcher.values_of(right)))
        pairs.append(_add_passage_link(matcher, declared, left, right, match, shared, links))
    return pairs


def _add_passage_link(
    matcher: _Matcher, declared: _Declared, left: str, right: str,
    match: _Match, shared: list[tuple[str, str]], links: _LinkSet,
) -> _PassagePair:
    """Record one inferred passage link with its evidence."""
    near_copy = match.by_method.get("sketch", 0) >= ALONE["sketch"] or not shared
    relation = "near_copy" if near_copy else "shares_values"
    left_info, right_info = matcher.info(left), matcher.info(right)
    a, b, direction, rule = _orient(
        left, right, left_info.kinds, right_info.kinds,
        declared.any_from(left_info.docs, right_info.docs),
        declared.any_from(right_info.docs, left_info.docs),
    )
    evidence = {
        "rule": rule,
        "kept_because": match.reason,
        "methods": match.by_method,
        "shared_values": [{"type": kind, "norm": norm} for kind, norm in shared[:20]],
        "shared_value_count": len(shared),
    }
    links.add(level="passage", a=a, b=b, relation=relation, detector=DETECTOR_PASSAGE,
              direction=direction, score=match.score, evidence=evidence)
    return _PassagePair(left, right, relation, match.score)


def _prose_bodies(matcher: _Matcher) -> list[str]:
    """Distinct bodies of current documents of kind ``doc``; sources and code are only targets."""
    rows = matcher.conn.execute(
        "SELECT DISTINCT p.body_hash FROM item i JOIN doc_text d ON d.sha256 = i.sha256"
        " JOIN passage p ON p.doc_text_id = d.doc_text_id"
        " WHERE i.scan_id = ? AND i.state = 'captured' AND i.kind = 'doc'"
        f" AND p.kind NOT IN {STRUCTURAL_KINDS} ORDER BY p.body_hash", (matcher.scan_id,)
    )
    return [row[0] for row in rows]


def _identical_passages(matcher: _Matcher) -> list[str]:
    """Non-boilerplate prose bodies of at least eight words found in several documents."""
    found = []
    for body_hash in _prose_bodies(matcher):
        if len(matcher.info(body_hash).docs) < 2 or not matcher.takes_part(body_hash):
            continue
        text = store.get_body(matcher.conn, body_hash) or ""
        if _is_long_enough(text):
            found.append(body_hash)
    return found


def _content_passages(matcher: _Matcher, blob: str) -> int:
    """Number of distinct content passages in a document."""
    return matcher.conn.execute(
        "SELECT COUNT(DISTINCT p.body_hash) FROM passage p"
        " JOIN doc_text d ON d.doc_text_id = p.doc_text_id"
        f" WHERE d.sha256 = ? AND p.kind NOT IN {STRUCTURAL_KINDS}", (blob,)
    ).fetchone()[0]


def _document_links(
    matcher: _Matcher, estate: _Estate, declared: _Declared,
    passage_pairs: list[_PassagePair], links: _LinkSet,
) -> None:
    """Aggregate passage links into document links.

    Two documents are linked when at least two passage pairs connect them (identical passages
    count), or one pair with a combined score of ``DOC_LINK_SINGLE_SCORE`` or more. The score is
    the share of the smaller document's passages that take part.
    """
    support: dict[tuple[str, str], list[_PassagePair]] = defaultdict(list)
    for pair in passage_pairs:
        for left_doc in matcher.info(pair.left).docs:
            for right_doc in matcher.info(pair.right).docs:
                key = (min(left_doc, right_doc), max(left_doc, right_doc))
                support[key].append(pair)
    for body_hash in _identical_passages(matcher):
        same = _PassagePair(body_hash, body_hash, "near_copy", 1000)
        docs = sorted(matcher.info(body_hash).docs)
        for position, left_doc in enumerate(docs):
            for right_doc in docs[position + 1:]:
                support[(left_doc, right_doc)].append(same)

    for (left, right), pairs in support.items():
        left_kinds, right_kinds = estate.kinds_by_blob[left], estate.kinds_by_blob[right]
        if "doc" not in left_kinds | right_kinds:
            continue
        strongest = max(pair.score for pair in pairs)
        if len(pairs) < 2 and strongest < DOC_LINK_SINGLE_SCORE:
            continue
        a, b, direction, rule = _orient(
            left, right, left_kinds, right_kinds,
            declared.is_from(left, right), declared.is_from(right, left),
        )
        relations = Counter(pair.relation for pair in pairs)
        near = relations["near_copy"] >= relations["shares_values"]
        smaller = min(_content_passages(matcher, left), _content_passages(matcher, right))
        examples = sorted(pairs, key=lambda pair: (-pair.score, pair.left, pair.right))[:5]
        evidence = {
            "rule": rule,
            "passage_pairs": len(pairs),
            "identical_passages": sum(pair.left == pair.right for pair in pairs),
            "smaller_document_passages": smaller,
            "examples": [[pair.left, pair.right] for pair in examples],
        }
        links.add(level="doc", a=a, b=b, relation="near_copy" if near else "shares_values",
                  detector=DETECTOR_DOC, direction=direction,
                  score=min(1000, 1000 * len(pairs) // max(1, smaller)), evidence=evidence)
