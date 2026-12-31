"""Paths, digests and small file helpers shared by the harness modules."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

BENCH = Path(__file__).resolve().parent
REPOSITORY = BENCH.parent
DATA = BENCH / "data"
RAW = DATA / "raw"
SPLITS = DATA / "splits"        # questions only: no answer, no category, no label
KEYS = DATA / "key"             # for the scorer only
SERVED = DATA / "served"        # what each arm shows for each question
STATE = DATA / "state"          # kblayer state directories
KB = BENCH / "kb"
RUNS = BENCH / "runs"
RESULTS = BENCH / "results"
TEMPLATES = BENCH / "templates"

TRACKS = ("H", "V", "D")
SPLIT_NAMES = ("dev", "test")
#: Track H only (deviation 7): the same questions on a copy of the folder without ``last_modified`` lines.
UNDATED_SPLITS = ("dev-undated", "test-undated")
#: Track H only (deviation 1): questions whose outdated passages are not in the knowledge base. They are
#: answered from the same folder as the split they belong to.
#: Track H only (deviation 8): the dated folder and questions with one passage served per question.
TOP1_SPLITS = ("dev-top1", "test-top1")
CONTROL_SPLITS = tuple(f"{split}-control" for split in SPLIT_NAMES + UNDATED_SPLITS + TOP1_SPLITS)
ALL_SPLITS = SPLIT_NAMES + UNDATED_SPLITS + TOP1_SPLITS + CONTROL_SPLITS
RETRIEVAL_ARMS = ("R-bm25", "R-dense", "R-prompt", "S-bm25", "G-notes", "G-find")
AGENTIC_ARMS = ("A-plain", "A-gov")
ARMS = RETRIEVAL_ARMS + AGENTIC_ARMS
#: The arms of the undated and the top-1 condition.
THREE_ARMS = ("R-bm25", "R-prompt", "G-notes")
DERIVED_ARMS = ("R-bm25", "R-prompt", "S-bm25", "G-notes")
#: Verdicts of the layer that count as an alert about the material served.
PROBLEM_VERDICTS = ("STALE", "CONTESTED", "DIFFERS_FROM_SOURCE")
TOP_K = 5


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def question_id(question: str) -> str:
    """An id that says nothing about track, split or category."""
    return "Q" + sha256_text(question)[:10]


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, ensure_ascii=False, indent=1) + "\n"
    path.write_bytes(text.encode("utf-8"))


def splits_of(track: str) -> tuple[str, ...]:
    return ALL_SPLITS if track == "H" else SPLIT_NAMES


def is_undated(split: str) -> bool:
    return split.removesuffix("-control") in UNDATED_SPLITS


def is_top1(split: str) -> bool:
    return split.removesuffix("-control") in TOP1_SPLITS


def source_split(split: str) -> str:
    """The split whose questions, key and folder are used. The top-1 condition has none of its own."""
    return split.replace("-top1", "")


def arms_of(track: str, split: str) -> tuple[str, ...]:
    """The arms registered for a split."""
    if track == "D":
        return DERIVED_ARMS
    if is_undated(split) or is_top1(split):
        return THREE_ARMS
    return tuple(arm for arm in ARMS if arm != "S-bm25")


def kb_dir(track: str, split: str) -> Path:
    """Track H has one knowledge base per split, track V one corpus for both, track D one estate per split."""
    if track != "H" and split not in SPLIT_NAMES:
        raise SystemExit(f"track {track} has no split {split!r}; only track H has conditions and control splits")
    if track == "V":
        return KB / "versionqa"
    if track == "D":
        return KB / f"estate-{split}"
    return KB / f"hoh-{source_split(split).removesuffix('-control')}"


def layer_roots(track: str, split: str) -> list[Path]:
    """What the layer scans: the folder, or for track D the wiki and every repository as roots of their own."""
    folder = kb_dir(track, split)
    if track != "D":
        return [folder]
    return [folder / "wiki", *sorted(path for path in (folder / "repos").iterdir() if path.is_dir())]


def kb_name(track: str, split: str) -> str:
    return kb_dir(track, split).name


def questions_path(track: str, split: str) -> Path:
    return SPLITS / f"{track}-{source_split(split)}.json"


def key_path(track: str, split: str) -> Path:
    return KEYS / f"{track}-{source_split(split)}.json"


def served_path(track: str, split: str, arm: str) -> Path:
    return SERVED / track / split / f"{arm}.json"


def hints_path(track: str, split: str) -> Path:
    """What the layer's lookup said about a version named in a question, by question id."""
    return SERVED / track / split / "G-find.version-hints.json"


def load_questions(track: str, split: str) -> list[dict]:
    """``[{"id", "question"}]`` in hash order."""
    return read_json(questions_path(track, split))
