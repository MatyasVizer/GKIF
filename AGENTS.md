# Agent rules for this repository

Proposed on 2026-12-22 and not yet accepted by the owner. Shared by every coding agent; `CLAUDE.md` imports this file.

## Start of a session

1. Read `docs/STATE.md`, then the document it points to for the current work.
2. Do not load all of `docs/`. The research notes are long; open the one you need.

## Facts about this project

- Python: use `py -3.12` on Windows. The layer needs 3.12.
- New work lives in the `kblayer/` package (placeholder name): the agent-facing layer. Read `kblayer/CONTRACT.md` before changing it. Tests: `py -3.12 -m unittest discover -s tests_kblayer -t .`
- The `gkif/` package is the frozen v0.3 prototype. Do not repair or extend it unless the owner asks, and never import it from `kblayer`. Its tests (`py -3.12 -m unittest discover -s tests -v`) have two known failures on Windows; see `docs/STATE.md`.
- `experiments/` holds nine test estates and the measuring kit. A to H have been used for tuning or read in detail, so they are development data. **Estate I is held out: read only its totals (`py -3.12 -m experiments.regression --estates i --no-floors`), never which lines were missed, and make no rule for it.** Once that is broken, a new claim needs a new estate, written by someone who has not seen the layer's code. `experiments/reading_run.py` stages an estate for the assisted reader and measures it. `py -3.12 -m experiments.regression` measures A to H without a model and fails below its floors: run it before and after every change of a rule. **No outdated line of a page may go unnoticed**: each is a difference, to check, or listed as not checked (key: `estate*/outdated_lines.json`, made by two readers; `label.py` passes over whole classes of statements and must not be used to say how much is found). `experiments/headtohead.py` compares an agent alone with the same agent plus the layer. **An agent must never answer worse with the layer than without it**: a question that only the agent alone gets right is a blocking defect (owner, 2026-12-31).
- Workers started from this session are not blind: the harness gives each one the memory index, the git status with folder names, this file and `CLAUDE.md`, and, for a workflow started in the same turn as a message from the owner, that message. Renaming this file during a session does not hide it (found on 2026-12-24: the session keeps a copy). For runs that count, start workers from a clean session in a neutral folder outside this repository. No run so far has done this; the results notes say so.
- The layer's hooks fire for every agent of the session that installed them. Install them only for the governed arm, run nothing else meanwhile, and uninstall afterwards. No name of a service, team or key from a test estate may appear in `kblayer/`.
- The layer reads files in two ways. Fixed rules read what they know. A reader (a model, an agent or a person) proposes the rest as lines that point at text (`kblayer read-list`, `read-import`, guide `docs/guides/assisted-reading.md`); the layer keeps a proposal only when its text is present. Comparison, status, findings and trace are fixed rules. The core calls no model. An agent asks the layer what the sources say about a service with `kblayer facts NAME` or the MCP tool `kb_facts`, and hands in its conclusions with `kb_conclude`; `kblayer mount` takes a set of folders from nothing to that state, the same way for every agent (guide `docs/guides/mounting.md`). It has to run on Windows, Linux and macOS.
- The `kblayer/` core uses the standard library and SQLite only, so it installs anywhere. Third-party libraries are allowed outside the core (owner, 2026-12-23): the benchmark harness in `bench/` runs in the virtual environment `.venv-bench`. Public benchmark data goes in `bench/data/` (not committed).
- `bench/PREREGISTRATION.md` fixes how the governed-against-ordinary comparison is judged. Do not edit its rules; add dated deviations at its end. The layer must never read a benchmark's answer or label fields.

## Documents

- Plain Markdown under `docs/`, with relative links, not wikilinks.
- Every note starts with frontmatter: `id`, `type`, `title`, `status`, `date`, `owner`, `author_kind`.
- Research notes are dated and corrected by a new note or a marked correction, not silently rewritten.
- An agent may set a decision or plan to `proposed`. Only the owner sets `accepted`.
- **This repository is public.** `docs/planning/`, `docs/research/` and `docs/questions.md` stay local and are ignored by git. Nothing from them about people, companies, plans, prices or legal questions goes into a commit, an issue or a pull request. Stage files by path.
- Open work goes into GitHub issues, in a milestone. New unknowns that are not for the public go in `docs/questions.md`. Update `docs/STATE.md` at the end of a session.
- Commit with the GitHub no-reply address that the earlier commits use.

## Claims

This project is about knowledge that degrades when it is summarised. Apply that to your own writing here.

- Mark each key claim: `[verified]` only if you opened the source or ran the check yourself today, otherwise `[secondary]`, `[recalled]` or `[judgement]`.
- When you summarise a source or another note, carry its limits with it: sample size, synthetic or real data, who ran the test, what was not read.
- Say what you did not check. Do not report a file as read unless you read it.
- Never write "guaranteed", "proof of reading" or "hallucination-free" about the product. Use "processing coverage receipt", "values match source", "declared original" and "probable source". A reading is "proposed by a reader and its text verified", never a "verified fact".
