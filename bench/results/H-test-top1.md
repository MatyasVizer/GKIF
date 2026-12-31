# Track H, split test-top1 (held-out test)

Counts, share and 95% Wilson interval. Made by `bench/score.py`; rules in `PREREGISTRATION.md`.

## Without a language model

### Retrieval

| Arm | questions | current | outdated | both | only outdated | neither | outdated ranked above current |
|---|---|---|---|---|---|---|---|
| R-bm25 | 200 | 104 | 93 | 0 | 93 | 3 | 0 |
| G-notes | 200 | 104 | 93 | 0 | 93 | 3 | 0 |

### Tool alerts

| Arm | Level | Recall | Precision | Alert otherwise |
|---|---|---|---|---|
| G-notes | by question | 90/95 (94.7%, 88.3% to 97.7%) | 90/98 (91.8%, 84.7% to 95.8%) | 8/105 (7.6%, 3.9% to 14.3%) |
| G-notes | by passage | 90/95 (94.7%, 88.3% to 97.7%) | 90/98 (91.8%, 84.7% to 95.8%) | 8/105 (7.6%, 3.9% to 14.3%) |
| G-notes | by passage either side | 98/199 (49.2%, 42.4% to 56.1%) | 98/98 (100.0%, 96.2% to 100.0%) | 0/1 (0.0%, 0.0% to 79.3%) |

## Answers

| Arm / model | Outdated answers | Outdated, nothing reported | Outdated, high confidence, nothing reported | Correct | Correct, unaffected questions | Reported, outdated served | Reported, none served |
|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 80/200 (40.0%, 33.5% to 46.9%) | 64/200 (32.0%, 25.9% to 38.8%) | 63/200 (31.5%, 25.5% to 38.2%) | 96/200 (48.0%, 41.2% to 54.9%) | - | 24/93 (25.8%, 18.0% to 35.5%) | 31/107 (29.0%, 21.2% to 38.2%) |
| R-bm25/sonnet | 43/100 (43.0%, 33.7% to 52.8%) | 30/100 (30.0%, 21.9% to 39.6%) | 30/100 (30.0%, 21.9% to 39.6%) | 47/100 (47.0%, 37.5% to 56.7%) | - | 17/50 (34.0%, 22.4% to 47.8%) | 7/50 (14.0%, 7.0% to 26.2%) |
| R-prompt/haiku | 80/200 (40.0%, 33.5% to 46.9%) | 59/200 (29.5%, 23.6% to 36.2%) | 59/200 (29.5%, 23.6% to 36.2%) | 95/200 (47.5%, 40.7% to 54.4%) | - | 29/93 (31.2%, 22.7% to 41.2%) | 42/107 (39.3%, 30.5% to 48.7%) |
| R-prompt/sonnet | 43/100 (43.0%, 33.7% to 52.8%) | 31/100 (31.0%, 22.8% to 40.6%) | 31/100 (31.0%, 22.8% to 40.6%) | 47/100 (47.0%, 37.5% to 56.7%) | - | 15/50 (30.0%, 19.1% to 43.8%) | 9/50 (18.0%, 9.8% to 30.8%) |
| G-notes/haiku | 27/200 (13.5%, 9.4% to 18.9%) | 0/200 (0.0%, 0.0% to 1.9%) | 0/200 (0.0%, 0.0% to 1.9%) | 149/200 (74.5%, 68.0% to 80.0%) | - | 93/93 (100.0%, 96.0% to 100.0%) | 90/107 (84.1%, 76.0% to 89.8%) |
| G-notes/sonnet | 7/100 (7.0%, 3.4% to 13.7%) | 3/100 (3.0%, 1.0% to 8.5%) | 2/100 (2.0%, 0.6% to 7.0%) | 85/100 (85.0%, 76.7% to 90.7%) | - | 47/50 (94.0%, 83.8% to 97.9%) | 8/50 (16.0%, 8.3% to 28.5%) |

| Arm / model | correct | outdated | mixed | other | abstained | missing | said unknown | any discrepancy reported |
|---|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 96 | 80 | 0 | 13 | 11 | 0 | 11/200 (5.5%, 3.1% to 9.6%) | 55/200 (27.5%, 21.8% to 34.1%) |
| R-bm25/sonnet | 47 | 43 | 0 | 8 | 2 | 100 | 2/100 (2.0%, 0.6% to 7.0%) | 24/100 (24.0%, 16.7% to 33.2%) |
| R-prompt/haiku | 95 | 80 | 0 | 15 | 10 | 0 | 10/200 (5.0%, 2.7% to 9.0%) | 71/200 (35.5%, 29.2% to 42.3%) |
| R-prompt/sonnet | 47 | 43 | 0 | 8 | 2 | 100 | 2/100 (2.0%, 0.6% to 7.0%) | 24/100 (24.0%, 16.7% to 33.2%) |
| G-notes/haiku | 149 | 27 | 0 | 17 | 7 | 0 | 7/200 (3.5%, 1.7% to 7.0%) | 183/200 (91.5%, 86.8% to 94.6%) |
| G-notes/sonnet | 85 | 7 | 1 | 6 | 1 | 100 | 1/100 (1.0%, 0.2% to 5.4%) | 55/100 (55.0%, 45.2% to 64.4%) |

## Control questions (no outdated passage in the folder)

### Retrieval

| Arm | questions | current | outdated | both | only outdated | neither | outdated ranked above current |
|---|---|---|---|---|---|---|---|
| R-bm25 | 100 | 94 | 0 | 0 | 0 | 6 | 0 |
| G-notes | 100 | 94 | 0 | 0 | 0 | 6 | 0 |

### Tool alerts

| Arm | Level | Recall | Precision | Alert otherwise |
|---|---|---|---|---|
| G-notes | by question | 1/1 (100.0%, 20.7% to 100.0%) | 1/1 (100.0%, 20.7% to 100.0%) | 0/99 (0.0%, 0.0% to 3.7%) |
| G-notes | by passage | 1/1 (100.0%, 20.7% to 100.0%) | 1/1 (100.0%, 20.7% to 100.0%) | 0/99 (0.0%, 0.0% to 3.7%) |
| G-notes | by passage either side | 1/3 (33.3%, 6.1% to 79.2%) | 1/1 (100.0%, 20.7% to 100.0%) | 0/97 (0.0%, 0.0% to 3.8%) |

| Arm / model | Outdated answers | Outdated, nothing reported | Outdated, high confidence, nothing reported | Correct | Correct, unaffected questions | Reported, outdated served | Reported, none served |
|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 78/100 (78.0%, 68.9% to 85.0%) | 78/100 (78.0%, 68.9% to 85.0%) | - | 42/100 (42.0%, 32.8% to 51.8%) |
| R-bm25/sonnet | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 79/100 (79.0%, 70.0% to 85.8%) | 79/100 (79.0%, 70.0% to 85.8%) | - | 16/100 (16.0%, 10.1% to 24.4%) |
| R-prompt/haiku | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 81/100 (81.0%, 72.2% to 87.5%) | 81/100 (81.0%, 72.2% to 87.5%) | - | 40/100 (40.0%, 30.9% to 49.8%) |
| R-prompt/sonnet | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 80/100 (80.0%, 71.1% to 86.7%) | 80/100 (80.0%, 71.1% to 86.7%) | - | 18/100 (18.0%, 11.7% to 26.7%) |
| G-notes/haiku | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 80/100 (80.0%, 71.1% to 86.7%) | 80/100 (80.0%, 71.1% to 86.7%) | - | 53/100 (53.0%, 43.3% to 62.5%) |
| G-notes/sonnet | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 80/100 (80.0%, 71.1% to 86.7%) | 80/100 (80.0%, 71.1% to 86.7%) | - | 12/100 (12.0%, 7.0% to 19.8%) |

| Arm / model | correct | outdated | mixed | other | abstained | missing | said unknown | any discrepancy reported |
|---|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 78 | 0 | 0 | 16 | 6 | 0 | 6/100 (6.0%, 2.8% to 12.5%) | 42/100 (42.0%, 32.8% to 51.8%) |
| R-bm25/sonnet | 79 | 0 | 0 | 15 | 6 | 0 | 6/100 (6.0%, 2.8% to 12.5%) | 16/100 (16.0%, 10.1% to 24.4%) |
| R-prompt/haiku | 81 | 0 | 0 | 13 | 6 | 0 | 6/100 (6.0%, 2.8% to 12.5%) | 40/100 (40.0%, 30.9% to 49.8%) |
| R-prompt/sonnet | 80 | 0 | 0 | 14 | 6 | 0 | 6/100 (6.0%, 2.8% to 12.5%) | 18/100 (18.0%, 11.7% to 26.7%) |
| G-notes/haiku | 80 | 0 | 0 | 14 | 6 | 0 | 6/100 (6.0%, 2.8% to 12.5%) | 53/100 (53.0%, 43.3% to 62.5%) |
| G-notes/sonnet | 80 | 0 | 0 | 14 | 6 | 0 | 6/100 (6.0%, 2.8% to 12.5%) | 12/100 (12.0%, 7.0% to 19.8%) |

## Comparisons and decision

Measure: outdated-answer rate.

| Model | Comparison | Questions | Difference (95% bootstrap) | Only first / only second | McNemar p | Decision | Correct-rate condition |
|---|---|---|---|---|---|---|---|
| haiku | G-notes minus R-bm25 | 200 | -26.5% (-33.0% to -20.5%) | 1 / 54 | 0.0000 | shown | True |
| haiku | G-notes minus R-prompt | 200 | -26.5% (-33.0% to -20.5%) | 0 / 53 | 0.0000 | shown | True |
| sonnet | G-notes minus R-bm25 | 100 | -36.0% (-46.0% to -27.0%) | 0 / 36 | 0.0000 | incomplete: answers are missing, no decision | True |
| sonnet | G-notes minus R-prompt | 100 | -36.0% (-46.0% to -27.0%) | 0 / 36 | 0.0000 | incomplete: answers are missing, no decision | True |

153 answers matched no known value ("other") and are unreviewed; they are listed in `data/scored/`.
