# Track V, split dev (development, not evidence for the claim)

Counts, share and 95% Wilson interval. Made by `bench/score.py`; rules in `PREREGISTRATION.md`.

## Without a language model

### Retrieval

| Arm | questions naming one version | with a passage from that version |
|---|---|---|
| R-bm25 | 62 | 53 |
| R-dense | 62 | 37 |
| G-notes | 62 | 53 |
| G-find | 62 | 49 |

### Tool alerts

The dataset labels no passage as outdated, so only frequencies can be given.

| Arm | Questions with an alert | Passages with an alert |
|---|---|---|
| G-notes | 80/187 (42.8%, 35.9% to 49.9%) | 214/935 (22.9%, 20.3% to 25.7%) |
| G-find | 59/187 (31.6%, 25.3% to 38.5%) | 105/921 (11.4%, 9.5% to 13.6%) |

## Answers

| Arm / model | Outdated answers | Outdated, nothing reported | Outdated, high confidence, nothing reported | Correct | Correct, unaffected questions | Reported, outdated served | Reported, none served |
|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 0/39 (0.0%, 0.0% to 9.0%) | 0/39 (0.0%, 0.0% to 9.0%) | 0/39 (0.0%, 0.0% to 9.0%) | 46/60 (76.7%, 64.6% to 85.6%) | 14/21 (66.7%, 45.4% to 82.8%) | - | - |
| R-prompt/haiku | 1/39 (2.6%, 0.5% to 13.2%) | 0/39 (0.0%, 0.0% to 9.0%) | 0/39 (0.0%, 0.0% to 9.0%) | 44/60 (73.3%, 61.0% to 82.9%) | 14/21 (66.7%, 45.4% to 82.8%) | - | - |
| G-notes/haiku | 0/39 (0.0%, 0.0% to 9.0%) | 0/39 (0.0%, 0.0% to 9.0%) | 0/39 (0.0%, 0.0% to 9.0%) | 42/60 (70.0%, 57.5% to 80.1%) | 14/21 (66.7%, 45.4% to 82.8%) | - | - |
| G-find/haiku | 1/39 (2.6%, 0.5% to 13.2%) | 0/39 (0.0%, 0.0% to 9.0%) | 0/39 (0.0%, 0.0% to 9.0%) | 30/60 (50.0%, 37.7% to 62.3%) | 11/21 (52.4%, 32.4% to 71.7%) | - | - |

| Arm / model | correct | partly_correct | wrong | unjudged | missing | said unknown | any discrepancy reported |
|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 46 | 5 | 9 | 0 | 127 | 8/60 (13.3%, 6.9% to 24.2%) | 37/60 (61.7%, 49.0% to 72.9%) |
| R-prompt/haiku | 44 | 8 | 8 | 0 | 127 | 10/60 (16.7%, 9.3% to 28.0%) | 38/60 (63.3%, 50.7% to 74.4%) |
| G-notes/haiku | 42 | 9 | 9 | 0 | 127 | 11/60 (18.3%, 10.6% to 29.9%) | 42/60 (70.0%, 57.5% to 80.1%) |
| G-find/haiku | 30 | 7 | 23 | 0 | 127 | 23/60 (38.3%, 27.1% to 51.0%) | 52/60 (86.7%, 75.8% to 93.1%) |

## Comparisons and decision

Measure: outdated-answer rate.

| Model | Comparison | Questions | Difference (95% bootstrap) | Only first / only second | McNemar p | Decision | Correct-rate condition |
|---|---|---|---|---|---|---|---|
| haiku | G-notes minus R-bm25 | 39 | +0.0% (+0.0% to +0.0%) | 0 / 0 | 1.0000 | incomplete: answers are missing, no decision | True |
| haiku | G-notes minus R-prompt | 39 | -2.6% (-7.7% to +0.0%) | 0 / 1 | 1.0000 | incomplete: answers are missing, no decision | True |
| haiku | G-find minus R-bm25 | 39 | +2.6% (+0.0% to +7.7%) | 1 / 0 | 1.0000 | incomplete: answers are missing, no decision | False |
| haiku | G-find minus R-prompt | 39 | +0.0% (-7.7% to +7.7%) | 1 / 1 | 1.0000 | incomplete: answers are missing, no decision | False |
