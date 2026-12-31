---
id: BENCH-DATA
type: reference
title: "Benchmark data: sources, schemas, licences and split digests"
status: draft
date: 2026-12-23
owner: maintainer
author_kind: agent
---

# Benchmark data

Everything here was read from the downloaded files on 2026-12-23 with `bench/data.py` and pandas `[verified]`, unless marked otherwise. Downloads are pinned to a commit in `bench/data.py`.

| Track | Dataset | Commit | Size | Licence |
|---|---|---|---|---|
| H | `russwest404/HoH-QAs` | `8f12fd35` | 3 files, 29.0 MB | Apache-2.0 for the authors' part. The passages are Wikipedia text, typically CC BY-SA 4.0 (dataset card) |
| V | `VersionRAG/VersionQA-Software` | `6b76a11a` | 895 files, 24.7 MB | Mixed open source, listed per file in its `LICENSES.md`. Questions, gold answers and chunks CC BY 4.0. Java and MySQL notes are Oracle documentation under Oracle's own terms (dataset's note) |

None of this data is committed: `bench/data/`, `bench/kb/` and `bench/runs/` are ignored by git. Passing briefs or workspaces on to others would redistribute these texts under the licences above.

## Track H: schema

One Parquet file, 111,972 rows, no missing values.

| Field | Type | Note |
|---|---|---|
| `question`, `answer`, `evidence` | string | `evidence` is one or a few sentences: median 120 characters, longest 1,603 |
| `last_modified_time` | timestamp | A monthly snapshot date (2024-06-01 to 2024-12-01), not the moment of the edit |
| `outdated_infos` | list of {`answer`, `evidence`, `last_modified_time`} | Dates are strings here. 1 to 6 per record; 106,501 records have one. Every one is older than the current passage |
| `document` | {`id`, `title`} | 90,571 distinct pages |

What matters for the benchmark:

- **Every record has an outdated passage**, so the pre-registered filter removes nothing.
- **2,205 rows repeat an earlier question text**, often about another page or with another answer. One record per question text is kept (109,767).
- 1,513 of 118,774 outdated passages have the same text as the current one, and 1,829 the same answer. In the splits: one such passage (test); it does not count as outdated.
- Questions and answers were made by the dataset's authors with a language model pipeline (dataset card).

## Track V: schema

- `corpus/`: 882 Markdown files, `corpus/<changelog|docs>/<project>/.../<name>_<version>.md`. The version is in the file name, often without dots (`mysql_8030.md`), sometimes a name (`humble`).
- `chunks/chunks.parquet`: 21,052 rows; `chunk_id`, `doc_type`, `category` (project), `document`, `version_raw`, `chunk_index` (integer), `text`, `file_path`. `file_path` starts with `large_dataset/raw/` where the corpus has `corpus/`. Every chunk occurs word for word in its file. Median length 973 characters.
- `evaluation/evaluation_set.parquet`: 869 rows with **three fields only: `Type`, `Question`, `Answer`**. Nothing names the relevant document, version or chunk.

| `Type` | Rows | Distinct questions | Development | Test |
|---|---|---|---|---|
| Change Retrieval (e) | 149 | 137 | 41 | 40 |
| Change Retrieval (i) | 143 | 107 | 32 | 40 |
| Content Retrieval | 150 | 104 | 31 | 40 |
| Content Retrieval Complex | 139 | 130 | 39 | 40 |
| Version Listing & Inquiry | 145 | **19** | 5 | **14** |
| Version-Specific Content Retrieval | 143 | 131 | 39 | 40 |
| Total | 869 | **628** | 187 | 214 |

- 241 rows repeat a question text. 45 repeated questions carry different gold answers; all distinct golds are kept and shown to the judge. This affects 13 development and 21 test questions.
- Two test questions differ from a development question only in punctuation or case. The split rule works on the exact text, so they stay.
- The authors' audit of 60 software golds found 2 wrong and 1 partly correct (dataset card) `[secondary]`.

## What was built

| Folder | Files | Content |
|---|---|---|
| `kb/hoh-dev` | 1,211 | 100 questions (current and 111 outdated passages) and 1,000 distractors |
| `kb/hoh-test` | 1,412 | 200 questions (current and 212 outdated passages) and 1,000 distractors |
| `kb/hoh-dev-undated` | 1,211 | As `hoh-dev`, front matter with `title` only |
| `kb/hoh-test-undated` | 1,411 | As `hoh-test`, front matter with `title` only. One file fewer, because one outdated passage has the text of the current one |
| `kb/estate-dev` | 104 | Track D development: 18 wiki pages (round 3) and 86 repository files from `experiments/estate`, synthetic and ours |
| `kb/versionqa` | 882 | The corpus as distributed, one folder for both splits |

- A track H file holds `title`, `last_modified` and the passage. Its name is the first 16 hex digits of the digest of its content.
- All files carry one fixed modification time, so that a listing reveals nothing.
- Development and test questions of track H share no document title. Distractors come from the same pool as their split.
- **Control questions** (track H, deviation 1 in `PREREGISTRATION.md`): 40 for development and 100 for test, taken from the first distractor records. Their outdated passages are not in the folder.

## Digests (SHA-256)

`splits/` holds ids and question texts only. `key/` holds answers and labels and is read by the scorer and the retrieval statistics only. Print them again with `python -m bench.data digests`.

| File under `bench/data/` | Digest |
|---|---|
| `splits/H-dev.json` | `6e9e86ec533cb0ff859977c116da4d098ef93100a89ff34b4e9af15391a499d7` |
| `key/H-dev.json` | `726ec6e5b575972b5617017c86361595c08cd3e4a3de80583b58a527dcb9f45b` |
| `splits/H-test.json` | `eac96848b7147a274ff71ddf5c2576c514321e5337b56479c65b9f6bdd10cb27` |
| `key/H-test.json` | `dde53255235d6163243ca97e5a22345456efda0da66612d972915e2b256e2f41` |
| `splits/H-dev-undated.json` | `6e9e86ec533cb0ff859977c116da4d098ef93100a89ff34b4e9af15391a499d7` |
| `key/H-dev-undated.json` | `0a5cc6c20018e640b6d235d897f83aefe1575e5bb890fb180e652584cd902781` |
| `splits/H-test-undated.json` | `eac96848b7147a274ff71ddf5c2576c514321e5337b56479c65b9f6bdd10cb27` |
| `key/H-test-undated.json` | `a247f2be0ed8e80e339acf796687cea7171ca0bf1be66bf4f468ab8ed85aa79f` |
| `splits/H-dev-control.json` | `1a3d5cac092e6945a6ea8fbe6b89a9eb8b8cc17126b41db5e9ea68cb43ae5ce1` |
| `key/H-dev-control.json` | `cc74bc5aca59d4d7557d9ef700bacc8f0961bade6b0954246fbb2dc980741ff1` |
| `splits/H-test-control.json` | `a18b630e49c9e923976ba018947b7f40f15a2eec4f83e277d91d2db9bb859582` |
| `key/H-test-control.json` | `d232f63b9af56ca422e41a9719396d51772f8cee14d138a0d107687ed77f6972` |
| `splits/H-dev-undated-control.json` | `1a3d5cac092e6945a6ea8fbe6b89a9eb8b8cc17126b41db5e9ea68cb43ae5ce1` |
| `key/H-dev-undated-control.json` | `4d0e5dc5d45636c7e9feca172edfa66f1e643ef18af3117f68f31762d9c8bc92` |
| `splits/H-test-undated-control.json` | `a18b630e49c9e923976ba018947b7f40f15a2eec4f83e277d91d2db9bb859582` |
| `key/H-test-undated-control.json` | `786a81ecc0a990f1b3b6233ca3a73eed3355846db42a1a308ad48aebb4890999` |
| `splits/V-dev.json` | `38cafa30f3935856ab39939911ee0bb0bbc4d48ac42cd419640d3e0c80029421` |
| `key/V-dev.json` | `96359878557520795c5933ffa0d71b0e8a744ff3ce1829c4a4971bdf65c20f0e` |
| `splits/V-test.json` | `e8261f490c6f6caf006c3ae5465031554728fcac19b561c7a769593b7a45520a` |
| `key/V-test.json` | `e0150512c55dae46f93c74d5a183cb816445f3f26f3703c16e36d54174d4d64d` |
| `splits/D-dev.json` | `9c7c15612b72825f979a8bf78b54364f92669ef54b17d7964c3a1523f294e1bb` |
| `key/D-dev.json` | `418f7e4e30d9b0110c84c5c31ff578339e4ede3b6aad5c7f1ba73610679997f3` |
