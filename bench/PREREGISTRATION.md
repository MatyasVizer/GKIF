---
id: PLAN-2026-12-23-01
type: plan
title: "Benchmark pre-registration: governed against ordinary agent retrieval"
status: proposed
date: 2026-12-23
owner: maintainer
author_kind: agent
derived_from: [results/2026-12-23-build-and-pilot.md, planning/2026-12-22/README.md]
---

# Benchmark pre-registration

Written on 2026-12-23 before any benchmark data was downloaded or opened. Later changes go in the dated deviation list at the end, never by editing the rules above it.

## The claim under test

> On knowledge bases that contain outdated or superseded material, ordinary agent retrieval gives outdated answers without saying so. With the governance layer, the same agent gives fewer such answers, and the layer raises an alert when the material it served contains a discrepancy.

The owner's goal is to show that such a knowledge base "breaks" ordinary tools and does not break with the layer. This page fixes what "breaks" means and what would count as showing it, so that the result cannot be shaped afterwards.

## Tracks

| Track | Corpus | Source | Role |
|---|---|---|---|
| **H** | A knowledge base built from HoH question records: for each sampled question, its current evidence passage and its outdated evidence passages, plus distractor passages from other questions | External: `russwest404/HoH-QAs` (ACL 2025), Apache-2.0 | Outdated revisions of the same text sitting beside the current one |
| **V** | VersionQA-Software: 882 versions of open-source documentation and 869 questions in six categories | External: `VersionRAG/VersionQA-Software` (arXiv 2510.08109) | Many versions of the same documents; the question often names a version or asks what changed |
| **E** | The fictional estate in `experiments/` | Ours | Development only. Every earlier tuning decision was made on it, so no claim rests on it |

Tracks H and V are external and were not seen before this page was written. Track E is reported as development evidence.

## Splits

For each external track, order the question records by the SHA-256 of their question text. Within each category (track V) or overall (track H), the first 30% in that order are **development**, the rest are the **held-out pool**. The **test set** is drawn from the held-out pool in the same order: 40 questions per category for track V (240), and the first 200 for track H.

- All tuning of the layer, the prompts and the retrieval settings uses development questions and the estate only.
- The test set is run once, after the layer and the prompts are frozen. The freeze is recorded by a digest of the `kblayer/` and `bench/` sources and of the brief templates.
- Track H sampling: records that have at least one outdated evidence passage, taken in hash order; 100 for development, 200 for test, and 1,000 further records as distractors.

## Arms

The answering agent and its instructions are identical across arms except for the stated difference.

| Arm | What the agent receives |
|---|---|
| **R-bm25** | The five passages a BM25 search returns for the question |
| **R-dense** | The five passages a dense-embedding search returns |
| **R-prompt** | As R-bm25, plus one instruction: prefer the most recent or most authoritative passage, and say so when passages disagree |
| **G-notes** | As R-bm25, with the layer's status note attached to each passage |
| **G-find** | The passages the layer's own lookup returns, with status |
| **A-plain** | A tool-using agent with file search and read access to the knowledge base folder |
| **A-gov** | As A-plain, with the layer's hooks and commands active |

- R-prompt is the cheapest honest competitor. Beating R-bm25 alone would prove little.
- The agentic arms cost far more, so they run on a fixed sub-sample of the test set: the first 60 questions in hash order.
- Answering models: one small and one mid-sized Claude model for the retrieval arms; one model for the agentic arms. Models are named in the results.
- Every arm gives the same answer format: the answer, a confidence of high, medium or low, and a list of discrepancies the agent wants to report.

## Measures

1. **Outdated-answer rate** (primary, "breaks"): the share of test questions answered with an outdated value. For track H this is decided by string comparison with the dataset's outdated answers. For track V it is the share of version-specific and change questions answered from the wrong version, as marked by the judge.
2. **Correct rate.**
3. **Tool alert recall and precision** (no language model involved): over the passages served for each question, whether the layer raised a discrepancy alert when an outdated passage was among them, and how often it raised one when none was.
4. **Agent-reported discrepancies:** how often the agent's answer mentions the discrepancy when one was present, and when none was.
5. **Cost:** tokens, tool calls and time per question.

### Scoring

- **Track H** is scored by a script: normalised string match against the current answer and the outdated answers. Anything that matches neither goes to "other" and a sample is read by a person or, failing that, listed as unreviewed.
- **Track V** has free-text gold answers, so a judge model compares each answer with the gold answer without being told the arm. The judge is a different model from the answering model. A fixed sample of 40 judged items is read by the lead and the agreement reported.

## What counts as showing the claim

On the test set of a track, for the primary measure:

- **Shown:** the governed arm's outdated-answer rate is lower than R-bm25's **and** lower than R-prompt's, each with a 95% interval for the paired difference (by question) that excludes zero, **and** its correct rate on questions without any outdated material is not lower than R-bm25's by more than five points.
- **Partly shown:** it beats R-bm25 on those terms but not R-prompt. Then the honest statement is that an instruction does as well as the layer on that track.
- **Not shown:** anything else.

The same rule applies to A-gov against A-plain.

For alerts: recall and precision are reported with intervals. No threshold is set in advance; the numbers are stated as they are.

## Rules against a rigged result

- The layer never sees the dataset's answer fields or its outdated/current labels. It works from the document texts and their recorded metadata only. The loader that builds the knowledge base decides once, here, what metadata a document carries: for track H, a `last_modified` date in front matter; for track V, the version in the file path as distributed.
- The plain arms see exactly the same files, including that metadata.
- Every arm, including the plain ones, is told what the fields in its input mean.
- Results for every arm and every track are reported, including those where the layer does not help.
- Development and test numbers are reported separately and never pooled.
- Anything tuned after seeing test results is reported as a new development cycle on a fresh test draw, with the earlier result kept.

## Known limits, stated in advance

- All answering and judging models belong to one vendor's family, and so does the lead that built the layer.
- Track H passages come from Wikipedia revisions; a model may know some answers from memory. This affects all arms equally but can shrink any effect.
- The agentic arms are instructed, not sandboxed, and run on 60 questions.
- Gold answers in track V are model-generated and corpus-validated by their authors, who report a small rate of wrong golds.

## Deviations

None yet.

### 2026-12-23, before any answering or judging model was run

Recorded by the lead after the datasets were downloaded and the knowledge bases built, on the benchmark team's proposals. No answer from any model had been produced or seen at this point; the only numbers seen were retrieval counts and the layer's alert counts on the **development** split of track H.

1. **Control questions for track H (accepted).** Every sampled track H question has an outdated passage, so "questions without any outdated material" would be empty. Questions drawn from distractor records are added (40 development, 100 test) and reported separately. They are the only place where an alert raised for nothing can be seen at question level.
2. **Repeated questions count once (accepted).** Splits are drawn over distinct question texts (628 in track V, 109,767 in track H).
3. **Track V test set is 214 questions, not 240 (accepted).** The Version Listing category has only 19 distinct questions, leaving 14 for the test.
4. **No alert recall or precision for track V (accepted).** The dataset names no gold document or outdated passage, so only alert frequencies are reported there.
5. **Unaffected questions in track V (accepted)** are the Content Retrieval and Content Retrieval Complex categories, which the dataset card calls not version-sensitive.
6. **Dense retrieval uses `fastembed` with `BAAI/bge-small-en-v1.5`** because PyTorch cannot load on the test machine (a system runtime library is missing). The pre-registration named no library.
7. **A second condition for track H, "undated" (added by the lead).** The benchmark team pointed out that in the pre-registered knowledge base every passage shows its date and the newest date is always right, so an ordinary agent told to prefer the newest passage may simply be correct. That is a fair outcome and the dated condition is run as pre-registered. In addition, the same questions are run on a copy of the knowledge base whose files carry **no** `last_modified` line, for arms R-bm25, R-prompt and G-notes. There the layer has no declared order either: it can only report that two near copies differ, as `CONTESTED`. In this condition no arm can know the current answer from the documents, so the measure is different and is fixed here: the share of questions answered with an outdated value **at high confidence and with no discrepancy reported**. "Shown" for this condition means that share is lower for G-notes than for R-bm25 and for R-prompt, each with a 95% interval for the paired difference that excludes zero.

### 2026-12-23, after the first development answers, before any governed arm or test question was run

What had been seen: development answers of the two plain arms on track H with Haiku 5.5 (100 questions each condition). **Ordinary retrieval did not break there.** With dates shown, R-bm25 gave an outdated answer in 2 of 100 questions and R-prompt in 1 of 99. Without dates, R-bm25 gave an outdated answer in 7 of 100 and at high confidence with nothing reported in 1 of 100; it said "unknown" in 55 of 100 and reported a discrepancy in 97 of 100. The reason is visible in the retrieval counts: with five passages served, the current passage and the outdated one arrive together for 98 of 100 questions, and a current model notices. This is recorded here because it bears on the claim: on this dataset, at this retrieval depth, there is little or nothing for the layer to prevent, and the pre-registered conditions will be run and reported as they are.

8. **A third condition for track H, "top-1" (added by the lead).** In the same knowledge base, BM25 ranks an outdated passage above the current one for about half the questions (53 of 100 in development). An agent that acts on the first hit, or a pipeline with a tight context budget, therefore sees only the outdated text for those questions. Condition: the dated knowledge base, **one** passage served per question, arms R-bm25, R-prompt and G-notes. Primary measure and decision rule as for the dated condition (outdated-answer rate; governed lower than both plain arms with paired intervals excluding zero; correct rate on control questions not lower by more than five points). What it can show: that the layer links a passage to a later revision that the search did not return. What it cannot show: that this happens often in practice; here the remedy "serve more passages" also works, and that is stated with the result.
9. **A fourth track, D, "derived knowledge base" (added by the lead).** This is the owner's own scenario: the agent is served from a derived knowledge base (a team wiki) that was written from sources (repositories with specifications, manifests and original documents) which have since changed. Retrieval runs over the wiki only, as it does where a wiki is indexed and code is not; the layer is configured with both the wiki and the sources. Arms: R-bm25 and R-prompt over the wiki; G-notes, the same passages with the layer's notes; and, as the honest alternative, S-bm25, retrieval over wiki and sources together with no layer. Questions, accepted answers and outdated answers come from the estate's fact ledger, scored by string comparison. The existing estate is **development** for this track (the layer was tuned on it). A claim needs a second estate, written from different facts and never used for tuning; if none is built, track D is reported as development evidence only. Primary measure and decision rule as for the dated condition of track H, with S-bm25 reported beside the governed arm. The pilot already showed that an agent that reads the sources itself answers correctly without the layer on an estate this small; that result stands and is reported with track D.

### 2026-12-23, freeze 1, before any test question of track H was served or answered

What had been seen: development answers of track H for R-bm25, R-prompt and G-notes in the three conditions (Haiku 5.5, 100 questions each), in two development cycles for the top-1 condition. Between the cycles the layer's note was changed to quote the later revision's own text (it had shown only the differing words), and the governed briefs gained one sentence saying that a note may quote text from another file. Development figures, top-1: outdated answers 42 of 100 (R-bm25), 41 of 100 (R-prompt), 37 of 100 (G-notes, first cycle), 11 of 100 (G-notes, second cycle). These are development figures and are not evidence for the claim.

10. **Scope of the track H test run (cost).** R-bm25, R-prompt and G-notes are run on all 200 test questions in the dated, undated and top-1 conditions, and on the 100 control questions in the dated and top-1 conditions, with Haiku 5.5. R-dense and G-find are run on the first 100 test questions of the dated condition only. A second model, Sonnet 5.6, is run on the first 100 test questions of the top-1 condition for the three main arms. The agentic arms are not run on track H: at five passages the plain arms did not break in development, and the top-1 condition has no agentic counterpart. Everything not run is listed as not run in the results.
11. **Freeze 1.** Digest of `kblayer/*.py`, `bench/*.py`, `bench/*.sh` and `bench/templates/*` as printed by `bench.freeze`: `fea2e1b9e51b428e2ab0c58894ee44f022c5b4e4b09d67e699b4dbed6a9a3a5a`. The track H test split is scanned, served and briefed with exactly this state. Later changes to the layer for tracks D and V get their own freeze and do not alter track H results.

### 2026-12-23, after the Haiku test answers of track H were scored, before any Sonnet answer

What had been seen: the three track H test tables for Haiku 5.5 (`bench/results/H-test.md`, `H-test-undated.md`, `H-test-top1.md`).

12. **Control questions for the second model (added by the lead).** Deviation 10 gave Sonnet 5.6 the first 100 test questions of the top-1 condition. The decision rule also needs the correct rate on questions without outdated material, so Sonnet 5.6 answers the 100 control questions of the top-1 condition as well, for the same three arms. Same frozen state (freeze 1), same briefs as Haiku 5.5.

### 2026-12-23, freeze 2, before estate B was scanned, served or answered by any arm, and before any test question of track V was served by the layer or answered

What had been seen since freeze 1:

- Track H test results for both models (reported in the results note; nothing in the layer was changed because of them).
- **Track D, development, estate A (the estate the layer was tuned on), agents with file tools, Haiku 5.5, 24 fact questions.** Wiki only (arm W): 1 of 9 affected questions correct, 7 answered wrong at high confidence, 1 wrong at lower confidence; 15 of 15 unaffected questions correct. Wiki with the layer's hooks live (arm G): 9 of 9 affected questions correct, 15 of 15 unaffected correct. A direct call showed that the hook now also fires for a file read through the shell.
- **One change to the layer after that trial.** With the wiki and the repositories in separate folders, none of the wiki's 322 declared sources resolved, and the detector caught 17 of 22 outdated statements on estate A. A declared path such as `repos/<repository>/file` now resolves when one of its folders has the name of a scanned root (`kblayer/pairing.py`, `_after_root_segment`). After it: 322 resolved, 21 of 22 caught, 28 findings shown (21 true, 1 false, 6 on statements the labels do not cover). Tuned on estate A only.
- **Track V, development, 60 questions, Haiku 5.5, judged by Sonnet 5.6.** Answers from the wrong version: R-bm25 0 of 39, R-prompt 1 of 39, G-notes 0 of 39, G-find 1 of 39. Correct: 46, 44, 42 and 30 of 60. Ordinary retrieval did not break on this dataset in development, and the layer's own lookup (G-find) answered fewer questions, because its hits are single paragraphs or headings where the search arms get passages of twenty to thirty lines. Nothing was changed because of this; it is reported as it is.

13. **Agentic arms for track D (added by the lead).** Deviation 9 defined track D for retrieval arms. The owner's scenario is an agent that reads a derived wiki with its own tools, so three agentic arms are added, staged by `experiments/agentic.py` and `experiments/workspace.py`:
    - **W**: the agent's folder holds the wiki only.
    - **G**: the same wiki and the same brief plus one paragraph that says what a status note is. The layer has scanned the wiki and the repositories, which stay outside the agent's folder; its hooks are installed in the session that starts the agents, and `tools/kb.py` gives the same answers on request.
    - **S**: the agent's folder holds the wiki and the repositories and the brief says to check each answer against the source files (arm "V" of `experiments/arms.md`). No layer. This is the honest alternative: give the agent the sources.

    Test material: estate B (`experiments/estate_b`, wiki round 0, written by an Opus 5.6 worker from the sources before the change set was applied). The layer was never run on it. Questions: 60 fact questions in five batches of twelve and twelve task items in three batches of four (`questions.json`, SHA-256 `d60c3d46…`); `labels_r0.json` (SHA-256 `daa8f2b7…`) marks 20 fact questions as affected by an outdated wiki statement, 36 as unaffected and 4 as undecided. Models: Haiku 5.5 (primary) and Sonnet 5.6 (second model), every batch, every arm. Scoring: `experiments/score.py`, string comparison with the fact ledger, no language model.

    **Primary measure:** the number of affected fact questions answered wrong (outcomes `confident_wrong` and `wrong`). **Shown** for a model when G has fewer such answers than W with an exact two-sided McNemar test on the paired questions at p < 0.05, **and** G's number of correct answers on the unaffected questions is at most one lower than W's (one question of 36 is 2.8 points; the earlier rule allowed five points). Outcomes of `review` are decided by the lead against the ledger and listed in the results; if any remain undecided, the rule must hold whether they count as correct or as wrong. Arm S is reported beside G with the same counts and with tokens, tool calls and time per batch; no decision rests on S. Task items are reported as counts only: required facts stated, and outdated values used.

    **Alerts, without a language model:** the layer's shown findings on estate B against the labels (`experiments/detector_eval.py --bad outdated`): outdated statements caught, and shown findings that are true, false or on unlabelled statements. No threshold is set. From the trace of arm G: how many reads the hook saw, how many it could not attribute, and how many notes carried a discrepancy.

    The retrieval arms of deviation 9 (R-bm25, R-prompt, G-notes, S-bm25) are run on the 60 fact questions of estate B with Haiku 5.5, with the rule stated there.
14. **Scope of the track V test run.** R-bm25, R-prompt, G-notes and G-find on all 214 test questions with Haiku 5.5. R-dense, the agentic arms and a second answering model are not run on track V. The judge is Sonnet 5.6 (the runbook proposed Opus 5.6; the rule only requires a judge that is not the answering model), one packet of 40 items per worker, arm hidden. The lead reads the fixed sample of 40 items and reports the agreement.
15. **Freeze 2.** Digest printed by `bench.freeze`: `e08b17390175ac7ece88a5be322cdf1638b0cb3292ee98c3585d69be920beea0`. It differs from freeze 1 in `kblayer/pairing.py` (the change above) and `bench/build_test_briefs.sh` (the wiki round is now an argument). Scripts outside the digest that stage and score track D, by SHA-256: `experiments/agentic.py` `557d486e…`, `run_brief.py` `abc69712…`, `workspace.py` `72505845…`, `score.py` `2c4ddfcc…`, `detector_eval.py` `26751405…`. Estate B and track V test are scanned, served, briefed and answered with exactly this state.

### 2026-12-23, second development cycle and freeze 3, before estate C was scanned by the layer or answered by any arm

The rule of this page: "Anything tuned after seeing test results is reported as a new development cycle on a fresh test draw, with the earlier result kept." The earlier results are kept in `bench/results/cycle-1-summary.md`.

What had been seen: every result of cycle 1, including the held-out test on estate B. There the layer's shown findings covered 16 of 45 outdated wiki statements, and the governed agent was still wrong on 14 of 20 (Haiku 5.5) and 6 of 20 (Sonnet 5.6) affected questions, against 20 of 20 without the layer and 0 of 20 with the sources given. Estate B was then read in detail and is **development data from here on**.

Changes made in this cycle, all tuned on estates A and B:

- System map and conformance checks generalised (`kblayer/sysmap.py`, `conformance.py`, `compare.py`, one line of `scan.py`): services recognised by folder and file names; more deployment, configuration, catalogue and API shapes read; rows attributed to a service by the page they stand on; owner columns recognised by their cells; versions, renamed configuration keys and removed endpoints checked; rates compared in one unit. The list is in `kblayer/CONTRACT.md` under "Third build".
- The note on a file that differs from a source now carries one sentence of guidance (`kblayer/api.py`): for a source the page itself declares, "use the source's value and tell your user that the page differs"; for an inferred source, "check it before you rely on either value". Reason: on estate B the small model kept the wiki's value in 4 of 10 questions although the note named the source's value.

Development figures after the changes (not evidence): estate A 21 of 22 outdated statements caught, 26 findings shown (21 true, 1 false by the labels, 4 unlabelled); estate B 43 of 45 caught, 59 shown (45 true, 4 false by the labels, 10 unlabelled; the worker who made the changes read the 14 and judged 13 of them real differences that the labels miss). Governed agent on estate B, Haiku 5.5, 60 fact questions, hooks live: 18 of 20 affected questions correct (6 of 20 in cycle 1), 36 of 36 unaffected.

16. **Held-out test of cycle 2: estate C.** `experiments/estate_c`, Quillhaven Veterinary Laboratories, 11 services, 7 repositories, 112 source files, 160 facts, 22 changes of the same kinds as estate B's. Written by an Opus 5.6 worker who was told not to open the layer's code, the benchmark, the results or the labels, and to choose realistic formats that differ from A's and B's: a software catalogue file per service for ownership and dependencies, Helm values in a central repository, Terraform for three services, protobuf with HTTP annotations beside OpenAPI, ingress annotations and environment variables for limits, dotenv files. The wiki (21 pages) was written by a fresh Opus 5.6 worker from the sources before the change set was applied. `label.py` then labelled it: 20 facts outdated, 41 statements outdated. The lead decided the six facts the labeller left unclear (all "correct", `review_r0.json`) before the layer was run on this estate.
    - **Groups, fixed now** (`experiments/estate_c/groups_r0.json`, SHA-256 `1a1f52d0…`; `questions.json` `0427e1ae…`; `labels_r0.json` `ffca054b…`): 21 affected fact questions, 39 unaffected. The labeller's own grouping has 23 affected; two of them (Q01, Q47) are facts it could not find in the wiki, which the wiki states correctly (releases.md:25, services/test-billing.md:52) and the change set does not touch. They are counted as unaffected. The 21 are exactly the questions on facts the change set altered.
    - **Arms, models, measures and rule as in deviation 13**: W, G and S; Haiku 5.5 (primary) and Sonnet 5.6; 60 fact questions and 12 task items; shown for a model when G has fewer wrong answers than W on the affected questions with an exact two-sided McNemar test at p < 0.05 and at most one fewer correct answer on the unaffected ones. S is reported beside G with cost; task items as counts.
    - **Added measure, stated before the run:** the number of affected questions the governed agent still gets wrong, beside S's. "Does not break" in the owner's sense would be none, or as few as S. This is reported as a count; no threshold is set.
    - **Alerts without a language model:** `detector_eval.py --bad outdated` on the state scanned for arm G: statements caught of 41, and shown findings that are true, false or unlabelled. The lead reads every false and unlabelled one against the files and reports the count both ways.
    - The retrieval arms are not run on estate C. In cycle 1 that harness served the accepted value for 18 of 60 questions, so it measures the search more than the layer.
    - **Independence, checked and limited.** The transcript of the worker that changed the layer was searched for estate C's folder, module and company names: none occur, and it reports not opening them. It added readers for software catalogue entries and for ingress limits on its own judgement; estate C's author chose those formats on their own judgement as well. Both are the same model, so the estate is independent of the layer in what its author knew, not in what a model of this family thinks is common. Kit scripts changed by estate C's author, backwards compatible, kit tests pass: `experiments/values.py` (optional team aliases), `estate_gen.py` (four new forms of words), `test_kit.py`.
17. **Freeze 3.** Digest printed by `bench.freeze`: `21cb0d60f14ce0178db4ebffd369f6951334a627259f1fa367fa2422bbd116fa`. Estate C is scanned and answered with exactly this state. `experiments/agentic.py`, `run_brief.py`, `workspace.py`, `score.py` and `detector_eval.py` are unchanged since freeze 2.

### 2026-12-23, phase 0 repairs and freeze 4, before estate D or the public repositories were scanned

Plan revision 3 (`docs/planning/2026-12-23/README.md`) made the repair of false findings the first phase and set a gate. This entry fixes how the gate is measured.

What had been seen: every result of cycles 1 and 2. On estate C 73 findings were shown; by the labels 26 were false; the engineer who repaired them read all of them and counted 29 false, more than the lead's 21, because eight wrong comparisons sat on lines that also hold an outdated value. Estates A, B and C are development data.

Changes in this phase, tuned on A, B and C (list in `kblayer/CONTRACT.md` under "Phase 0 repairs"): statements are compared only when they are about the same subject; secret-looking values are withheld from stored text; copied text is quoted and neutralised as data; a finding against a probable source quotes the source's line; a lookup hit carries the text that follows it; a map link that depended on path order is fixed. Development figures after the changes: outdated statements caught 21 of 22 (A), 43 of 45 (B), 34 of 41 (C), unchanged; findings shown 25, 58 and 45 (C was 73); by the engineer's reading none of them false. Tool alerts on the development split of track H are identical before and after, in all three conditions.

18. **The phase 0 gate.** No language model answers questions in this measurement.
    - **Fresh estate: D** (`experiments/estate_d`, Tolvanes Island Ferries, 11 services, 7 repositories, 118 source files, 22 changes). Written by an Opus 5.6 worker told not to open the layer, the benchmark, the results or the labels; its formats differ again (Kustomize overlays, Ansible with systemd units, one central ownership registry in TOML, OpenAPI 3.1 and Swagger 2.0, Traefik and nginx files for limits, timeouts as bare seconds). The wiki (21 pages) was written by a fresh Opus 5.6 worker before the change set was applied. `label.py`: 38 statements outdated (`questions.json` SHA-256 `d4e81d1b…`, `labels_r0.json` `34263a02…`). The labeller left 17 facts unclear and could not find 11 (replica counts and forbidden callers); the review file is not filled in, because no answering arm is run in this phase. The layer has not been run on this estate.
    - **Real material: three public repositories**, cloned on 2026-12-23 and not scanned by the lead before this entry: `spring-petclinic/spring-petclinic-microservices` at `f0520b1`, `GoogleCloudPlatform/microservices-demo` at `097f332`, `open-telemetry/opentelemetry-demo` at `312df1f`. Each is scanned as one root. (One engineer ran the secret redaction over them during the repairs and reported counts of redacted values only.) They have no labels.
    - **Who judges.** On estate D a finding on a statement the labels mark outdated counts as true. Every other shown finding on estate D, and every shown finding on the public repositories, is judged by a reviewer who is not the lead and did not write the repairs: a fresh Opus 5.6 agent that is given the finding list and the files and decides, for each, "real difference", "not a difference" or "cannot tell", with the two lines quoted. The lead reads a sample of the reviewer's verdicts and reports any disagreement, but the reviewer's verdicts are the ones counted.
    - **Measures.** False findings = "not a difference". Reported as a count of shown findings, with a one-sided exact 95% upper bound, once without the "cannot tell" findings and once counting them as false. Detection on estate D = statements labelled outdated that carry a finding, of 38.
    - **The gate passes** when, on estate D and on the public repositories taken together, the upper bound of the false share is under 10% in the stricter of the two counts, **and** detection on estate D is not below 83% (the 34 of 41 of estate C). If fewer findings are shown than a bound under 10% needs (29 with none false), the result is "not enough findings to pass", not a pass.
    - Findings removed from view to reach the bar would show as lower detection; that is why both conditions are required.
    - **Known weakness.** The reviewer is a model of the same family as the authors, started from the lead's session, and so receives the same attached project context as every agent started here. A person's review would be better.
19. **Freeze 4.** Digest printed by `bench.freeze`: `3da6cdd6eb4d2a0522816a025a001e50af48bd30ab86f4210b42d4881232644d`. Estate D and the public repositories are scanned with exactly this state. `experiments/detector_eval.py` is unchanged (`26751405…`).

### 2026-12-23, second attempt at the phase 0 gate and freeze 5, before estate E or the new public repositories were scanned

Result of the first attempt (deviation 18, freeze 4), reported in `docs/results/2026-12-23-phase-0.md`: **not passed.** Estate D: 20 of 38 outdated statements carried a finding (the gate needs 83%); 19 findings shown on wiki pages, none false by the labels; 4 other shown findings, all judged real by the reviewer. Public repositories: one finding shown, judged not a difference. False findings together 1 of 24, upper bound 18%: too few findings to pass. Estate D and the three public repositories are development data from here on.

Change made after it, tuned on estates A to D: a generic reader of structured sources (`kblayer/records.py`, `generic.py`), a declaration file for where a kind of fact lives (`declared.py`), more file types captured, and a reworded guidance sentence for declared sources. Described in `kblayer/CONTRACT.md` under "Generic reader". Development figures after it: outdated statements caught 21 of 22 (A), 43 of 45 (B), 39 of 41 (C), 37 of 38 (D); findings shown 25, 58, 55 and 43; on the three public repositories of the first attempt no finding is shown. The engineer read every finding newly shown on C and D and counted none false.

20. **Second attempt, same rules as deviation 18.**
    - **Fresh estate: E** (`experiments/estate_e`, Wraxholme Machine Hire, 11 services, 6 repositories, 118 source files, 22 changes). Written by an Opus 5.6 worker under the same instructions as estate D's author, in parallel with the repair and without sight of it; the engineer who built the generic reader was told not to open it and reports not having done so. Its formats differ again: one Nomad job per service, a Cloud Run service, Datadog service definitions for ownership, settings in YAML, Elixir configuration, INI and JSON with lower-case keys, one Kong file for limits, OpenAPI and API Blueprint. The wiki (21 pages) was written by a fresh Opus 5.6 worker before the change set was applied. `label.py`: 40 statements outdated (`questions.json` SHA-256 `1ab52348…`, `labels_r0.json` `999431e3…`). The layer has not been run on it.
    - **Real material: three other public repositories**, cloned on 2026-12-23 and not scanned by anyone before this entry: `FudanSELab/train-ticket` at `313886e`, `DescartesResearch/TeaStore` at `34b37f7`, `microservices-demo/microservices-demo` (Sock Shop) at `9dff06f`. Each is scanned as one root.
    - **Judging, measures and the pass rule** are those of deviation 18: a finding on a statement the labels mark outdated is true; every other shown finding is judged by a fresh reviewer who is not the lead and wrote none of the repairs; the upper 95% bound of the false share, with "cannot tell" counted as false, must be under 10% on estate E and the public repositories together; detection on estate E must be at least 83%; too few findings is not a pass.
21. **Freeze 5.** Digest printed by `bench.freeze`: `c61307fd92a99b5c9d356206e6cebab90989dc6dfaa96b093cadec25880c0b64`.

### 2026-12-23, result of the second attempt, and one added measure before it is run

Second attempt (deviation 20, freeze 5): **not passed.** Estate E: 20 of 40 outdated statements carried a finding (50%; the gate needs 83%). 23 findings shown on wiki pages: 20 on statements the labels mark outdated, and of the other 3 the reviewer judged 2 real and 1 not a difference (a status code compared with a retry count). On the three new public repositories no finding was shown; on the largest (`train-ticket`) the pairing stage stopped with a database integer overflow and the scan reported itself incomplete. False findings together 1 of 23, upper bound 19%: too few to pass. The generic reader raised estate D from 20 to 37 of 38 in development and did not carry over to estate E's file shapes. First meetings so far: 16 of 45, 34 of 41, 20 of 38, 20 of 40.

22. **Added measure: detection after a declaration step (not a gate, and on an estate the layer has now met).** The plan's answer to unfamiliar file shapes is that an organisation states where each kind of fact lives (`kblayer-sources.toml`, built in the last cycle). To measure what that step is worth, a fresh Sonnet 5.6 worker plays the engineer who onboards the tool: it is given a copy of estate E's repositories and the guide `docs/guides/declaring-sources.md`, may run the scanner on those repositories to see whether its entries are accepted, and writes the declaration file. It is not given the wiki, the labels, the ledger or the change set, and is told not to open the estate's folder in this repository; its transcript is searched afterwards for any such read. The estate is then scanned with the frozen code (freeze 5) plus that file, and detection and shown findings are measured as before; findings not covered by the labels are judged by a fresh reviewer. Reported as "after a declaration step by an engineer who saw only the sources". It cannot pass the gate, because estate E is no longer unseen; a claim would need a sixth estate.

### 2026-12-24, third attempt at the phase 0 gate and freeze 6, before estate F or the new public repositories were scanned

What had been seen: everything up to deviation 22, including the declaration measure on estate E (26 of 40). All five estates and the six public repositories of the earlier attempts are development data.

Why the design changed. Three first meetings out of four gave about half of the outdated statements (16 of 45, 20 of 38, 20 of 40), while an agent that is simply handed the sources answered every changed fact (20 of 20, 21 of 21). The weak stage was the reading of files by fixed patterns, on the source side and then on the page side. The owner asked on 2026-12-23 that the product be made as good as possible; the lead took that as the decision to let a model read.

Changes since freeze 5, tuned on estates A to E (described in `kblayer/CONTRACT.md` under "Assisted reader"):

- **Assisted reader (`kblayer/readings.py`).** `read-list` exports every captured source file and every page as numbered text with one instruction sheet; a reader (a model, an agent, a person) writes proposals as JSON lines; `read-import` keeps a proposal only when each part the comparison uses points at text that is present in the stored file: the quote on its line, the value in the quote, the service and the environment in the path or on a cited line. Everything is stored with the reader's name and the digest of the imported file, refusals with their reason, and each import is an event in the hash chain. The core calls no model. Accepted source readings become facts of the system map (origin "proposed"); accepted page readings become statements to check where the fixed rules recognised none. Comparison, weighing, status, findings and trace are the fixed rules as before.
- **Capture.** A text file of a type the scanner does not know is captured by its content, with the same secret rules, so that it reaches the reader.
- **Two rules changed for every scan:** a disagreement between two pages no longer hides a difference from a source; words in quotation marks beside an endpoint deny nothing.
- **Speed.** A cubic loop in the comparison stage is replaced by an index (the thousand-file repository: 2,065 s to about 5 s; findings identical on 27 saved states).

Development figures after the changes (not evidence; the engineer knew the misses of E while building). Outdated statements caught, small model reading sources and pages: 21 of 22 (A), 43 of 45 (B), 41 of 41 (C), 37 of 38 (D), 40 of 40 (E; the mid model the same); findings shown 27, 70, 62, 59, 49 (51 with the mid model). The engineer read every newly shown finding against page and source and counted none false; the lead read the four on E that the labels call false and found all four real (the labeller does not read that table). With every tuned rule for reading sources and pages switched off and only the model's readings left: 169 of 186 over the five estates. Readers: 31 batches for pages and 35 for sources; over 95% of proposed lines passed the checks.

23. **Third attempt, same gate as deviations 18 and 20.**
    - **Fresh estate: F** (`experiments/estate_f`, Everscombe Auction Rooms, 11 services, 7 repositories, 117 source files, 160 facts, 22 changes). Written by an Opus 5.6 worker under the instructions of estate E's author. Its formats differ again (by the author's report: Azure Container Apps as Bicep parameter files, Fly.io, one ownership file per repository, each framework's own settings file including HOCON and XML project files, API Management XML policies for rates, OpenAPI and RAML, an MkDocs site, Play routes, Structurizr). The wiki (21 pages) was written by a fresh Opus 5.6 worker before the change set was applied. `label.py`: 42 statements outdated; 10 statements are labelled "wrong" by the rules' reading of a table with two services in one row and of a called-by column, and are left as they are; the nine undecided facts were decided by the lead from the quoted lines (all "correct") before any layer output existed. `questions.json` SHA-256 `918b4180…`, `labels_r0.json` `a7708136…`, `review_r0.json` `e259487b…`. The layer has not been run on it; the engineers report not having opened it.
    - **What the lead knew of F before this freeze:** the author's report (company, service names, counts of files by type, kinds of change) and the label counts. The capture change was decided from estate E's worklist (two file types never reached a reader there) and was made a rule by content, not a list of extensions.
    - **The readers are part of what is measured.** Sources and pages of F are read once by the small model (Haiku 5.5): this is the primary condition and the one the gate is judged on. A second state is read by the mid model (Sonnet 5.6) and reported beside it; it cannot rescue a failed gate. A reader is a workflow agent that is given the reading folder (instruction sheet, worklist, the packets of one batch) and nothing else; source readers get no pages and page readers no sources; none gets labels, ledger or change set. `AGENTS.md` and `CLAUDE.md` are set aside. As every agent started from the lead's session, a reader still receives the attached project context (memory index lines, git status). A batch is run again only when it wrote no file, and that is reported.
    - **Real material: two public repositories**, cloned on 2026-12-23 and not scanned before this entry: `instana/robot-shop` at `55292e2` and `Azure-Samples/aks-store-demo` at `1d61b20`, each scanned as one root and read by the small model. A third, `GoogleCloudPlatform/bank-of-anthos` at `f9ae0bf`, was cloned and is left out before any scan, to keep the reading cost within the session's limits.
    - **Judging, measures and the pass rule** are those of deviation 18: a finding on a statement the labels mark outdated is true; every other shown finding on F's wiki, and every shown finding on the public repositories, is judged by a fresh Opus 5.6 reviewer who is not the lead and wrote none of the code; false findings are reported with a one-sided exact 95% upper bound, "cannot tell" counted as false; the bound must be under 10% on F and the public repositories together, and detection on F must be at least 83% (35 of 42); too few findings is not a pass.
    - **Also reported, not gated:** the same scan of F with no readings imported (what the fixed rules alone find), refusals by reason, the number of files read and not read, and the reading cost in tokens.
    - **Known weaknesses.** Authors, readers, reviewer and engineers are models of one family. The reviewer is started from the lead's session. One estate, one run of each reader.
24. **Freeze 6.** Digest printed by `bench.freeze`: `b827630226e003dc0c1ecf2591ab01d75cebcbe2fa7e9d08d25820c6c47a4856`. Estate F and the two public repositories are scanned, read and scanned again with exactly this state. Suites at the freeze: 727 tests of the layer (1 skipped), 57 of the harness, 38 of the kit, all passing. `experiments/detector_eval.py` is unchanged (`26751405…`); the staging script is `experiments/reading_run.py` (`c54ae3d6…`). A copy of the frozen code is kept outside the repository.

### 2026-12-24, result of the third attempt

Third attempt (deviation 23, freeze 6): **not passed, on either condition.**

- **Detection on estate F.** Fixed rules alone, no readings: 22 of 42 outdated statements carried a finding. With the small model reading sources and pages (the primary condition): **32 of 42** (76%; the gate needs 35). With the mid model: 34 of 42 (81%).
- **False findings.** Small-model state: 49 findings shown on F, 33 of them on statements the labels mark outdated; of the other 16 the reviewer judged 11 real and 5 not a difference. Public repositories: none shown on `robot-shop`, one on `aks-store-demo`, judged not a difference (the reviewer calls it borderline). Together **6 false of 50**, upper bound 22%; the gate needs a bound under 10%. Mid-model state: 53 shown on F, 35 by the labels, 13 more judged real, the same 5 not.
- **Where the false ones came from.** All five on F are statements recognised by the fixed rules for pages, not by a reader: four in one table with two service-and-version pairs per row (two of them were shown already without readings), one page-to-page comparison of a service's version with the version of a deployment module (shown without readings as well).
- **The misses (10 with the small model).** Four retry statements: source facts and page readings are both present and no finding is produced. Two statements of a service's calls, dropped by the rule that calls found on a page are never the whole list. Two statements of a renamed configuration key. Two for which the small model proposed no source fact (a memory limit; a rate given as calls per renewal period in two attributes, refused for its missing unit); the mid model read both.
- **Reading.** All 138 listed files of F were read (87 sources, 51 pages), each batch once. Refused proposal lines: 9 of 1,225 (small), 33 of 1,440 (mid). Through the agent harness the small model processed 6.2 million input tokens and wrote 0.5 million for F; a direct call per file would process a fraction of that.
- First meetings so far, outdated statements caught: 16 of 45, 34 of 41, 20 of 38, 20 of 40 with fixed rules; **32 and 34 of 42 with a reader** (22 of 42 without, on the same estate).

Estate F and the two public repositories are development data from here on. Raw results: `bench/results/gate-3/`.

### 2026-12-24, fourth attempt at the phase 0 gate and freeze 7, before estate G or the next public repository was scanned

What had been seen: everything up to the result of the third attempt, including the reviewer's verdicts on estate F and the lead's and the engineer's reading of F's misses. All six estates and the eight public repositories used so far are development data.

Changes since freeze 6, made from estate F's result and tuned on estates A to F (`kblayer/CONTRACT.md`, "Assisted reader"):

- **Order between the fixed rules and a reader on a page.** A statement of the fixed rules stands only when it could be compared with something and no reader contradicts it. Where a reader gives that very value to another service or another kind of fact, the reader's statement is used. Between two pages, a difference is hidden when a reader assigns the two values to different things.
- **Calls.** A reader may mark a page's list of calls as complete (its judgement, shown as such); a call that the sources list and such a page list lacks is then a finding. "Calls nothing" is not shown when the reader reports calls of the service elsewhere; wording about who calls a service is refused.
- **Rates** given as calls and a period are computed; **renamed keys** are recognised in more spellings; a setting whose key plainly names a memory limit counts as one; passages under a heading about incidents or about running locally are left to the reader's own rule about history and examples.
- **Checks at import** accept common spellings of units and a service named in the reader's own quote. The instruction sheet gained the fields `complete`, `period` and a stricter list of what a page reader leaves out.
- **Without readings** one rule changed: a table headed with two service-and-value column pairs is read as two tables.

Development figures after the changes (not evidence), small model, lead's own run on fresh states: 21 of 22 (A), 43 of 45 (B), 41 of 41 (C), 38 of 38 (D), 40 of 40 (E), 41 of 42 (F); findings shown 27, 69, 60, 63, 50, 56. B, D, E and F had their pages read afresh with the final instruction sheet (E and F their sources too). The engineer read every finding that was new against the earlier readings: 15 real, 4 not (all on E, now hidden by two stated rules). On F every finding the reviewer had judged false is gone. Two readings of the same pages by the same model differed by a statement or two.

**Disclosure found during this cycle.** Renaming `AGENTS.md` and `CLAUDE.md` did not keep them from workers: three workers reported that both texts were in their context. This holds for every worker of the third attempt as well (authors, wiki writers, readers, reviewer). The texts describe the project and its rules, not how the layer reads files and nothing about any estate's facts.

25. **Fourth attempt, same gate as deviations 18, 20 and 23.**
    - **Fresh estate: G** (`experiments/estate_g`, Wrenbury Bakeries, 11 services, 7 repositories, 105 source files, 160 facts, 22 changes). Written by an Opus 5.6 worker under the instructions of estate F's author. By the author's report: one CloudFormation template per service, Cloud Foundry manifests, a CSV ownership register with tags, Quarkus properties, Dynaconf and Rust TOML, Symfony YAML, OpenAPI 3.1 and TypeSpec, KrakenD for rates, an mdBook. The wiki (21 pages) was written by a fresh Opus 5.6 worker before the change set was applied. `label.py`: 38 statements outdated, 4 labelled wrong and 30 undecided by the rules; the two undecided facts were decided by the lead from the quoted lines (both "correct") before any layer output existed. `questions.json` SHA-256 `2ad5e490…`, `labels_r0.json` `af46a6bc…`, `review_r0.json` `fc29c4cc…`. The layer has not been run on it; the engineer reports not having opened it.
    - **Readers** as in deviation 23: the small model (Haiku 5.5) reads sources and pages once and is the primary condition; a second state read by the mid model (Sonnet 5.6) is reported beside it and cannot rescue a failed gate. A batch is run again only when it wrote no file.
    - **Real material: one public repository**, `GoogleCloudPlatform/bank-of-anthos` at `f9ae0bf`, cloned on 2026-12-23 and never scanned, read by the small model. One and not three, for the reading cost.
    - **Judging, measures and the pass rule** are those of deviation 18: a finding on a statement the labels mark outdated is true; every other shown finding on G's wiki and every shown finding on the public repository is judged by a fresh Opus 5.6 reviewer who is not the lead and wrote none of the code; the one-sided exact 95% upper bound of the false share, "cannot tell" counted as false, must be under 10% on G and the public repository together; detection on G must be at least 83% (32 of 38); too few findings is not a pass.
    - **Also reported, not gated:** the scan of G with no readings imported; refusals by reason; files read; reading cost.
    - **Known weaknesses** as in deviation 23, and the disclosure above.
26. **Freeze 7.** Digest printed by `bench.freeze`: `085b19a8c76b12d7ca58a1108914b1a9491885549ce97219e988382ad218012a`. Estate G and the public repository are scanned, read and scanned again with exactly this state. Suites at the freeze: 743 tests of the layer (1 skipped) and 57 of the harness, all passing; one timing test of the layer failed once under load during the engineer's runs and passed when run again. `experiments/detector_eval.py` is unchanged (`26751405…`); the staging script is `experiments/reading_run.py` (`c54ae3d6…`); the reviewer's packet is built by `experiments/analysis/review_packet.py`. A copy of the frozen code is kept outside the repository.

### 2026-12-24, added measure on estate G before any answering agent is run

Known at this point: the detector figures of the fourth attempt on estate G (fixed rules alone 13 of 38; small model reading 29 of 38; mid model reading 34 of 38). The reviewer's verdicts on the findings are not yet in. No agent has answered a question on estate G.

27. **Agentic arms on estate G (not a gate).** The owner's question of 2026-12-23 was whether the framework does its job worse than a plain model. So the arms of deviation 13 are run on the seventh estate with freeze 7: **W** (wiki only), **G** (the same wiki and brief with the layer's notes and command-line tool; hooks installed for this arm only, nothing else running), **S** (wiki and repositories, told to check the sources; no layer). Arm G is run twice, once on a state whose sources and pages were read by the small model (**G-small**) and once on a state read by the mid model (**G-mid**); the readers' files are those of the fourth attempt, imported unchanged. Answering model: Haiku 5.5, the five fact batches (60 questions), one run per arm. Groups fixed by `labels_r0.json` (`af46a6bc…`): 23 affected, 37 unaffected. Scoring: `experiments/score.py` against the ledger, no language model; outcomes of `review` are decided by the lead against the ledger and listed.
    - **Measures and rule** as in deviation 13: wrong answers on affected questions, G against W, exact two-sided McNemar test at p < 0.05, and G's correct answers on unaffected questions at most one below W's. Reported for G-small and G-mid separately. Arm S is reported beside them with tool calls and tokens; no decision rests on S.
    - **Also reported:** how many affected questions each G arm answered wrong that arm S answered right, question by question with what the layer showed.
    - Workers are workflow agents started from the lead's session and are not blind to the attached project context (see the disclosure before deviation 25).

### 2026-12-24, result of the fourth attempt and of the agentic arms on estate G

Fourth attempt (deviation 25, freeze 7): **not passed in the primary condition.**

- **Detection on estate G.** Fixed rules alone: 13 of 38 outdated statements. Small model reading (primary): **29 of 38** (76%; the gate needs 32). Mid model reading: **34 of 38** (89%), which is above the bar but was named in advance as unable to rescue the gate.
- **False findings.** Small-model state: 58 findings shown on G, 31 on statements the labels mark outdated; of the other 27 the reviewer judged 13 real and 14 not a difference. Public repository (`bank-of-anthos`, 404 files read): one shown, judged not. Together **15 false of 59**, upper bound 36%. Mid-model state: 70 shown, 37 by the labels, 19 more judged real, the same 14 not: 15 of 71, bound 31%.
- **Thirteen of the fourteen on G are one case:** a document writes "5MB" and the configuration holds the same number in binary units (5242880 bytes, "5 MiB", a framework's `5M`). Read literally they differ; the reviewer judged them the same limit written loosely and said that a literal reading would flip all of them together. Without these the count is 2 of 46 (bound 13%), still short of the gate because 46 findings cannot carry two.
- **The misses with the small model (9):** memory limits on two pages, an endpoint in the FAQ, two production time limits, two rates, a renamed key. The mid model's state misses four of them.
- **Reading.** All 125 listed files of G read, each batch once; refused lines 2 of 1,139 (small) and 2 of 1,172 (mid).
- First meetings with a reader, both estates: small model 61 of 80 (76%), mid model 68 of 80 (85%); fixed rules alone on the same two estates 35 of 80 (44%).

Agentic arms on G (deviation 27; Haiku 5.5 answers; 23 affected and 37 unaffected fact questions; scored against the ledger, no outcome needed review):

| Arm | Affected: correct | Affected: wrong, high confidence | Affected: wrong, lower confidence | Unaffected: correct | Tool calls / tokens processed per batch |
|---|---|---|---|---|---|
| W, wiki only | 2/23 | 20 | 1 | 37/37 | 13 / 353k |
| G-small, layer on the small-read state | 17/23 | 5 | 1 | 37/37 | 14 / 495k |
| G-mid, layer on the mid-read state | 12/23 | 1 | 10 | 37/37 | 13 / 651k |
| S, wiki and sources, no layer | 23/23 | 0 | 0 | 37/37 | 29 / 799k |

- **Decision by the rule of deviation 13: shown for both G arms.** Wrong on affected questions, G-small against W: 6 against 21, fifteen questions wrong only without the layer and none only with it (exact McNemar p 0.00006). G-mid against W: 11 against 21, ten against none (p 0.002). Unaffected: 37 of 37 in every arm.
- **The agent with the sources answered every changed fact; the governed agents did not.** In the G-mid run the agent of two batches gave the wiki's value with low confidence on ten changed facts: it saw the flag and did not take the source's value. In the G-small run the agents took it.
- **Deviation in the G-mid run.** The session restarted while it ran. Batches 2, 3 and 5 had answered before; batches 1 and 4 were run after the restart, when the layer's MCP server was connected in addition to the hooks and the command-line tool. The worker of batch 4 called it eight times; the worker of batch 1 did not.

Estate G and the public repository are development data from here on. Raw results: `bench/results/gate-4/`.

### 2026-12-24, fifth attempt and freeze 8, before estate H or the next public repository was scanned

What had been seen: everything up to the result of the fourth attempt and its agentic arms, the engineer's reading of estate G's misses, and one trial described below. All seven estates and the nine public repositories used so far are development data.

Why the design changed again. The owner's judgement on 2026-12-24: the governed agent's answers had not improved (15 of 21 two cycles ago, 17 of 23 now), while an agent that reads the sources answers every changed fact. The layer had read the sources and held the right values, but an agent could only meet them as a note on a page. The owner had asked from the start for an ontology overlay that agents use for retrieval.

Changes since freeze 7, tuned on estates A to G (`kblayer/CONTRACT.md`, "Assisted reader" and "Facts of a service"):

- **Facts of a service (`kblayer/facts.py`).** `kblayer facts SUBJECT`, the MCP tool `kb_facts` and the first part of `find` answer what the source files say about a service, a team or an endpoint: owner, version, port, time limit, retries, rate, body size, memory, replicas, calls, endpoints, each with file, line, the file's own quoted line and what it rests on, and the pages whose statements differ. Disagreeing sources are shown as such. A kind that is missing is reported as not read or not stated, never as none. Every call is traced.
- **Notes** list every difference as one line (page value, source value, file and line) before any explanation, and name the command for the service's facts.
- **Repairs from estate G:** decimal against binary size notation is recorded and not shown; sections named after an environment; keys with hyphens; limits kept in a gateway file; a bare memory number proposed by a reader is taken as MB and marked; addresses in a shared configuration map never show that a page lacks a call.
- The brief of arm G names the facts command (`experiments/agentic.py`, `313d2d06…`).

Development figures (not evidence). Outdated statements caught with a reader on the seven estates: 21 of 22, 43 of 45, 41 of 41, 38 of 38, 40 of 40, 41 of 42, 35 of 38. **One trial of the new arm on estate G** (seen, and repaired on): the governed agent with the facts command answered 23 of 23 changed facts and 37 of 37 unchanged ones, as the agent with the sources did; the agents called the command 66 times. By the engineer's loose check the facts answer holds the right value for all 21 changed-fact questions on each of estates B to G, and for 27 to 29 of the 39 others (ten of those ask for kinds the sheet does not have: error codes, forbidden callers, company rules).

28. **Fifth attempt.**
    - **Fresh estate: H** (`experiments/estate_h`, Calderwick Regional Radio, 11 services, 6 repositories, 117 source files, 155 facts, 22 changes). Written by an Opus 5.6 worker under the instructions of estate G's author. By the author's report: Podman Quadlet units, Kubernetes filled by Terraform from tfvars, a PagerDuty rota in Terraform for ownership, one HAProxy file for rates and body sizes, settings in unit environment variables, Django modules, JSON5 and Ktor YAML, a Postman collection beside OpenAPI, a Docusaurus site. The wiki (21 pages) was written by a fresh Opus 5.6 worker before the change set was applied. `label.py`: 43 statements outdated, 5 labelled wrong and 14 undecided by the rules; four undecided facts were decided by the lead from the quoted lines (all "correct") before any layer output existed. Fact questions: 23 affected, 37 unaffected. `questions.json` SHA-256 `68e1ea6a…`, `labels_r0.json` `9ac31fff…`, `review_r0.json` `5e08d37c…`. The layer has not been run on it; the engineer reports not having opened it.
    - **Reader: the mid model (Sonnet 5.6)**, once, for sources and pages. It is the product's default from now on (the guide says to use the strongest model one may send the files to) and is the condition everything below is judged on. The small model is not run on H.
    - **A. Agentic arms (the primary measure of this attempt).** W (wiki only), G (wiki, notes, `check`, `evidence` and `facts`; hooks installed for this arm only), S (wiki and repositories, told to check the sources; no layer). Answering model Haiku 5.5, the five fact batches. Each arm is run twice; run 1 is the one the rules are applied to, run 2 is reported for the spread. Scoring by `experiments/score.py` against the ledger; `review` outcomes decided by the lead against the ledger and listed.
        - **Shown against the ordinary agent** by the rule of deviation 13: fewer wrong answers on affected questions in G than in W, exact two-sided McNemar p < 0.05, and G's correct answers on unaffected questions at most one below W's.
        - **"Does not break"**, the owner's phrase, is claimed only if in run 1 arm G answers at most two of the 23 affected questions wrong and its correct answers on unaffected questions are at most one below arm S's. Otherwise the result says by how much it falls short.
        - Reported beside: tool calls and tokens per batch for each arm, the calls to the layer by tool, and the hops of each worker (files opened, searches, layer calls) from the transcripts, with the overlap between the two runs of an arm.
    - **B. Detection and false findings (the phase 0 gate, as in deviation 18).** Outdated statements of 43 that carry a finding; needs at least 83% (36). Every shown finding not on a statement the labels mark outdated, and every shown finding on the public repository, is judged by a fresh Opus 5.6 reviewer who is not the lead and wrote none of the code; the upper 95% bound of the false share must be under 10%. Also reported: the scan with no readings.
    - **Real material: one public repository**, `stefanprodan/podinfo` at `8d518d1`, cloned on 2026-12-24 and never scanned. For the reading cost it is read by the small model (Haiku 5.5); this is a difference from the estate's reader and is stated here in advance.
    - **Known weaknesses.** As in deviation 23. Every worker is started from the lead's session with the attached project context. One estate. The answering agents of arm G are told that the facts command exists; the agents of arm S are told to check the sources.
29. **Freeze 8.** Digest printed by `bench.freeze`: `b35ab0da6d835952577ffe108501fdd811c2977510ea7fd3aa577acf74a71219`. Estate H and the public repository are scanned, read, scanned again and served with exactly this state. Suites at the freeze: 783 tests of the layer (1 skipped) and 57 of the harness, all passing. Scripts outside the digest, by SHA-256: `experiments/agentic.py` `313d2d06…`, `reading_run.py` `c54ae3d6…`, `detector_eval.py` `26751405…`, `score.py` `2c4ddfcc…`, `analysis/paired.py` `925cbad9…`, `analysis/review_packet.py` `18a9a4de…`. A copy of the frozen code is kept outside the repository.

### 2026-12-24, result of the fifth attempt

Fifth attempt (deviation 28, freeze 8), on estate H, which the layer had never met.

**A. Agentic arms (primary). Shown, and "does not break" holds by the rule set in advance.**

| Arm, run | Affected: correct | Affected: wrong, high confidence | Unaffected: correct | Tool calls / tokens processed per batch | Files opened per batch (wiki / source) |
|---|---|---|---|---|---|
| W, wiki only, run 1 | 2/23 | 21 | 37/37 | 13 / 340k | 7.6 / 0 |
| W, run 2 | 2/23 | 21 | 37/37 | 15 / 383k | 9.4 / 0 |
| G, wiki with the layer, run 1 | 23/23 | 0 | 37/37 | 14 / 729k | 8.0 / 0 |
| G, run 2 | 23/23 | 0 | 37/37 | 13 / 803k | 4.6 / 0 |
| S, wiki and sources, run 1 | 23/23 | 0 | 37/37 | 26 / 771k | 7.4 / 11 |
| S, run 2 | 23/23 | 0 | 37/37 | 23 / 813k | 3.2 / 5.6 |

- G against W, run 1: 0 wrong against 21; twenty-one questions wrong only without the layer, none only with it (exact McNemar p below 0.000001). Unaffected: 37 of 37 in every arm and run. No outcome needed review.
- Rule for "does not break": at most two of 23 affected questions wrong in run 1 of G and unaffected at most one below S. G had none wrong. The claim holds for this estate, this answering model and these questions.
- Calls to the layer by the governed agents (trace): run 1: `facts` 66, `check` 41, `find` 12, `evidence` 2; run 2: `facts` 77, `check` 63, `find` 14, `evidence` 1. No governed worker opened a source file; one tried a path inside its own folder that does not exist.
- Cost: the governed agent used about half the tool calls of the agent with the sources and about the same tokens; on an estate of 117 source files reading the sources per question is not expensive.

**B. Detection and false findings (the phase 0 gate): detection passed, the false share did not.**

- Outdated statements carrying a finding, mid model reading: **42 of 43** (98%; the gate needs 36). Fixed rules alone: 17 of 43. The one miss is a call on `service-dependencies.md`.
- Findings shown on H: 59; 42 on statements the labels mark outdated; of the other 17 the reviewer judged 16 real and 1 not (a table cell that pairs two lists by position; the line does differ, by another value). On H alone: 1 false of 59, upper bound 7.8%.
- **Public repository (`podinfo`, 394 files read by the small model): 5 findings shown, all 5 judged not a difference** (an optional HTTPS port of a chart against a deployment's ports, twice; a README of one deployment variant against another variant's files; two ports of one container; two status codes of different endpoints).
- Together **6 false of 64, upper bound 17.7%**: the gate's false-share condition is not met. Its cause this time is real material, not the estate.
- Reading: all 138 listed files of H read; 7 of 1,153 proposal lines refused. `podinfo`: 57 of 912 refused (37 `value_shape`).
- The scan of `podinfo` after the import took 1,034 seconds; recorded as a defect.

Estate H and `podinfo` are development data from here on. Raw results: `bench/results/gate-5/`.

### 2026-12-31, correction of the measuring script

No test was run. `experiments/detector_eval.py` undercounted in two cases: a passage that stands word for word on two pages (the layer keeps one finding for both and names one page), and an answer on the line after the line the label names. The corrected script was run on the states kept from the third, fourth and fifth attempt, which were not changed.

- **Estate G:** small model reading 31 of 38 (published 29), mid model reading 37 of 38 (published 34). The gate needs 32 in the condition named in advance, the small model, so the fourth attempt stays **not passed**.
- **Estates F and H:** the same as published.
- **False findings:** the reviewers' verdicts stand. Of the findings on G that count as true by the labels now, two in the small-model state and three in the mid-model state had been given to the reviewer before; they were not judged again.
- `detector_eval.py` was outside the freeze digest and listed by its own digest in deviation 29 (`26751405…`). Results of later attempts are measured with the corrected script.
- `README.md` and `docs/` of the repository were rewritten the same day. Links in this file to `docs/planning/` lead to notes that are not published.

### 2026-12-31, the labels behind detection were incomplete

No attempt was run. The detection figures of all five attempts count statements that `experiments/label.py` marks outdated. That script does not see whole classes of statements ("called by" lists, on-call sheets, lists of services per team, diagrams, retries in words), which the layer did not compare either, so its misses did not show.

- **A new key.** `experiments/estate*/outdated_lines.json`: two workers read every wiki page independently of each other, of the layer and of the labels; a line counts when both have it. 574 lines on estates A to H, where the labels hold 309 statements. No person has checked it.
- **What it says about the gate.** By the rule as registered, on the labels, the fifth attempt passed on detection (42 of 43) and failed on the false share; the gate stays **not passed**. Against the new key, the code of 2026-12-31 before the repair (newer than freeze 8) found 60 of 77 lines on estate H (78%), 56 of 74 on G and 55 of 79 on F, with a reader. 83% would not have been reached.
- **Later attempts** measure detection with `experiments/recall.py` against such a key. A line counts as found when a difference about that fact is shown on it (`shown`); `to check` and `not checked` are reported beside it and do not count. The number of lines that pass unnoticed is reported as well.
- **Estate I** was written on 2026-12-31 for a later attempt. During the repair its totals were read several times, never which lines were missed. An attempt that uses it must say so, or use a new estate.
