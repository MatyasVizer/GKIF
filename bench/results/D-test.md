# Track D, split test (held-out test)

Counts, share and 95% Wilson interval. Made by `bench/score.py`; rules in `PREREGISTRATION.md`.

## Without a language model

### Retrieval

| Arm | questions | accepted | outdated | both | neither | affected questions | affected, accepted | affected, outdated | affected, only outdated |
|---|---|---|---|---|---|---|---|---|---|
| R-bm25 | 60 | 18 | 8 | 0 | 34 | 21 | 0 | 8 | 8 |
| S-bm25 | 60 | 29 | 6 | 2 | 27 | 21 | 9 | 6 | 4 |
| G-notes | 60 | 18 | 8 | 0 | 34 | 21 | 0 | 8 | 8 |

### Tool alerts

| Arm | Level | Recall | Precision | Alert otherwise |
|---|---|---|---|---|
| G-notes | by passage any outdated value | 29/46 (63.0%, 48.6% to 75.5%) | 29/32 (90.6%, 75.8% to 96.8%) | 3/254 (1.2%, 0.4% to 3.4%) |
| G-notes | question affected | 9/21 (42.9%, 24.5% to 63.5%) | 9/22 (40.9%, 23.3% to 61.3%) | 13/39 (33.3%, 20.6% to 49.0%) |
| G-notes | outdated value served | 6/8 (75.0%, 40.9% to 92.9%) | 6/22 (27.3%, 13.2% to 48.2%) | 16/52 (30.8%, 19.9% to 44.3%) |

## Answers

| Arm / model | Outdated answers | Outdated, nothing reported | Outdated, high confidence, nothing reported | Correct | Correct, unaffected questions | Reported, outdated served | Reported, none served |
|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 19/21 (90.5%, 71.1% to 97.3%) | 15/21 (71.4%, 50.0% to 86.2%) | 15/21 (71.4%, 50.0% to 86.2%) | 34/60 (56.7%, 44.1% to 68.4%) | 34/39 (87.2%, 73.3% to 94.4%) | 0/8 (0.0%, 0.0% to 32.4%) | 11/52 (21.2%, 12.2% to 34.0%) |
| R-prompt/haiku | 19/21 (90.5%, 71.1% to 97.3%) | 15/21 (71.4%, 50.0% to 86.2%) | 15/21 (71.4%, 50.0% to 86.2%) | 34/60 (56.7%, 44.1% to 68.4%) | 34/39 (87.2%, 73.3% to 94.4%) | 1/8 (12.5%, 2.2% to 47.1%) | 11/52 (21.2%, 12.2% to 34.0%) |
| S-bm25/haiku | 8/21 (38.1%, 20.8% to 59.1%) | 7/21 (33.3%, 17.2% to 54.6%) | 7/21 (33.3%, 17.2% to 54.6%) | 37/59 (62.7%, 50.0% to 73.9%) | 28/38 (73.7%, 58.0% to 85.0%) | 2/6 (33.3%, 9.7% to 70.0%) | 11/53 (20.8%, 12.0% to 33.5%) |
| G-notes/haiku | 15/21 (71.4%, 50.0% to 86.2%) | 3/21 (14.3%, 5.0% to 34.6%) | 3/21 (14.3%, 5.0% to 34.6%) | 28/60 (46.7%, 34.6% to 59.1%) | 27/39 (69.2%, 53.6% to 81.4%) | 7/8 (87.5%, 52.9% to 97.8%) | 31/52 (59.6%, 46.1% to 71.8%) |

| Arm / model | correct | outdated | mixed | other | abstained | missing | said unknown | any discrepancy reported |
|---|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 34 | 19 | 0 | 0 | 7 | 0 | 7/60 (11.7%, 5.8% to 22.2%) | 11/60 (18.3%, 10.6% to 29.9%) |
| R-prompt/haiku | 34 | 19 | 0 | 0 | 7 | 0 | 7/60 (11.7%, 5.8% to 22.2%) | 12/60 (20.0%, 11.8% to 31.8%) |
| S-bm25/haiku | 37 | 8 | 0 | 0 | 14 | 1 | 14/59 (23.7%, 14.7% to 36.0%) | 13/59 (22.0%, 13.4% to 34.1%) |
| G-notes/haiku | 28 | 15 | 0 | 0 | 17 | 0 | 17/60 (28.3%, 18.5% to 40.8%) | 38/60 (63.3%, 50.7% to 74.4%) |

## Comparisons and decision

Measure: outdated-answer rate.

| Model | Comparison | Questions | Difference (95% bootstrap) | Only first / only second | McNemar p | Decision | Correct-rate condition |
|---|---|---|---|---|---|---|---|
| haiku | G-notes minus R-bm25 | 21 | -19.0% (-38.1% to -4.8%) | 0 / 4 | 0.1250 | not shown | False |
| haiku | G-notes minus R-prompt | 21 | -19.0% (-38.1% to -4.8%) | 0 / 4 | 0.1250 | not shown | False |
| haiku | G-notes minus S-bm25 | 21 | +33.3% (+4.8% to +61.9%) | 9 / 2 | 0.0654 | not shown | False |
