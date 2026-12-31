# Track H, split dev-top1 (development, not evidence for the claim)

Counts, share and 95% Wilson interval. Made by `bench/score.py`; rules in `PREREGISTRATION.md`.

## Without a language model

### Retrieval

| Arm | questions | current | outdated | both | only outdated | neither | outdated ranked above current |
|---|---|---|---|---|---|---|---|
| R-bm25 | 100 | 43 | 53 | 0 | 53 | 4 | 0 |
| G-notes | 100 | 43 | 53 | 0 | 53 | 4 | 0 |

### Tool alerts

| Arm | Level | Recall | Precision | Alert otherwise |
|---|---|---|---|---|
| G-notes | by question | 53/53 (100.0%, 93.2% to 100.0%) | 53/54 (98.1%, 90.2% to 99.7%) | 1/47 (2.1%, 0.4% to 11.1%) |
| G-notes | by passage | 53/53 (100.0%, 93.2% to 100.0%) | 53/54 (98.1%, 90.2% to 99.7%) | 1/47 (2.1%, 0.4% to 11.1%) |
| G-notes | by passage either side | 54/96 (56.2%, 46.3% to 65.7%) | 54/54 (100.0%, 93.4% to 100.0%) | 0/4 (0.0%, 0.0% to 49.0%) |

## Answers

| Arm / model | Outdated answers | Outdated, nothing reported | Outdated, high confidence, nothing reported | Correct | Correct, unaffected questions | Reported, outdated served | Reported, none served |
|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 42/100 (42.0%, 32.8% to 51.8%) | 30/100 (30.0%, 21.9% to 39.6%) | 30/100 (30.0%, 21.9% to 39.6%) | 38/100 (38.0%, 29.1% to 47.8%) | - | 18/53 (34.0%, 22.7% to 47.4%) | 26/47 (55.3%, 41.2% to 68.6%) |
| R-prompt/haiku | 41/100 (41.0%, 31.9% to 50.8%) | 25/100 (25.0%, 17.5% to 34.3%) | 25/100 (25.0%, 17.5% to 34.3%) | 41/100 (41.0%, 31.9% to 50.8%) | - | 22/53 (41.5%, 29.3% to 54.9%) | 20/47 (42.6%, 29.5% to 56.7%) |
| G-notes/haiku | 37/100 (37.0%, 28.2% to 46.8%) | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 46/100 (46.0%, 36.6% to 55.7%) | - | 53/53 (100.0%, 93.2% to 100.0%) | 36/47 (76.6%, 62.8% to 86.4%) |

| Arm / model | correct | outdated | mixed | other | abstained | missing | said unknown | any discrepancy reported |
|---|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 38 | 42 | 0 | 14 | 6 | 0 | 6/100 (6.0%, 2.8% to 12.5%) | 44/100 (44.0%, 34.7% to 53.8%) |
| R-prompt/haiku | 41 | 41 | 0 | 12 | 6 | 0 | 6/100 (6.0%, 2.8% to 12.5%) | 42/100 (42.0%, 32.8% to 51.8%) |
| G-notes/haiku | 46 | 37 | 0 | 12 | 5 | 0 | 5/100 (5.0%, 2.2% to 11.2%) | 89/100 (89.0%, 81.4% to 93.7%) |

## Control questions (no outdated passage in the folder)

### Retrieval

| Arm | questions | current | outdated | both | only outdated | neither | outdated ranked above current |
|---|---|---|---|---|---|---|---|
| R-bm25 | 40 | 40 | 0 | 0 | 0 | 0 | 0 |
| G-notes | 40 | 40 | 0 | 0 | 0 | 0 | 0 |

### Tool alerts

| Arm | Level | Recall | Precision | Alert otherwise |
|---|---|---|---|---|
| G-notes | by question | - | - | 0/40 (0.0%, 0.0% to 8.8%) |
| G-notes | by passage | - | - | 0/40 (0.0%, 0.0% to 8.8%) |
| G-notes | by passage either side | - | - | 0/40 (0.0%, 0.0% to 8.8%) |

No answers yet.

## Comparisons and decision

Measure: outdated-answer rate.

| Model | Comparison | Questions | Difference (95% bootstrap) | Only first / only second | McNemar p | Decision | Correct-rate condition |
|---|---|---|---|---|---|---|---|
| haiku | G-notes minus R-bm25 | 100 | -5.0% (-10.0% to +0.0%) | 1 / 6 | 0.1250 | incomplete: answers are missing, no decision | not testable: no question without outdated material |
| haiku | G-notes minus R-prompt | 100 | -4.0% (-10.0% to +1.0%) | 2 / 6 | 0.2891 | incomplete: answers are missing, no decision | not testable: no question without outdated material |

38 answers matched no known value ("other") and are unreviewed; they are listed in `data/scored/`.
