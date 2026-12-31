---
id: BENCH-RUNBOOK
type: guide
title: "Benchmark runbook: from download to tables"
status: draft
date: 2026-12-23
owner: maintainer
author_kind: agent
derived_from: [PREREGISTRATION.md]
---

# Benchmark runbook

Run everything from the repository root. `PY` stands for `.venv-bench/Scripts/python.exe`. The rules are in `PREREGISTRATION.md`; data and schemas in `DATA.md`.

## Order of work

### 1. Environment

Python 3.12 in `.venv-bench` with huggingface_hub, pandas, pyarrow, numpy, bm25s, PyStemmer and fastembed. torch does not load on this machine, so sentence-transformers is not used.

```
PY -m unittest bench.test_bench -v
```

### 2. Data and retrieval (no language model)

```
PY -m bench.data download
PY -m bench.data build
PY -m bench.retrieve tune          development only; compares what is indexed
PY -m bench.retrieve run           all splits and conditions; indexes are cached in data/index
```

Track H has these splits: `dev` and `test`; `dev-undated` and `test-undated` (deviation 7: the same questions on a copy of the folder without `last_modified` lines, arms R-bm25, R-prompt and G-notes only); `dev-top1` and `test-top1` (deviation 8: the dated folder, questions and key, with only BM25's first passage served, the same three arms); and `<split>-control` for each (deviation 1). Track V has `dev` and `test`.

**Track D** (deviation 9) takes an estate in the format of `experiments/`:

```
PY -m bench.estate --split dev --estate experiments/estate
PY -m bench.retrieve run --track D --split dev
PY -m bench.govern scan  --track D --split dev
PY -m bench.govern serve --track D --split dev
PY -m bench.briefs --track D --split dev --arm R-bm25 R-prompt S-bm25 G-notes
PY -m bench.score table --track D --split dev
```

- A split is the 60 fact questions of one estate. The 12 task items are not used yet.
- The estate folder needs `repos/`, `ledger.json`, `wiki_rounds/r3/` and `labels_r3.json` (from `experiments/label.py`). A test estate also needs its own `questions.json`, and `--vocabulary MODULE` if its services and teams are not those of `experiments/estate_data.py`: the kit's value reader knows services by name.
- `bench.estate` copies the wiki and the repositories to `kb/estate-<split>/`. The layer scans `wiki` and each repository as separate roots.

Embedding the 21,052 chunks of track V takes an hour or more on this processor. It continues where it stopped.

### 3. The layer (no language model)

```
PY -m bench.govern check
PY -m bench.govern scan  --track H --split dev
PY -m bench.govern serve --track H --split dev
PY -m bench.govern serve --track H --split dev-control
PY -m bench.govern scan  --track H --split dev-undated
PY -m bench.govern serve --track H --split dev-undated
PY -m bench.govern serve --track H --split dev-undated-control
PY -m bench.govern scan  --track V --split dev
PY -m bench.govern serve --track V --split dev
PY -m bench.score  table --track H --split dev
```

A scan of track V took 18 minutes on this machine under load. Scan again after every change to `kblayer/`; `serve` uses whatever state is there. One scan of a track H folder serves its control questions too, and one scan of track V serves both splits. The table already shows retrieval and alert figures before there are answers.

### 4. Briefs, development

```
PY -m bench.briefs --track H --split dev --arm R-bm25 R-dense R-prompt G-notes G-find
PY -m bench.briefs --track H --split dev-control --arm R-bm25 R-dense R-prompt G-notes G-find
PY -m bench.briefs --track H --split dev-undated --arm R-bm25 R-prompt G-notes
PY -m bench.briefs --track V --split dev --arm R-bm25 R-dense R-prompt G-notes G-find
PY -m bench.briefs --track H --split dev --arm A-plain A-gov --limit 20
PY -m bench.govern serve --track H --split dev-top1
PY -m bench.govern serve --track H --split dev-top1-control
PY -m bench.briefs --track H --split dev-top1 --arm R-bm25 R-prompt G-notes
PY -m bench.briefs --track H --split dev-top1-control --arm R-bm25 R-prompt G-notes
```

The top-1 condition uses the state of `--split dev`. The first five lines are done under `bench/runs`; top-1 (without G-notes) and track D (without G-notes) under a folder outside the repository. `--limit` works on development splits only and gives the lead's trial of the agentic arms: the first 20 questions, one batch per arm.

- The default runs root is `bench/runs`. **For runs that count, use a folder outside the repository** and give the same `--runs-root` to `score`. Inside the repository a worker's paths contain "bench", the key is a few folders away, and `AGENTS.md` is loaded.
- A workspace cannot be moved after it is written, because its scan holds absolute paths. Write it again with another `--runs-root`.
- For A-plain and A-gov each batch folder gets its own copy of the knowledge base as `kb/`. A-gov also gets `tools/` and a finished scan in `state/`.
- The hooks of A-gov are not part of the folder. Hooks fire under the session that starts the worker, so install them there for one batch at a time and remove them afterwards: `py -3.12 -m kblayer init --project <session project> --state <batch folder>/state`, then `uninstall` with the same arguments. A-plain must run with no hook installed.
- Briefs are not written over a folder that holds answers.

### 5. Answering workers (language model)

One fresh worker per batch folder, told only: "Read BRIEF.md in <folder> and do what it says." Set `AGENTS.md` and `CLAUDE.md` aside while they run.

| Work | Model (proposed) | Batches, development | Batches, test |
|---|---|---|---|
| Retrieval arms, track H | Haiku 5.5 and Sonnet 5.6 | 5 per arm and model | 10 |
| Control questions, track H, dated | the same two | 2 | 5 |
| Undated condition, track H (3 arms) | the same two | 5 | 10 |
| Retrieval arms, track V | the same two | 10 | 11 |
| Top-1 condition, track H (3 arms) | the same two | 5, control 2 | 10, control 5 |
| Track D (4 arms) | the same two | 3 | 3 |
| Agentic arms, tracks H and V | Sonnet 5.6 | 1 per arm (track H trial) | 3 |
| Agentic arms, control questions of track H | Sonnet 5.6 | - | 3 |

After each model has finished an arm, label its answers, so that the next model can use the same folder:

```
PY -m bench.score collect --track H --split dev --arm R-bm25 --model haiku
```

For the cost measure, write `usage.<model>.json` beside the answers, for example `{"tokens": 31000, "tool_calls": 4, "seconds": 60}`.

### 6. Judging, track V only (language model)

```
PY -m bench.score packets --track V --split dev
```

One fresh Opus 5.6 worker per `V/<split>/judge/packet-NN/BRIEF.md`; it writes `verdicts.json` there. Write the packets once, when every arm and model has been collected. The map from item to arm is in `data/judge/V-<split>.json`, which also names the 40 items the lead reads (`lead_sample`). Agreement on those is not computed by this harness.

### 7. Tables

```
PY -m bench.score table --track H --split dev
PY -m bench.score table --track H --split dev-undated
PY -m bench.score table --track V --split dev
```

`table` works with whatever has been collected, down to one batch of one arm. Rates are over answered questions, and missing ones are counted apart. A comparison appears when a governed arm and its plain arm both have answers.

Tables go to `bench/results/`. Rows with answers go to `data/scored/`. Track H answers that match no known value are listed in `data/scored/H-<split>-other.json`. A person's decisions go to `bench/results/decisions-H-<split>.json` as `{"R-bm25/haiku/Q…": "correct"}` and are used at the next run.

### 8. Freeze, then the test split

```
PY -m bench.freeze
```

Prints one SHA-256 over `kblayer/*.py`, `bench/*.py`, `bench/*.sh` and `bench/templates/*`: for each file in path order the line "path, space, SHA-256 of its bytes, newline", hashed together. Record it before any test brief is written, and run it again before scoring.

**Test briefs for all arms, after the freeze** (Git Bash, from the repository root). It scans the test folders with the frozen layer, serves the governed arms and writes every brief and workspace:

```
bash bench/build_test_briefs.sh C:/work/kb PATH/TO/TEST_ESTATE [VOCABULARY_MODULE]
```

Without an estate, track D is left out and stays development evidence.

Then steps 5 to 7 with `--split test` (and `test-control`, `test-undated`, `test-top1`, `test-top1-control`; track D has `test` only), once, with the same `--runs-root`.

## Settings and how they were chosen

| Setting | Value | Basis |
|---|---|---|
| Passages per question | 5 | Pre-registered |
| BM25 | `bm25s` defaults (Lucene, k1 1.5, b 0.75), English stop words, Snowball stemmer | Library defaults, not tuned |
| Tokens | Words and dotted numbers | Set beforehand: the library's default pattern drops single digits and splits `0.23.2` |
| Dense model | `BAAI/bge-small-en-v1.5` (MIT), 384 dimensions, fastembed on ONNX Runtime, cosine, exact search, the model card's query instruction | Not tuned |
| Indexed text | Title or path, then the passage | Development, below |

Current passage in the top five, 100 track H development questions: BM25 94 with the passage alone, 98 with the title; dense 93 and 99. On track V development, of 62 questions that name one version, BM25 served a passage from that version for 54 without and 53 with the path. The dense setting was not compared on track V because embedding its chunks twice takes too long.

## How the pre-registration was read

- **Outdated answer, track H:** only the outcome `outdated`. An answer with both values is `mixed`, which is in the tables but outside the primary measure.
- **An answer that normalises to the current one** is never outdated, even when the dataset lists it as such.
- **Tool alert:** a served passage whose headline verdict or any listed reason is `STALE`, `CONTESTED` or `DIFFERS_FROM_SOURCE`.
- **An outdated passage, for alerts:** the outdated passage of any question in the split. The layer judges passages and does not know which question one was served for. For answers and for "unaffected", only the question's own outdated passages count.
- **"Not lower by more than five points":** the point estimates are compared, not the interval.
- **Missing or unjudged answers** block the decision ("incomplete"). On track H, so do missing control answers of the governed or the plain arm; the agentic arms therefore need control questions as well.
- **Undated condition:** the measure and rule of deviation 7. There is no "partly shown" and no correct-rate condition. Its control questions are used for alert figures only, so they get no briefs.
- **Unaffected questions, track H,** are the control questions only. Until 2026-12-23 a main question also counted when no outdated passage had been served for it (one in development); under top-1 that would have mixed in half the main questions.
- **Track D:** passages are the layer's own splitting of each file, for every arm, without blanks, headings and front matter; the label in the index is the path and the headings above. The primary measure is over affected questions (`changed_by_change_set`), the correct-rate condition over the rest. An answer that adds an unrelated value is `other`, as in `experiments/score.py`. Where a value stands comes from the wiki labels and the ledger's `stated_in`, not from the layer. S-bm25 is compared beside the decision, not in it.
- **"By passage, either side"** in the alert tables also counts the current passage of a changed pair as rightly alerted. "Contested" is a statement about both sides; without this row, half of all correct alerts in the undated condition would look false.
- **30%** is rounded down.

## Deviations

The five proposed by this harness were accepted on 2026-12-23 and are recorded, with two more, at the end of `PREREGISTRATION.md`. None is open.

## Known weaknesses

- **Track D is small.** 18 affected questions, and BM25 over the wiki serves the outdated value for only 7 of them, because the big tables rank low. Three ways of labelling passages were compared on development (passage alone, title, path and headings): a stated value was in the top five for 20, 24 and 28 of 60 questions. The rest will mostly be answered "unknown".
- **Dated track H may be too easy.** Each passage shows its date, the current passage nearly always stands beside the outdated one, and the newest date is always right. An ordinary agent may answer correctly, and R-prompt says to do exactly that.
- **String matching** misses paraphrases and partial answers. They go to `other` and need a reader.
- **The brief asks every arm to list discrepancies**, as pre-registered. That may itself make the plain arms more careful.
- **A-gov hooks were not tried** with this harness, and no brief has been given to a model.
