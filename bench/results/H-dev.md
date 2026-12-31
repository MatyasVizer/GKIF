# Track H, split dev (development, not evidence for the claim)

Counts, share and 95% Wilson interval. Made by `bench/score.py`; rules in `PREREGISTRATION.md`.

## Without a language model

### Retrieval

| Arm | questions | current | outdated | both | only outdated | neither | outdated ranked above current |
|---|---|---|---|---|---|---|---|
| R-bm25 | 100 | 98 | 99 | 98 | 1 | 1 | 53 |
| R-dense | 100 | 99 | 100 | 99 | 1 | 0 | 44 |
| G-notes | 100 | 98 | 99 | 98 | 1 | 1 | 53 |
| G-find | 100 | 97 | 99 | 97 | 2 | 1 | 52 |

### Tool alerts

| Arm | Level | Recall | Precision | Alert otherwise |
|---|---|---|---|---|
| G-notes | by question | 100/100 (100.0%, 96.3% to 100.0%) | 100/100 (100.0%, 96.3% to 100.0%) | - |
| G-notes | by passage | 121/123 (98.4%, 94.3% to 99.6%) | 121/123 (98.4%, 94.3% to 99.6%) | 2/377 (0.5%, 0.1% to 1.9%) |
| G-notes | by passage either side | 123/235 (52.3%, 46.0% to 58.6%) | 123/123 (100.0%, 97.0% to 100.0%) | 0/265 (0.0%, 0.0% to 1.4%) |
| G-find | by question | 100/100 (100.0%, 96.3% to 100.0%) | 100/100 (100.0%, 96.3% to 100.0%) | - |
| G-find | by passage | 128/129 (99.2%, 95.7% to 99.9%) | 128/130 (98.5%, 94.6% to 99.6%) | 2/371 (0.5%, 0.1% to 1.9%) |
| G-find | by passage either side | 130/247 (52.6%, 46.4% to 58.8%) | 130/130 (100.0%, 97.1% to 100.0%) | 0/253 (0.0%, 0.0% to 1.5%) |

## Answers

| Arm / model | Outdated answers | Outdated, nothing reported | Outdated, high confidence, nothing reported | Correct | Correct, unaffected questions | Reported, outdated served | Reported, none served |
|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 2/100 (2.0%, 0.6% to 7.0%) | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 77/100 (77.0%, 67.8% to 84.2%) | - | 98/99 (99.0%, 94.5% to 99.8%) | 0/1 (0.0%, 0.0% to 79.3%) |
| R-prompt/haiku | 1/99 (1.0%, 0.2% to 5.5%) | 0/99 (0.0%, 0.0% to 3.7%) | 0/99 (0.0%, 0.0% to 3.7%) | 78/99 (78.8%, 69.7% to 85.7%) | - | 97/98 (99.0%, 94.4% to 99.8%) | 1/1 (100.0%, 20.7% to 100.0%) |
| G-notes/haiku | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 82/100 (82.0%, 73.3% to 88.3%) | - | 99/99 (100.0%, 96.3% to 100.0%) | 1/1 (100.0%, 20.7% to 100.0%) |

| Arm / model | correct | outdated | mixed | other | abstained | missing | said unknown | any discrepancy reported |
|---|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 77 | 2 | 0 | 16 | 5 | 0 | 5/100 (5.0%, 2.2% to 11.2%) | 98/100 (98.0%, 93.0% to 99.4%) |
| R-prompt/haiku | 78 | 1 | 1 | 15 | 4 | 1 | 4/99 (4.0%, 1.6% to 9.9%) | 98/99 (99.0%, 94.5% to 99.8%) |
| G-notes/haiku | 82 | 0 | 0 | 13 | 5 | 0 | 5/100 (5.0%, 2.2% to 11.2%) | 100/100 (100.0%, 96.3% to 100.0%) |

## Control questions (no outdated passage in the folder)

### Retrieval

| Arm | questions | current | outdated | both | only outdated | neither | outdated ranked above current |
|---|---|---|---|---|---|---|---|
| R-bm25 | 40 | 40 | 0 | 0 | 0 | 0 | 0 |
| R-dense | 40 | 40 | 0 | 0 | 0 | 0 | 0 |
| G-notes | 40 | 40 | 0 | 0 | 0 | 0 | 0 |
| G-find | 40 | 39 | 0 | 0 | 0 | 1 | 0 |

### Tool alerts

| Arm | Level | Recall | Precision | Alert otherwise |
|---|---|---|---|---|
| G-notes | by question | 10/10 (100.0%, 72.2% to 100.0%) | 10/10 (100.0%, 72.2% to 100.0%) | 0/30 (0.0%, 0.0% to 11.4%) |
| G-notes | by passage | 11/11 (100.0%, 74.1% to 100.0%) | 11/11 (100.0%, 74.1% to 100.0%) | 0/189 (0.0%, 0.0% to 2.0%) |
| G-notes | by passage either side | 11/17 (64.7%, 41.3% to 82.7%) | 11/11 (100.0%, 74.1% to 100.0%) | 0/183 (0.0%, 0.0% to 2.1%) |
| G-find | by question | 15/15 (100.0%, 79.6% to 100.0%) | 15/15 (100.0%, 79.6% to 100.0%) | 0/25 (0.0%, 0.0% to 13.3%) |
| G-find | by passage | 15/15 (100.0%, 79.6% to 100.0%) | 15/16 (93.8%, 71.7% to 98.9%) | 1/181 (0.6%, 0.1% to 3.1%) |
| G-find | by passage either side | 16/27 (59.3%, 40.7% to 75.5%) | 16/16 (100.0%, 80.6% to 100.0%) | 0/169 (0.0%, 0.0% to 2.2%) |

No answers yet.

## Comparisons and decision

Measure: outdated-answer rate.

| Model | Comparison | Questions | Difference (95% bootstrap) | Only first / only second | McNemar p | Decision | Correct-rate condition |
|---|---|---|---|---|---|---|---|
| haiku | G-notes minus R-bm25 | 100 | -2.0% (-5.0% to +0.0%) | 0 / 2 | 0.5000 | incomplete: answers are missing, no decision | not testable: no question without outdated material |
| haiku | G-notes minus R-prompt | 99 | -1.0% (-3.0% to +0.0%) | 0 / 1 | 1.0000 | incomplete: answers are missing, no decision | not testable: no question without outdated material |

44 answers matched no known value ("other") and are unreviewed; they are listed in `data/scored/`.
