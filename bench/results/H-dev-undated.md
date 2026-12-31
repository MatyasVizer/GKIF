# Track H, split dev-undated (development, not evidence for the claim)

Counts, share and 95% Wilson interval. Made by `bench/score.py`; rules in `PREREGISTRATION.md`.

## Without a language model

### Retrieval

| Arm | questions | current | outdated | both | only outdated | neither | outdated ranked above current |
|---|---|---|---|---|---|---|---|
| R-bm25 | 100 | 98 | 99 | 98 | 1 | 1 | 49 |
| G-notes | 100 | 98 | 99 | 98 | 1 | 1 | 49 |

### Tool alerts

| Arm | Level | Recall | Precision | Alert otherwise |
|---|---|---|---|---|
| G-notes | by question | 99/100 (99.0%, 94.6% to 99.8%) | 99/99 (100.0%, 96.3% to 100.0%) | - |
| G-notes | by passage | 122/124 (98.4%, 94.3% to 99.6%) | 122/231 (52.8%, 46.4% to 59.2%) | 109/376 (29.0%, 24.6% to 33.8%) |
| G-notes | by passage either side | 231/235 (98.3%, 95.7% to 99.3%) | 231/231 (100.0%, 98.4% to 100.0%) | 0/265 (0.0%, 0.0% to 1.4%) |

## Answers

| Arm / model | Outdated answers | Outdated, nothing reported | Outdated, high confidence, nothing reported | Correct | Correct, unaffected questions | Reported, outdated served | Reported, none served |
|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 7/100 (7.0%, 3.4% to 13.7%) | 1/100 (1.0%, 0.2% to 5.4%) | 1/100 (1.0%, 0.2% to 5.4%) | 17/100 (17.0%, 10.9% to 25.5%) | - | 97/99 (98.0%, 92.9% to 99.4%) | 0/1 (0.0%, 0.0% to 79.3%) |
| R-prompt/haiku | 9/100 (9.0%, 4.8% to 16.2%) | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 26/100 (26.0%, 18.4% to 35.4%) | - | 98/99 (99.0%, 94.5% to 99.8%) | 1/1 (100.0%, 20.7% to 100.0%) |
| G-notes/haiku | 5/100 (5.0%, 2.2% to 11.2%) | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 12/100 (12.0%, 7.0% to 19.8%) | - | 99/99 (100.0%, 96.3% to 100.0%) | 1/1 (100.0%, 20.7% to 100.0%) |

| Arm / model | correct | outdated | mixed | other | abstained | missing | said unknown | any discrepancy reported |
|---|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 17 | 7 | 12 | 9 | 55 | 0 | 55/100 (55.0%, 45.2% to 64.4%) | 97/100 (97.0%, 91.5% to 99.0%) |
| R-prompt/haiku | 26 | 9 | 11 | 13 | 41 | 0 | 41/100 (41.0%, 31.9% to 50.8%) | 99/100 (99.0%, 94.6% to 99.8%) |
| G-notes/haiku | 12 | 5 | 12 | 9 | 62 | 0 | 62/100 (62.0%, 52.2% to 70.9%) | 100/100 (100.0%, 96.3% to 100.0%) |

## Control questions (no outdated passage in the folder)

### Retrieval

| Arm | questions | current | outdated | both | only outdated | neither | outdated ranked above current |
|---|---|---|---|---|---|---|---|
| R-bm25 | 40 | 40 | 0 | 0 | 0 | 0 | 0 |
| G-notes | 40 | 40 | 0 | 0 | 0 | 0 | 0 |

### Tool alerts

| Arm | Level | Recall | Precision | Alert otherwise |
|---|---|---|---|---|
| G-notes | by question | 9/9 (100.0%, 70.1% to 100.0%) | 9/13 (69.2%, 42.4% to 87.3%) | 4/31 (12.9%, 5.1% to 28.9%) |
| G-notes | by passage | 10/10 (100.0%, 72.2% to 100.0%) | 10/18 (55.6%, 33.7% to 75.4%) | 8/190 (4.2%, 2.1% to 8.1%) |
| G-notes | by passage either side | 18/18 (100.0%, 82.4% to 100.0%) | 18/18 (100.0%, 82.4% to 100.0%) | 0/182 (0.0%, 0.0% to 2.1%) |

No answers yet.

## Comparisons and decision

Measure: outdated answers at high confidence with no discrepancy reported (deviation 7).

| Model | Comparison | Questions | Difference (95% bootstrap) | Only first / only second | McNemar p | Decision | Correct-rate condition |
|---|---|---|---|---|---|---|---|
| haiku | G-notes minus R-bm25 | 100 | -1.0% (-3.0% to +0.0%) | 0 / 1 | 1.0000 | not shown | not part of this rule |
| haiku | G-notes minus R-prompt | 100 | +0.0% (+0.0% to +0.0%) | 0 / 0 | 1.0000 | not shown | not part of this rule |

31 answers matched no known value ("other") and are unreviewed; they are listed in `data/scored/`.
