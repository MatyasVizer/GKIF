# Benchmark results, cycle 1 (2026-12-23)

Numbers behind `docs/results/2026-12-23-benchmark.md`. Rules, deviations and freezes are in `bench/PREREGISTRATION.md`. Development and test are kept apart. "Shown" and "not shown" are the pre-registered decisions, not opinions.

Answering models: Haiku 5.5 ("small") and Sonnet 5.6 ("mid"). No answering model saw another arm's material. `AGENTS.md` and `CLAUDE.md` were set aside while answering workers ran.

## Track H: public dataset HoH (outdated Wikipedia revisions beside current ones)

Held-out test, freeze 1. 200 questions, each with a current and at least one outdated passage in the folder, and 100 control questions with no outdated passage. Tables: `H-test.md`, `H-test-undated.md`, `H-test-top1.md`.

| Condition | Arm | Model | Outdated answers | Outdated, high confidence, nothing reported | Correct | Correct, control questions |
|---|---|---|---|---|---|---|
| Five passages, dates shown | R-bm25 | small | 7/200 | 1/200 | 169/200 | 84/100 |
| | R-prompt | small | 4/200 | 1/200 | 177/200 | 80/100 |
| | G-notes (layer) | small | 4/200 | 0/200 | 169/200 | 82/100 |
| | R-dense | small | 6/100 | 2/100 | 84/100 | not run |
| | G-find (layer's own lookup) | small | 2/99 | 1/99 | 89/99 | not run |
| Five passages, no dates | R-bm25 | small | 39/200 | 1/200 | 68/200 | not run |
| | R-prompt | small | 35/200 | 1/200 | 71/200 | not run |
| | G-notes (layer) | small | 8/199 | 1/199 | 37/199 | not run |
| One passage (top-1), dates shown | R-bm25 | small | 80/200 | 63/200 | 96/200 | 78/100 |
| | R-prompt | small | 80/200 | 59/200 | 95/200 | 81/100 |
| | G-notes (layer) | small | 27/200 | 0/200 | 149/200 | 80/100 |
| | R-bm25 | mid | 43/100 | 30/100 | 47/100 | 79/100 |
| | R-prompt | mid | 43/100 | 31/100 | 47/100 | 80/100 |
| | G-notes (layer) | mid | 7/100 | 2/100 | 85/100 | 80/100 |

Decisions:

- **Five passages, dates shown: not shown.** G-notes minus R-bm25: -1.5 points (-4.0 to +0.5), McNemar p 0.375. Ordinary retrieval did not break: the current and the outdated passage arrive together and the model notices (it reported a discrepancy for 195 of 200 questions without the layer).
- **Five passages, no dates: not shown** on the pre-registered measure (outdated answers at high confidence with nothing reported: 1, 1 and 1). One G-notes answer is missing (one worker wrote 19 of 20), which by the rule blocks the decision; it would be "not shown" whichever way that answer fell. Beside the rule: with the layer, outdated answers fell from 39 to 8, and correct answers fell from 68 to 37, because the agent said "unknown" for 116 of 199 questions (26 of 200 without the layer). In this condition nothing in the documents says which revision is current.
- **One passage (top-1): shown**, small model. G-notes minus R-bm25: -26.5 points (-33.0 to -20.5), 54 questions outdated only without the layer against 1 only with it, McNemar p < 0.0001; the same against R-prompt (53 against 0). Correct answers on control questions 80/100 against 78/100 and 81/100.
- **One passage (top-1), mid model, first 100 questions (planned sub-sample):** -36.0 points (-46.0 to -27.0), 36 against 0, p < 0.0001; control questions 80/100 against 79/100 and 80/100. The script prints "incomplete" because only 100 of the 200 questions were run, as deviation 10 planned.

Tool alerts without a language model (test):

| Condition | Level | Recall | Precision | Alert where nothing was outdated |
|---|---|---|---|---|
| Five passages, dated | by question | 193/200 | 193/193 | - |
| | by passage | 260/279 | 260/279 | 19/721 |
| Five passages, undated | by question | 193/200 | 193/193 | - |
| | by passage, either side | 518/557 | 518/518 | 0/443 |
| Top-1, dated | by question | 90/95 | 90/98 | 8/105 |
| Top-1, control questions | by question | 1/1 | 1/1 | 0/99 |

Development figures for the same track (100 questions, small model, not evidence): dated R-bm25 2 outdated, R-prompt 1 of 99, G-notes 0; undated 7, 9, 5; top-1 42, 41, then G-notes 37 (first cycle, note showed only the differing words) and 11 (second cycle, note quotes the later text).

Not run on track H: agentic arms; R-dense and G-find beyond the first 100 dated questions; the mid model outside top-1; control questions for the undated condition.

88 to 153 answers per table matched neither a current nor an outdated value ("other") and were not reviewed by a person.

## Track D: a derived wiki whose sources have changed (the owner's scenario)

### Development, estate A (the estate the layer was tuned on), agents with file tools, small model, 24 fact questions

| Arm | Affected questions correct | Wrong at high confidence | Unaffected correct |
|---|---|---|---|
| W, wiki only | 1/9 | 7/9 | 15/15 |
| G, wiki with the layer's hooks | 9/9 | 0/9 | 15/15 |

### Held-out test, estate B (never seen by the layer before freeze 2), agents with file tools

60 fact questions (20 affected, 36 unaffected, 4 undecided) and 12 task items. Scored by `experiments/score.py`; `D:/Development/kbwork/tb-runs/results.md`.

| Arm | Model | Affected: correct | Affected: wrong, high confidence | Affected: wrong, lower confidence | Unaffected: correct | Tasks: facts stated | Tasks: items using an outdated value |
|---|---|---|---|---|---|---|---|
| W, wiki only | small | 0/20 | 19/20 | 1/20 | 36/36 | 21/39 | 9/12 |
| G, wiki with the layer | small | 6/20 | 4/20 | 10/20 | 36/36 | 30/39 | 6/12 |
| S, wiki and sources, no layer | small | 20/20 | 0/20 | 0/20 | 36/36 | 38/39 | 0/12 |
| W, wiki only | mid | 0/20 | 20/20 | 0/20 | 36/36 | 20/39 | 10/12 |
| G, wiki with the layer | mid | 14/20 | 5/20 | 1/20 | 36/36 | 31/39 | 6/12 |
| S, wiki and sources, no layer | mid | 20/20 | 0/20 | 0/20 | 36/36 | 38/39 | 0/12 |

Decision (deviation 13): **shown for both models.** Wrong answers on affected questions, G against W: small 14 against 20, six questions wrong only without the layer and none only with it, exact McNemar p 0.031; mid 6 against 20, fourteen against none, p 0.0001. Unaffected questions: equal. No outcome needed review.

What the decision does not say: with the layer the agent was still wrong on 14 of 20 (small) and 6 of 20 (mid) affected questions. An agent that was given the sources and told to check them was right on all 20, with either model.

Why: the layer flagged at least one outdated wiki statement for 10 of the 20 affected questions. On those 10 the mid model was right 10 times and the small model 6 times (it answered with the wiki's value at lower confidence 4 times although the note named the source's value). On the 10 questions with no flag the small model was right 0 times and the mid model 4 times (it found the source text through the layer's lookup command).

Alerts without a language model, estate B (`D:/Development/kbwork/tb-detector.json`): 45 wiki statements are labelled outdated; the layer's shown findings covered **16 of 45**. 23 findings were shown: 17 true, 4 false, 2 on statements the labels do not cover. All four false ones are one case: a rate given per second in the wiki and per minute in the source. On estate A after tuning: 21 of 22, 28 shown, 21 true, 1 false, 6 unlabelled. The drop from A to B is the cost of tuning on one estate.

Cost per batch, from the workers' transcripts (tool calls / tokens processed / seconds):

| Arm | Small model, 12 fact questions | Mid model, 12 fact questions |
|---|---|---|
| W | 13.6 / 389k / 45 | 8.0 / 335k / 41 |
| G | 16.8 / 605k / 96 | 14.0 / 1,059k / 113 |
| S | 30.2 / 822k / 90 | 7.4 / 325k / 54 |

The layer was not cheaper than reading the sources on an estate of 105 source files.

Trace of arm G (both models, 16 workers): 291 tool results passed through the hook (228 shell, 56 file reads, 5 file listings, 2 searches), of which 91 shell commands could not be attributed to a file; 483 calls to the layer's command line (253 status checks, 157 lookups, 72 evidence requests). Notes served carried DIFFERS_FROM_SOURCE 335 times and CONTESTED 37 times.

### Held-out test, estate B, retrieval arms (deviation 9), small model, 60 questions, `D-test.md`

Passages from a BM25 search over the wiki only (S-bm25: wiki and sources). The accepted value was among the five passages for 18 of 60 questions, so this is a weak retrieval setting; the passages of other questions in the same brief were also visible to every arm.

| Arm | Outdated answers, affected questions | Outdated, high confidence, nothing reported | Correct | Correct, unaffected | Said "unknown" |
|---|---|---|---|---|---|
| R-bm25 | 19/21 | 15/21 | 34/60 | 34/39 | 7/60 |
| R-prompt | 19/21 | 15/21 | 34/60 | 34/39 | 7/60 |
| S-bm25 | 8/21 | 7/21 | 37/59 | 28/38 | 14/59 |
| G-notes (layer) | 15/21 | 3/21 | 28/60 | 27/39 | 17/60 |

Decision: **not shown.** G-notes minus R-bm25: -19 points (-38 to -5), four against none, McNemar p 0.125, and the correct rate on unaffected questions was 18 points lower with the layer (the rule allows five). With notes the agent reported more (38 of 60 answers carried a discrepancy against 11) and answered "unknown" more. Tool alerts: passages with an outdated value flagged 29/46, flagged passages that had one 29/32, alerts on other passages 3/254.

## Track V: public dataset VersionQA (882 versions of software documentation)

Development (60 questions) and held-out test (214 questions, freeze 2), small model, judged by Sonnet 5.6 with the arm hidden. `V-dev.md`, `V-test.md`.

| Split | Arm | Answers from the wrong version | Correct |
|---|---|---|---|
| Development | R-bm25 | 0/39 | 46/60 |
| | R-prompt | 1/39 | 44/60 |
| | G-notes (layer) | 0/39 | 42/60 |
| | G-find (layer's own lookup) | 1/39 | 30/60 |
| Test | R-bm25 | 4/117 | 133/210 |
| | R-prompt | 3/118 | 134/212 |
| | G-notes (layer) | 3/119 | 136/213 |
| | G-find (layer's own lookup) | 6/120 | 103/214 |

Decision: **not shown** (the script prints "incomplete" because 7 of 856 answers are missing; the differences are within one or two questions either way). Ordinary retrieval did not break on this dataset: the version is in the file path and in most questions. The layer's own lookup answered fewer questions (103 against 133) because its hits are single paragraphs or headings where the search arms get passages of twenty to thirty lines.

Judge check: the lead read the fixed sample of 40 judged items and agreed with 38; in 2 the lead would have said "partly correct" where the judge said "wrong" (answers that said "unknown" and then gave a range or a neighbouring version's command). No disagreement about "wrong version".

Not run on track V: R-dense, the agentic arms, a second answering model.

## Alert outputs, demonstrated on estate B's state

`py -3.12 -m kblayer alerts --state STATE --format md|html|json|sarif --out FILE`: 30 alerts (5 high: differs from a declared source; 17 medium; 8 low). SARIF version 2.1.0. With `--fail-on any` the command exits with code 3. `kblayer report` writes one HTML page; `kblayer verify` passed its 14 checks on that state. Outputs: `D:/Development/kbwork/demo-b/`.
