"""The two ordinary retrievers: BM25 and dense embeddings, over one shared passage set.

    .venv-bench/Scripts/python.exe -m bench.retrieve tune                 compare settings, development only
    .venv-bench/Scripts/python.exe -m bench.retrieve run --track H --split dev
    .venv-bench/Scripts/python.exe -m bench.retrieve run                  every track and split

Track H has one passage per file; track V uses the dataset's own chunks. No language model is used.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

from bench.common import (ALL_SPLITS, DATA, TOP_K, TRACKS, arms_of, is_top1, kb_dir, kb_name, key_path, load_questions, read_json,
                          served_path, sha256_text, splits_of, write_json)
from bench.data import VERSIONQA, corpus_path

INDEX = DATA / "index"
DENSE_MODEL = "BAAI/bge-small-en-v1.5"      # MIT licence, 384 dimensions, run through ONNX by fastembed
#: The model card's instruction for short queries that search longer passages.
QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "
#: Words, keeping dotted versions such as 0.23.2 whole. The library's default pattern drops single digits.
TOKEN_PATTERN = r"(?u)\w+(?:\.\w+)*"
#: What is indexed for a passage; chosen with ``tune`` on development questions (see RUNBOOK.md).
INDEX_FIELDS = ("text", "label+text")
CHOSEN_FIELDS = "label+text"
PART_SIZE = 256
#: More threads are slower here when other programs keep the processor busy.
THREADS = 4
METHODS = ("bm25", "dense")


@dataclass(frozen=True)
class Passage:
    path: str           # relative to the knowledge base folder
    lines: str          # "first-last", 1-based
    front_matter: str   # the file's front matter as it stands, '' when there is none
    text: str
    label: str          # track H: the document title; track V: the path without its extension


# ---------------------------------------------------------------- passages

def split_front_matter(content: str) -> tuple[str, str]:
    """Front matter without its fences, and the rest."""
    match = re.match(r"---\n(.*?)\n---\n", content, re.S)
    return (match[1], content[match.end():]) if match else ("", content)


def read_text(path: Path) -> str:
    return path.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")


def file_passages(folder: Path) -> list[Passage]:
    """One passage per file, for track H."""
    passages = []
    for path in sorted(folder.glob("*.md")):
        content = read_text(path)
        front, body = split_front_matter(content)
        title = json.loads(re.search(r"^title: (.*)$", front, re.M)[1])
        first = content.count("\n", 0, len(content) - len(body.lstrip("\n"))) + 1
        body = body.strip("\n")
        passages.append(Passage(path.name, f"{first}-{first + body.count(chr(10))}", front, body, title))
    return passages


def locate(content: str, text: str, after: int) -> tuple[int, str]:
    """Where a chunk starts in its file, searching from the previous chunk's start, and its line range."""
    start = content.find(text, after)
    if start < 0:
        start = content.find(text)
    if start < 0:
        raise ValueError("a chunk does not occur in its file")
    lead = len(text) - len(text.lstrip("\n"))
    first = content.count("\n", 0, start + lead) + 1
    return start, f"{first}-{first + text.strip(chr(10)).count(chr(10))}"


def chunk_passages(folder: Path) -> list[Passage]:
    """The distributed chunks with their line ranges, for track V."""
    import pandas

    table = pandas.read_parquet(VERSIONQA / "chunks" / "chunks.parquet")
    passages = []
    for file_path, rows in table.sort_values(["file_path", "chunk_index"]).groupby("file_path"):
        path = corpus_path(file_path)
        content, start = read_text(folder / path), 0
        for text in rows["text"]:
            text = text.replace("\r\n", "\n")
            start, lines = locate(content, text, start)
            label = path.removesuffix(".md").replace("/", " ").replace("_", " ")
            passages.append(Passage(path, lines, "", text.strip("\n"), label))
    return passages


def estate_passages(folder: Path) -> list[Passage]:
    """Track D: the layer's own splitting of every file, for every arm, without blanks, headings and front matter.

    The label is the path and the headings above the passage; a heading alone answers nothing.
    """
    from kblayer.scan import file_kind
    from kblayer.split import split

    passages = []
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        kind, name = file_kind(path.name), path.relative_to(folder).as_posix()
        if kind == "other":
            continue
        content = read_text(path)
        front = split_front_matter(content)[0] if kind == "doc" else ""
        for span in split(content, kind, name):
            if span.kind not in ("blank", "heading", "frontmatter"):
                label = f"{name.rsplit('.', 1)[0].replace('/', ' ')} {span.heading_path}".strip()
                passages.append(Passage(name, f"{span.start_line}-{span.end_line}", front, span.text.strip("\n"), label))
    return passages


def load_passages(track: str, split: str) -> list[Passage]:
    folder = kb_dir(track, split)
    return {"H": file_passages, "V": chunk_passages, "D": estate_passages}[track](folder)


def indexed_texts(passages: list[Passage], fields: str) -> list[str]:
    return [p.text if fields == "text" else f"{p.label}\n{p.text}" for p in passages]


# ---------------------------------------------------------------- BM25

def bm25_search(texts: list[str], queries: list[str], cache: Path, k: int = TOP_K) -> list[list[int]]:
    """Library defaults (Lucene BM25, k1 1.5, b 0.75) with English stop words and stemming."""
    import bm25s
    import Stemmer

    options = {"stopwords": "en", "stemmer": Stemmer.Stemmer("english"), "token_pattern": TOKEN_PATTERN,
               "show_progress": False}
    if cache.exists():
        index = bm25s.BM25.load(str(cache))
    else:
        index = bm25s.BM25()
        index.index(bm25s.tokenize(texts, **options), show_progress=False)
        index.save(str(cache))
    found, _ = index.retrieve(bm25s.tokenize(queries, **options), k=k, show_progress=False)
    return [[int(i) for i in row] for row in found]


# ---------------------------------------------------------------- dense

_MODEL = None


def embed(texts: list[str]):
    """L2-normalised vectors, one row per text."""
    import numpy

    global _MODEL
    if _MODEL is None:
        from fastembed import TextEmbedding
        _MODEL = TextEmbedding(DENSE_MODEL, threads=THREADS)
    vectors = numpy.asarray(list(_MODEL.embed(texts, batch_size=16)), dtype="float32")
    return vectors / numpy.linalg.norm(vectors, axis=1, keepdims=True)


def embed_corpus(texts: list[str], cache: Path):
    """Embed a corpus in parts of similar length and keep each part, so an interrupted run continues."""
    import numpy

    parts = cache.with_suffix(".parts")
    parts.mkdir(parents=True, exist_ok=True)
    order = sorted(range(len(texts)), key=lambda i: (len(texts[i]), i))     # less padding within a batch
    rows = []
    for start in range(0, len(order), PART_SIZE):
        part = parts / f"{start:07d}.npy"
        if not part.exists():
            finished = embed([texts[i] for i in order[start:start + PART_SIZE]])
            numpy.save(part.with_suffix(".tmp.npy"), finished)
            part.with_suffix(".tmp.npy").replace(part)
            print(f"{cache.name}: {start + len(finished)} of {len(texts)} passages embedded", file=sys.stderr, flush=True)
        rows.append(numpy.load(part))
    matrix = numpy.empty((len(texts), rows[0].shape[1]), dtype="float32")
    matrix[order] = numpy.concatenate(rows)
    numpy.save(cache, matrix)
    shutil.rmtree(parts)
    return matrix


def dense_search(texts: list[str], queries: list[str], cache: Path, k: int = TOP_K,
                 instruction: str = QUERY_INSTRUCTION) -> list[list[int]]:
    """Exact cosine search. Ties fall to the earlier passage."""
    import numpy

    matrix = numpy.load(cache) if cache.exists() else embed_corpus(texts, cache)
    scores = embed([instruction + query for query in queries]) @ matrix.T
    return [[int(i) for i in numpy.argsort(-row, kind="stable")[:k]] for row in scores]


def search(method: str, passages: list[Passage], queries: list[str], name: str, fields: str = CHOSEN_FIELDS,
           **options) -> list[list[int]]:
    """Search with an index cached under a digest of the indexed texts, so a changed corpus is re-indexed."""
    texts = indexed_texts(passages, fields)
    digest = sha256_text(json.dumps([texts, TOKEN_PATTERN, DENSE_MODEL]))[:12]
    if method == "bm25":
        return bm25_search(texts, queries, INDEX / f"{name}-{digest}-bm25", **options)
    return dense_search(texts, queries, INDEX / f"{name}-{digest}-dense.npy", **options)


# ---------------------------------------------------------------- statistics without a language model

def top_five_statistics(key: list[dict], served: dict[str, list[dict]]) -> dict:
    """Track H: how often a question's current and outdated passages were served."""
    counts = {"questions": len(key), "current": 0, "outdated": 0, "both": 0, "only_outdated": 0, "neither": 0,
              "outdated_ranked_above_current": 0}
    for item in key:
        paths = [passage["path"] for passage in served[item["id"]]]
        old = {o["file"] for o in item["outdated"] if not o["same_text_as_current"]}
        current = item["current"]["file"] in paths
        outdated = any(path in old for path in paths)
        counts["current"] += current
        counts["outdated"] += outdated
        counts["both"] += current and outdated
        counts["only_outdated"] += outdated and not current
        counts["neither"] += not outdated and not current
        counts["outdated_ranked_above_current"] += current and outdated and (
            min(i for i, path in enumerate(paths) if path in old) < paths.index(item["current"]["file"]))
    return counts


VERSION_IN_QUESTION = re.compile(r"\b(?:go)?\d+(?:\.\d+)+\w*\b")


def named_version_served(questions: list[dict], served: dict[str, list[dict]]) -> dict:
    """Track V proxy: of questions naming one dotted version, how many got a passage from a file of it.

    File names write versions with or without dots, so both forms count. The dataset names no gold
    document, so this says nothing about whether the passage answers the question.
    """
    asked = hits = 0
    for question in questions:
        versions = set(VERSION_IN_QUESTION.findall(question["question"]))
        if len(versions) != 1:
            continue
        version = versions.pop().removeprefix("go")
        forms = {version, version.replace(".", "")}
        asked += 1
        hits += any(Path(p["path"]).stem.rsplit("_", 1)[-1].removeprefix("go") in forms
                    for p in served[question["id"]])
    return {"questions_naming_one_version": asked, "with_a_passage_from_that_version": hits}


def statistics(track: str, split: str, served: dict[str, list[dict]]) -> dict:
    if track == "H":
        return top_five_statistics(read_json(key_path(track, split)), served)
    if track == "D":
        from bench.estate import served_statistics
        return served_statistics(read_json(key_path(track, split)), served)
    return named_version_served(load_questions(track, split), served)


# ---------------------------------------------------------------- commands

def serve(passages: list[Passage], questions: list[dict], found: list[list[int]]) -> dict[str, list[dict]]:
    return {q["id"]: [asdict(passages[i]) for i in row] for q, row in zip(questions, found, strict=True)}


def run(track: str, split: str, methods: tuple[str, ...] = METHODS) -> dict:
    """Search and write what each retriever serves. A method whose arm is not registered for the split is left out."""
    if track == "D":
        return run_estate(split)
    methods = tuple(m for m in methods if f"R-{m}" in arms_of(track, split))
    passages, questions = load_passages(track, split), load_questions(track, split)
    queries, result = [q["question"] for q in questions], {}
    for method in methods:
        found = search(method, passages, queries, kb_name(track, split))
        if is_top1(split):
            found = [row[:1] for row in found]
        served = serve(passages, questions, found)
        write_json(served_path(track, split, f"R-{method}"), served)
        result[method] = statistics(track, split, served)
    return {"passages": len(passages), **result}


def run_estate(split: str) -> dict:
    """Track D: R-bm25 searches the wiki, S-bm25 the wiki and the repositories together."""
    everything, questions = load_passages("D", split), load_questions("D", split)
    wiki = [p for p in everything if p.path.startswith("wiki/")]
    result: dict = {}
    for arm, passages in (("R-bm25", wiki), ("S-bm25", everything)):
        found = search("bm25", passages, [q["question"] for q in questions], f"{kb_name('D', split)}-{arm}")
        served = serve(passages, questions, found)
        write_json(served_path("D", split, arm), served)
        result[arm] = {"passages": len(passages), **statistics("D", split, served)}
    return result


def tune() -> dict:
    """Compare what is indexed, on development questions only."""
    result = {}
    for track in ("H", "V"):
        passages, questions = load_passages(track, "dev"), load_questions(track, "dev")
        queries = [q["question"] for q in questions]
        for fields in INDEX_FIELDS:
            # Embedding the 21,052 chunks of track V takes hours on a CPU, so the dense choice rests on track H.
            for method in METHODS if track == "H" else ("bm25",):
                found = search(method, passages, queries, kb_name(track, "dev"), fields)
                result[f"{track} {method} {fields}"] = statistics(track, "dev", serve(passages, questions, found))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("tune", "run"))
    parser.add_argument("--track", choices=TRACKS)
    parser.add_argument("--method", choices=METHODS, nargs="+", default=METHODS)
    parser.add_argument("--split", choices=ALL_SPLITS)
    args = parser.parse_args()
    if args.action == "tune":
        result = tune()
        write_json(DATA / "retrieval-tuning.json", result)
    else:
        result = {}
        for track in [args.track] if args.track else TRACKS:
            for split in [args.split] if args.split else splits_of(track):
                result[f"{track}-{split}"] = run(track, split, tuple(args.method))
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
