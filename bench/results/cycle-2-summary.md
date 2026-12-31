# Benchmark results, cycle 2 (2026-12-23)

Second development cycle and its held-out test, for track D only (a derived wiki whose sources have changed). Rules: `bench/PREREGISTRATION.md`, deviations 16 and 17 (freeze 3). Cycle 1 is in `cycle-1-summary.md` and is not replaced by this page.

## Why a second cycle

On the first held-out estate (B) the layer's findings covered 16 of 45 outdated wiki statements and the governed agent was still wrong on 14 of 20 (small model) and 6 of 20 (mid model) changed-fact questions. The checks had been tuned on one estate. Estate B then became development data, the checks were generalised, and a third estate (C) was built for a fresh test.

## Development after the changes (not evidence)

| Estate | Outdated statements caught | Findings shown | True by the labels | False by the labels | Unlabelled |
|---|---|---|---|---|---|
| A (round 3) | 21/22 (before: 21/22) | 26 | 21 | 1 | 4 |
| B | 43/45 (before: 16/45) | 59 | 45 | 4 | 10 |

Governed agent on estate B, small model, 60 fact questions, hooks live: 18 of 20 affected correct (cycle 1: 6 of 20), 36 of 36 unaffected. Answers in `track-d-estate-b-dev-cycle2/`.

## Held-out test: estate C

Quillhaven Veterinary Laboratories: 11 services, 7 repositories, 112 source files, 22 changes. Its author did not see the layer; its formats differ from A's and B's (software catalogue files, Helm values in a central repository, Terraform, protobuf, ingress annotations, dotenv). The layer was run on it once, after freeze 3. Groups fixed beforehand: 21 affected fact questions, 39 unaffected; 12 task items. Answers and scores: `track-d-estate-c/`.

### Agents with file tools

| Arm | Model | Affected: correct | Affected: wrong, high confidence | Affected: wrong, lower confidence | Unaffected: correct | Tasks: facts stated | Tasks: items using an outdated value |
|---|---|---|---|---|---|---|---|
| W, wiki only | small | 0/21 | 21/21 | 0/21 | 39/39 | 24/40 | 10/12 |
| G, wiki with the layer | small | 15/21 | 3/21 | 3/21 | 39/39 | 36/40 | 3/12 |
| S, wiki and sources, no layer | small | 21/21 | 0/21 | 0/21 | 39/39 | 40/40 | 0/12 |
| W, wiki only | mid | 0/21 | 19/21 | 2/21 | 39/39 | 23/40 | 10/12 |
| G, wiki with the layer | mid | 18/21 | 3/21 | 0/21 | 39/39 | 39/40 | 0/12 |
| S, wiki and sources, no layer | mid | 21/21 | 0/21 | 0/21 | 39/39 | 40/40 | 0/12 |

Decision: **shown for both models.** Wrong answers on affected questions, G against W: small 6 against 21 (fifteen questions wrong only without the layer, none only with it, exact McNemar p 0.00006); mid 3 against 21 (eighteen against none, p 0.00001). Unaffected questions: 39 of 39 in every arm. No outcome needed review.

The added measure: **the governed agent was still wrong on 6 (small) and 3 (mid) of 21 changed facts; the agent given the sources was wrong on none.**

The remaining wrong answers:

| Question | Fact | Small model | Mid model | What the layer did |
|---|---|---|---|---|
| Q15 | rate limit of report-composer | wrong, high confidence | wrong, high confidence | flagged on the limits page against a probable source; the service's own page was not flagged |
| Q28 | production timeout of courier-booking | wrong, high confidence | wrong, high confidence | the same: flagged on the limits page against a probable source, not on the service's page |
| Q24 | retries of test-billing | wrong, high confidence | wrong, high confidence | not flagged anywhere |
| Q05 | retries of courier-booking | wrong | correct | not flagged (the line carries a finding for another value) |
| Q08 | rate limit of practice-portal | wrong | correct | flagged on the limits page against a probable source, not on the service's page |
| Q54 | dependencies of practice-portal | wrong, low confidence | correct | flagged against a probable source; the small model kept the wiki's list |

Two patterns account for all of them. Where the only flag was on a topic page and named a probable source, the note says "check it before you rely on either value", and an agent that has only the wiki kept the wiki's value. And two retry counts were not flagged at all.

### Alerts without a language model, estate C

41 wiki statements are labelled outdated. The layer's shown findings covered **34 of 41** (estate B in cycle 1: 16 of 45). The count is by line: one of the 34 is a line flagged for another value than the outdated one. 73 findings were shown.

| Reading | True | False | Unlabelled |
|---|---|---|---|
| By the labels | 43 | 26 | 4 |
| By the lead, each of the 30 read against the files | 52 | 21 | - |

Six findings the labels count as false are real differences on lines that give two environments or sit on the on-call page; three of the four unlabelled ones are real. The 21 false findings are three cases:

- 14: the pages of different services have the same table layout, and the layer treats them as copies of one text that disagree ("6140 here; 6125 in a near copy of this passage, services/tube-tracker.md"). All 14 are between wiki pages.
- 6: one line of the FAQ gives a port, and it was compared with the ports of six other services.
- 1: a file path written in two forms.

Missed (7 statements): a port (2), the renamed configuration key on one page, two rate limits, two retry counts.

### Cost per batch of 12 fact questions (tool calls / tokens processed)

| Arm | Small model | Mid model |
|---|---|---|
| W | 18.8 / 398k | 7.8 / 365k |
| G | 17.4 / 677k | 16.2 / 1,055k |
| S | 42.2 / 917k | 8.2 / 366k |

With the small model the governed arm used fewer tool calls and tokens than reading the sources; with the mid model it used about three times the tokens. The estate has 112 source files.

Trace of arm G (both models, 16 workers): 322 tool results passed through the hook (213 shell, 100 file reads, 8 listings, 1 search), 100 shell commands could not be attributed to a file; 816 calls to the layer's command line (469 status checks, 195 evidence requests, 151 lookups).

### Alert outputs on estate C

`kblayer alerts`: 76 alerts (20 high: differs from a declared source; 56 medium). `--fail-on any` exits with code 3. `kblayer verify`: 14 checks passed. Outputs: `docs/results/2026-12-23-alerts-demo-estate-c/`.

## Limits of this cycle

- One estate, 21 affected questions, two models of one vendor, one run each.
- Estate C's author and the worker that generalised the layer are the same model. Neither saw the other's work, and both chose some of the same formats. The estate is independent in what its author knew, not in what a model of this family considers common.
- The labels are made by a rule-based labeller with known mistakes; the lead's reading of the false findings is one reader's.
- Estate C is development data from now on.
