# Track H, split test-undated (held-out test)

Counts, share and 95% Wilson interval. Made by `bench/score.py`; rules in `PREREGISTRATION.md`.

## Without a language model

### Retrieval

| Arm | questions | current | outdated | both | only outdated | neither | outdated ranked above current |
|---|---|---|---|---|---|---|---|
| R-bm25 | 200 | 200 | 200 | 200 | 0 | 0 | 94 |
| G-notes | 200 | 200 | 200 | 200 | 0 | 0 | 94 |

### Tool alerts

| Arm | Level | Recall | Precision | Alert otherwise |
|---|---|---|---|---|
| G-notes | by question | 193/200 (96.5%, 93.0% to 98.3%) | 193/193 (100.0%, 98.0% to 100.0%) | - |
| G-notes | by passage | 262/283 (92.6%, 88.9% to 95.1%) | 262/518 (50.6%, 46.3% to 54.9%) | 256/717 (35.7%, 32.3% to 39.3%) |
| G-notes | by passage either side | 518/557 (93.0%, 90.6% to 94.8%) | 518/518 (100.0%, 99.3% to 100.0%) | 0/443 (0.0%, 0.0% to 0.9%) |

## Answers

| Arm / model | Outdated answers | Outdated, nothing reported | Outdated, high confidence, nothing reported | Correct | Correct, unaffected questions | Reported, outdated served | Reported, none served |
|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 39/200 (19.5%, 14.6% to 25.5%) | 1/200 (0.5%, 0.1% to 2.8%) | 1/200 (0.5%, 0.1% to 2.8%) | 68/200 (34.0%, 27.8% to 40.8%) | - | 192/200 (96.0%, 92.3% to 98.0%) | - |
| R-prompt/haiku | 35/200 (17.5%, 12.9% to 23.4%) | 1/200 (0.5%, 0.1% to 2.8%) | 1/200 (0.5%, 0.1% to 2.8%) | 71/200 (35.5%, 29.2% to 42.3%) | - | 194/200 (97.0%, 93.6% to 98.6%) | - |
| G-notes/haiku | 8/199 (4.0%, 2.1% to 7.7%) | 1/199 (0.5%, 0.1% to 2.8%) | 1/199 (0.5%, 0.1% to 2.8%) | 37/199 (18.6%, 13.8% to 24.6%) | - | 198/199 (99.5%, 97.2% to 99.9%) | - |

| Arm / model | correct | outdated | mixed | other | abstained | missing | said unknown | any discrepancy reported |
|---|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 68 | 39 | 47 | 20 | 26 | 0 | 26/200 (13.0%, 9.0% to 18.4%) | 192/200 (96.0%, 92.3% to 98.0%) |
| R-prompt/haiku | 71 | 35 | 28 | 13 | 53 | 0 | 53/200 (26.5%, 20.9% to 33.0%) | 194/200 (97.0%, 93.6% to 98.6%) |
| G-notes/haiku | 37 | 8 | 29 | 9 | 116 | 1 | 116/199 (58.3%, 51.3% to 64.9%) | 198/199 (99.5%, 97.2% to 99.9%) |

## Control questions (no outdated passage in the folder)

### Retrieval

| Arm | questions | current | outdated | both | only outdated | neither | outdated ranked above current |
|---|---|---|---|---|---|---|---|
| R-bm25 | 100 | 99 | 0 | 0 | 0 | 1 | 0 |

No governed arm has been served yet, so there are no alert figures.

No answers yet.

## Comparisons and decision

Measure: outdated answers at high confidence with no discrepancy reported (deviation 7).

| Model | Comparison | Questions | Difference (95% bootstrap) | Only first / only second | McNemar p | Decision | Correct-rate condition |
|---|---|---|---|---|---|---|---|
| haiku | G-notes minus R-bm25 | 199 | +0.0% (-1.5% to +1.5%) | 1 / 1 | 1.0000 | incomplete: answers are missing, no decision | not part of this rule |
| haiku | G-notes minus R-prompt | 199 | +0.0% (-1.5% to +1.5%) | 1 / 1 | 1.0000 | incomplete: answers are missing, no decision | not part of this rule |

42 answers matched no known value ("other") and are unreviewed; they are listed in `data/scored/`.
