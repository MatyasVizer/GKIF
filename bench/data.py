"""Download the two public datasets, draw the splits and build the knowledge base folders.

    .venv-bench/Scripts/python.exe -m bench.data download
    .venv-bench/Scripts/python.exe -m bench.data build            both tracks
    .venv-bench/Scripts/python.exe -m bench.data build --track H

The split rule is fixed in ``PREREGISTRATION.md``. Answers and labels go only to ``data/key``.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
from dataclasses import dataclass, field, replace
from pathlib import Path

from bench.common import (ALL_SPLITS, DATA, RAW, SPLIT_NAMES, TRACKS, file_digest, kb_dir, key_path, question_id,
                          questions_path, sha256_text, write_json)

#: Dataset repositories, pinned to the commit that was downloaded on 2026-12-23.
SOURCES = {
    "H": ("russwest404/HoH-QAs", "8f12fd356240fa9386d20346fe1e1f9b928d1b64", RAW / "hoh"),
    "V": ("VersionRAG/VersionQA-Software", "6b76a11a2337597adf555c2d953a0432b0d17634", RAW / "versionqa"),
}
HOH_FILE = RAW / "hoh" / "hoh_qas_240601_241201.parquet"
VERSIONQA = RAW / "versionqa"
CHUNK_PATH_PREFIX = "large_dataset/raw/"

DEV_PERCENT = 30
H_SIZES = {"dev": 100, "test": 200}
H_DISTRACTORS = 1_000
#: Control questions: the first distractor records, whose outdated passages are not in the folder.
H_CONTROLS = {"dev": 40, "test": 100}
V_TEST_PER_CATEGORY = 40
#: Every knowledge base file gets the same modification time, so that a listing reveals no order.
FIXED_MTIME = 1_735_689_600     # 2025-01-01T00:00:00Z


# ---------------------------------------------------------------- the split rule

def in_hash_order(questions: list[str]) -> list[str]:
    """Distinct question texts ordered by the SHA-256 of the text."""
    return sorted(set(questions), key=sha256_text)


def split_pools(questions: list[str]) -> tuple[list[str], list[str]]:
    """Development pool (the first 30%, rounded down) and held-out pool, each in hash order."""
    ordered = in_hash_order(questions)
    cut = len(ordered) * DEV_PERCENT // 100
    return ordered[:cut], ordered[cut:]


# ---------------------------------------------------------------- track H

@dataclass(frozen=True)
class Revision:
    """One evidence passage as it will stand in the knowledge base."""

    title: str
    date: str
    text: str
    answer: str = field(compare=False)

    def markdown(self) -> str:
        """The file's content: the permitted front matter fields and the passage. No date, no line for it."""
        title = json.dumps(self.title, ensure_ascii=False)
        dated = f"last_modified: {self.date}\n" if self.date else ""
        return f"---\ntitle: {title}\n{dated}---\n\n{self.text}\n"

    def file_name(self) -> str:
        """Named after a digest of the content, so the name says nothing about currency."""
        return sha256_text(self.markdown())[:16] + ".md"


@dataclass(frozen=True)
class HohRecord:
    question: str
    current: Revision
    outdated: tuple[Revision, ...]


def without_dates(record: HohRecord) -> HohRecord:
    """The record for the undated condition."""
    return replace(record, current=replace(record.current, date=""),
                   outdated=tuple(replace(old, date="") for old in record.outdated))


def _clean(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def hoh_record(row: dict) -> HohRecord:
    title = _clean(row["document"]["title"])
    current = Revision(title, str(row["last_modified_time"])[:10], _clean(row["evidence"]), row["answer"])
    outdated = tuple(Revision(title, str(old["last_modified_time"])[:10], _clean(old["evidence"]), old["answer"])
                     for old in (row["outdated_infos"] if row["outdated_infos"] is not None else ()))
    return HohRecord(row["question"], current, outdated)


def eligible(row: dict) -> bool:
    """At least one outdated evidence passage."""
    old = row["outdated_infos"]
    return old is not None and any(_clean(item["evidence"] or "") for item in old)


def one_record_per_question(records: list[HohRecord]) -> dict[str, HohRecord]:
    """The dataset repeats some question texts. The record whose content digest is lowest is kept."""
    chosen: dict[str, tuple[str, HohRecord]] = {}
    for record in records:
        rank = sha256_text(record.current.markdown() + "".join(o.markdown() for o in record.outdated))
        if record.question not in chosen or rank < chosen[record.question][0]:
            chosen[record.question] = (rank, record)
    return {question: record for question, (_, record) in chosen.items()}


def draw_hoh(records: dict[str, HohRecord], split: str, size: int, distractors: int
             ) -> tuple[list[HohRecord], list[HohRecord]]:
    """The questions of a split and its distractors, both from that split's own pool."""
    dev_pool, held_out = split_pools(list(records))
    pool = dev_pool if split == "dev" else held_out
    if len(pool) < size + distractors:
        raise SystemExit(f"track H {split}: the pool has {len(pool)} questions, {size + distractors} needed")
    chosen = [records[question] for question in pool[:size + distractors]]
    return chosen[:size], chosen[size:]


def write_kb(folder: Path, files: dict[str, str]) -> None:
    """Replace a knowledge base folder. Names are written in sorted order with one fixed time."""
    if folder.exists():
        shutil.rmtree(folder)
    for name in sorted(files):
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(files[name].encode("utf-8"))
        os.utime(path, (FIXED_MTIME, FIXED_MTIME))


def hoh_files(questions: list[HohRecord], distractors: list[HohRecord]) -> dict[str, str]:
    """File name to content. Identical passages of two records become one file."""
    revisions = [r for record in questions for r in (record.current, *record.outdated)]
    revisions += [record.current for record in distractors]
    files: dict[str, str] = {}
    for revision in revisions:
        name, content = revision.file_name(), revision.markdown()
        if files.setdefault(name, content) != content:
            raise ValueError(f"two passages share the file name {name}")
    return files


def hoh_key(questions: list[HohRecord]) -> list[dict]:
    """The scorer's key. Nothing the layer or an arm reads may contain any of it."""
    def entry(revision: Revision) -> dict:
        return {"file": revision.file_name(), "answer": revision.answer, "date": revision.date}
    return [{
        "id": question_id(record.question), "question": record.question, "title": record.current.title,
        "current": entry(record.current),
        "outdated": [{**entry(old), "same_text_as_current": old.text == record.current.text}
                     for old in record.outdated],
    } for record in questions]


def hoh_control_key(records: list[HohRecord], key: list[dict]) -> list[dict]:
    """Key of the control questions, leaving out any whose document also has an outdated passage here."""
    affected = {item["title"] for item in key}
    clean = [r for r in records if r.current.title not in affected]
    return [{**item, "outdated": [], "outdated_answers_not_in_the_folder": [o.answer for o in record.outdated]}
            for item, record in zip(hoh_key(clean), clean)]


def build_track_h() -> dict:
    import pandas

    rows = pandas.read_parquet(HOH_FILE).to_dict("records")
    usable = [hoh_record(row) for row in rows if eligible(row)]
    records = one_record_per_question(usable)
    summary: dict = {"records": len(rows), "eligible_records": len(usable), "distinct_questions": len(records)}
    for split in SPLIT_NAMES:
        questions, distractors = draw_hoh(records, split, H_SIZES[split], H_DISTRACTORS)
        summary[split] = write_hoh_split(split, questions, distractors, H_CONTROLS[split])
        summary[f"{split}-undated"] = write_hoh_split(
            f"{split}-undated", list(map(without_dates, questions)), list(map(without_dates, distractors)), H_CONTROLS[split])
    return summary


def write_hoh_split(split: str, questions: list[HohRecord], distractors: list[HohRecord], controls: int) -> dict:
    """The folder, the questions and the key of one split, and those of its control questions."""
    files, key = hoh_files(questions, distractors), hoh_key(questions)
    control = hoh_control_key(distractors[:controls], key)
    write_kb(kb_dir("H", split), files)
    for name, items in ((split, key), (f"{split}-control", control)):
        write_json(questions_path("H", name), [{"id": k["id"], "question": k["question"]} for k in items])
        write_json(key_path("H", name), items)
    old = [o for k in key for o in k["outdated"]]
    return {"questions": len(key), "control_questions": len(control), "distractors": len(distractors), "files": len(files),
            "outdated_passages": len(old),
            "outdated_passages_with_the_current_text": sum(o["same_text_as_current"] for o in old)}


# ---------------------------------------------------------------- track V

def corpus_path(chunk_file_path: str) -> str:
    """Path of a chunk's file inside the knowledge base, from the path the chunk table records."""
    if not chunk_file_path.startswith(CHUNK_PATH_PREFIX):
        raise ValueError(f"unexpected chunk path {chunk_file_path!r}")
    return chunk_file_path[len(CHUNK_PATH_PREFIX):]


def draw_versionqa(rows: list[dict], split: str) -> list[dict]:
    """Questions of a split. Repeated question texts are one question with every distinct gold answer."""
    golds: dict[str, dict[str, list[str]]] = {}
    for row in rows:
        answers = golds.setdefault(row["Type"], {}).setdefault(row["Question"], [])
        if row["Answer"] not in answers:
            answers.append(row["Answer"])
    drawn = []
    for category in sorted(golds):
        dev_pool, held_out = split_pools(list(golds[category]))
        chosen = dev_pool if split == "dev" else held_out[:V_TEST_PER_CATEGORY]
        drawn += [{"id": question_id(q), "question": q, "category": category, "golds": golds[category][q]}
                  for q in chosen]
    return sorted(drawn, key=lambda item: sha256_text(item["question"]))


def build_track_v() -> dict:
    import pandas

    source, target = VERSIONQA / "corpus", kb_dir("V", "dev")
    write_kb(target, {})
    for path in sorted(source.rglob("*.md")):
        copy = target / path.relative_to(source)
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, copy)
        os.utime(copy, (FIXED_MTIME, FIXED_MTIME))
    rows = pandas.read_parquet(VERSIONQA / "evaluation" / "evaluation_set.parquet").to_dict("records")
    summary: dict = {"rows": len(rows), "distinct_questions": len({r["Question"] for r in rows}),
                     "files": len(list(target.rglob("*.md")))}
    for split in SPLIT_NAMES:
        key = draw_versionqa(rows, split)
        write_json(questions_path("V", split), [{"id": k["id"], "question": k["question"]} for k in key])
        write_json(key_path("V", split), key)
        categories = sorted({k["category"] for k in key})
        summary[split] = {"questions": len(key), "with_several_gold_answers": sum(len(k["golds"]) > 1 for k in key),
                          "by_category": {c: sum(k["category"] == c for k in key) for c in categories}}
    return summary


# ---------------------------------------------------------------- commands

def download() -> None:
    from huggingface_hub import snapshot_download

    for repository, revision, folder in SOURCES.values():
        snapshot_download(repository, repo_type="dataset", revision=revision, local_dir=folder)
        print(f"{repository}@{revision[:12]} -> {folder}")


def split_digests() -> dict[str, str]:
    paths = [path(track, split) for track in TRACKS for split in ALL_SPLITS for path in (questions_path, key_path)]
    return {path.relative_to(DATA).as_posix(): file_digest(path) for path in dict.fromkeys(paths) if path.exists()}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("download", "build", "digests"))
    parser.add_argument("--track", choices=("H", "V"), help="track D is built by bench.estate")
    args = parser.parse_args()
    if args.action == "download":
        download()
        return 0
    if args.action == "build":
        builders = {"H": build_track_h, "V": build_track_v}
        for track in [args.track] if args.track else ("H", "V"):
            summary = builders[track]()
            write_json(DATA / f"build-{track}.json", summary)
            print(json.dumps({track: summary}, indent=1))
    print(json.dumps(split_digests(), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
