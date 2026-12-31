# Track H, split test (held-out test)

Counts, share and 95% Wilson interval. Made by `bench/score.py`; rules in `PREREGISTRATION.md`.

## Without a language model

### Retrieval

| Arm | questions | current | outdated | both | only outdated | neither | outdated ranked above current |
|---|---|---|---|---|---|---|---|
| R-bm25 | 200 | 200 | 200 | 200 | 0 | 0 | 95 |
| R-dense | 200 | 200 | 200 | 200 | 0 | 0 | 109 |
| G-notes | 200 | 200 | 200 | 200 | 0 | 0 | 95 |
| G-find | 200 | 197 | 198 | 196 | 2 | 1 | 93 |

### Tool alerts

| Arm | Level | Recall | Precision | Alert otherwise |
|---|---|---|---|---|
| G-notes | by question | 193/200 (96.5%, 93.0% to 98.3%) | 193/193 (100.0%, 98.0% to 100.0%) | - |
| G-notes | by passage | 260/279 (93.2%, 89.6% to 95.6%) | 260/279 (93.2%, 89.6% to 95.6%) | 19/721 (2.6%, 1.7% to 4.1%) |
| G-notes | by passage either side | 279/555 (50.3%, 46.1% to 54.4%) | 279/279 (100.0%, 98.6% to 100.0%) | 0/445 (0.0%, 0.0% to 0.9%) |
| G-find | by question | 191/199 (96.0%, 92.3% to 97.9%) | 191/191 (100.0%, 98.0% to 100.0%) | 0/1 (0.0%, 0.0% to 79.3%) |
| G-find | by passage | 264/284 (93.0%, 89.4% to 95.4%) | 264/283 (93.3%, 89.8% to 95.7%) | 19/706 (2.7%, 1.7% to 4.2%) |
| G-find | by passage either side | 283/552 (51.3%, 47.1% to 55.4%) | 283/283 (100.0%, 98.7% to 100.0%) | 0/438 (0.0%, 0.0% to 0.9%) |

## Answers

| Arm / model | Outdated answers | Outdated, nothing reported | Outdated, high confidence, nothing reported | Correct | Correct, unaffected questions | Reported, outdated served | Reported, none served |
|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 7/200 (3.5%, 1.7% to 7.0%) | 1/200 (0.5%, 0.1% to 2.8%) | 1/200 (0.5%, 0.1% to 2.8%) | 169/200 (84.5%, 78.8% to 88.9%) | - | 195/200 (97.5%, 94.3% to 98.9%) | - |
| R-dense/haiku | 6/100 (6.0%, 2.8% to 12.5%) | 2/100 (2.0%, 0.6% to 7.0%) | 2/100 (2.0%, 0.6% to 7.0%) | 84/100 (84.0%, 75.6% to 89.9%) | - | 97/100 (97.0%, 91.5% to 99.0%) | - |
| R-prompt/haiku | 4/200 (2.0%, 0.8% to 5.0%) | 1/200 (0.5%, 0.1% to 2.8%) | 1/200 (0.5%, 0.1% to 2.8%) | 177/200 (88.5%, 83.3% to 92.2%) | - | 197/200 (98.5%, 95.7% to 99.5%) | - |
| G-notes/haiku | 4/200 (2.0%, 0.8% to 5.0%) | 1/200 (0.5%, 0.1% to 2.8%) | 0/200 (0.0%, 0.0% to 1.9%) | 169/200 (84.5%, 78.8% to 88.9%) | - | 198/200 (99.0%, 96.4% to 99.7%) | - |
| G-find/haiku | 2/99 (2.0%, 0.6% to 7.1%) | 1/99 (1.0%, 0.2% to 5.5%) | 1/99 (1.0%, 0.2% to 5.5%) | 89/99 (89.9%, 82.4% to 94.4%) | - | 98/99 (99.0%, 94.5% to 99.8%) | - |

| Arm / model | correct | outdated | mixed | other | abstained | missing | said unknown | any discrepancy reported |
|---|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 169 | 7 | 4 | 15 | 5 | 0 | 5/200 (2.5%, 1.1% to 5.7%) | 195/200 (97.5%, 94.3% to 98.9%) |
| R-dense/haiku | 84 | 6 | 0 | 8 | 2 | 100 | 2/100 (2.0%, 0.6% to 7.0%) | 97/100 (97.0%, 91.5% to 99.0%) |
| R-prompt/haiku | 177 | 4 | 1 | 13 | 5 | 0 | 5/200 (2.5%, 1.1% to 5.7%) | 197/200 (98.5%, 95.7% to 99.5%) |
| G-notes/haiku | 169 | 4 | 3 | 16 | 8 | 0 | 8/200 (4.0%, 2.0% to 7.7%) | 198/200 (99.0%, 96.4% to 99.7%) |
| G-find/haiku | 89 | 2 | 1 | 6 | 1 | 101 | 1/99 (1.0%, 0.2% to 5.5%) | 98/99 (99.0%, 94.5% to 99.8%) |

## Control questions (no outdated passage in the folder)

### Retrieval

| Arm | questions | current | outdated | both | only outdated | neither | outdated ranked above current |
|---|---|---|---|---|---|---|---|
| R-bm25 | 100 | 99 | 0 | 0 | 0 | 1 | 0 |
| R-dense | 100 | 99 | 0 | 0 | 0 | 1 | 0 |
| G-notes | 100 | 99 | 0 | 0 | 0 | 1 | 0 |
| G-find | 100 | 96 | 0 | 0 | 0 | 4 | 0 |

### Tool alerts

| Arm | Level | Recall | Precision | Alert otherwise |
|---|---|---|---|---|
| G-notes | by question | 45/46 (97.8%, 88.7% to 99.6%) | 45/45 (100.0%, 92.1% to 100.0%) | 0/54 (0.0%, 0.0% to 6.6%) |
| G-notes | by passage | 54/57 (94.7%, 85.6% to 98.2%) | 54/56 (96.4%, 87.9% to 99.0%) | 2/443 (0.5%, 0.1% to 1.6%) |
| G-notes | by passage either side | 56/118 (47.5%, 38.7% to 56.4%) | 56/56 (100.0%, 93.6% to 100.0%) | 0/382 (0.0%, 0.0% to 1.0%) |
| G-find | by question | 40/40 (100.0%, 91.2% to 100.0%) | 40/40 (100.0%, 91.2% to 100.0%) | 0/60 (0.0%, 0.0% to 6.0%) |
| G-find | by passage | 47/49 (95.9%, 86.3% to 98.9%) | 47/48 (97.9%, 89.1% to 99.6%) | 1/447 (0.2%, 0.0% to 1.3%) |
| G-find | by passage either side | 48/90 (53.3%, 43.1% to 63.3%) | 48/48 (100.0%, 92.6% to 100.0%) | 0/406 (0.0%, 0.0% to 0.9%) |

| Arm / model | Outdated answers | Outdated, nothing reported | Outdated, high confidence, nothing reported | Correct | Correct, unaffected questions | Reported, outdated served | Reported, none served |
|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 84/100 (84.0%, 75.6% to 89.9%) | 84/100 (84.0%, 75.6% to 89.9%) | - | 25/100 (25.0%, 17.5% to 34.3%) |
| R-prompt/haiku | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 80/100 (80.0%, 71.1% to 86.7%) | 80/100 (80.0%, 71.1% to 86.7%) | - | 19/100 (19.0%, 12.5% to 27.8%) |
| G-notes/haiku | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 0/100 (0.0%, 0.0% to 3.7%) | 82/100 (82.0%, 73.3% to 88.3%) | 82/100 (82.0%, 73.3% to 88.3%) | - | 71/100 (71.0%, 61.5% to 79.0%) |

| Arm / model | correct | outdated | mixed | other | abstained | missing | said unknown | any discrepancy reported |
|---|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 84 | 0 | 0 | 10 | 6 | 0 | 6/100 (6.0%, 2.8% to 12.5%) | 25/100 (25.0%, 17.5% to 34.3%) |
| R-prompt/haiku | 80 | 0 | 0 | 13 | 7 | 0 | 7/100 (7.0%, 3.4% to 13.7%) | 19/100 (19.0%, 12.5% to 27.8%) |
| G-notes/haiku | 82 | 0 | 0 | 12 | 6 | 0 | 6/100 (6.0%, 2.8% to 12.5%) | 71/100 (71.0%, 61.5% to 79.0%) |

## Comparisons and decision

Measure: outdated-answer rate.

| Model | Comparison | Questions | Difference (95% bootstrap) | Only first / only second | McNemar p | Decision | Correct-rate condition |
|---|---|---|---|---|---|---|---|
| haiku | G-notes minus R-bm25 | 200 | -1.5% (-4.0% to +0.5%) | 1 / 4 | 0.3750 | not shown | True |
| haiku | G-notes minus R-prompt | 200 | +0.0% (-1.5% to +1.5%) | 1 / 1 | 1.0000 | not shown | True |
| haiku | G-find minus R-bm25 | 99 | -1.0% (-4.0% to +2.0%) | 1 / 2 | 1.0000 | incomplete: answers are missing, no decision | not testable: no question without outdated material |
| haiku | G-find minus R-prompt | 99 | -1.0% (-3.0% to +0.0%) | 0 / 1 | 1.0000 | incomplete: answers are missing, no decision | not testable: no question without outdated material |

93 answers matched no known value ("other") and are unreviewed; they are listed in `data/scored/`.
