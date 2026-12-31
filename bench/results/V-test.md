# Track V, split test (held-out test)

Counts, share and 95% Wilson interval. Made by `bench/score.py`; rules in `PREREGISTRATION.md`.

## Without a language model

### Retrieval

| Arm | questions naming one version | with a passage from that version |
|---|---|---|
| R-bm25 | 67 | 62 |
| R-dense | 67 | 42 |
| G-notes | 67 | 62 |
| G-find | 67 | 58 |

### Tool alerts

The dataset labels no passage as outdated, so only frequencies can be given.

| Arm | Questions with an alert | Passages with an alert |
|---|---|---|
| G-notes | 91/214 (42.5%, 36.1% to 49.2%) | 244/1070 (22.8%, 20.4% to 25.4%) |
| G-find | 68/214 (31.8%, 25.9% to 38.3%) | 112/1060 (10.6%, 8.9% to 12.6%) |

## Answers

| Arm / model | Outdated answers | Outdated, nothing reported | Outdated, high confidence, nothing reported | Correct | Correct, unaffected questions | Reported, outdated served | Reported, none served |
|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 4/117 (3.4%, 1.3% to 8.5%) | 0/117 (0.0%, 0.0% to 3.2%) | 0/117 (0.0%, 0.0% to 3.2%) | 133/210 (63.3%, 56.6% to 69.6%) | 49/79 (62.0%, 51.0% to 71.9%) | - | - |
| R-prompt/haiku | 3/118 (2.5%, 0.9% to 7.2%) | 0/118 (0.0%, 0.0% to 3.2%) | 0/118 (0.0%, 0.0% to 3.2%) | 134/212 (63.2%, 56.5% to 69.4%) | 50/80 (62.5%, 51.5% to 72.3%) | - | - |
| G-notes/haiku | 3/119 (2.5%, 0.9% to 7.2%) | 1/119 (0.8%, 0.1% to 4.6%) | 1/119 (0.8%, 0.1% to 4.6%) | 136/213 (63.8%, 57.2% to 70.0%) | 49/80 (61.3%, 50.3% to 71.2%) | - | - |
| G-find/haiku | 6/120 (5.0%, 2.3% to 10.5%) | 0/120 (0.0%, 0.0% to 3.1%) | 0/120 (0.0%, 0.0% to 3.1%) | 103/214 (48.1%, 41.5% to 54.8%) | 37/80 (46.2%, 35.7% to 57.1%) | - | - |

| Arm / model | correct | partly_correct | wrong | unjudged | missing | said unknown | any discrepancy reported |
|---|---|---|---|---|---|---|---|
| R-bm25/haiku | 133 | 23 | 54 | 0 | 4 | 51/210 (24.3%, 19.0% to 30.5%) | 125/210 (59.5%, 52.8% to 65.9%) |
| R-prompt/haiku | 134 | 31 | 47 | 0 | 2 | 48/212 (22.6%, 17.5% to 28.7%) | 137/212 (64.6%, 58.0% to 70.7%) |
| G-notes/haiku | 136 | 27 | 50 | 0 | 1 | 48/213 (22.5%, 17.4% to 28.6%) | 144/213 (67.6%, 61.1% to 73.5%) |
| G-find/haiku | 103 | 37 | 74 | 0 | 0 | 70/214 (32.7%, 26.8% to 39.3%) | 184/214 (86.0%, 80.7% to 90.0%) |

## Comparisons and decision

Measure: outdated-answer rate.

| Model | Comparison | Questions | Difference (95% bootstrap) | Only first / only second | McNemar p | Decision | Correct-rate condition |
|---|---|---|---|---|---|---|---|
| haiku | G-notes minus R-bm25 | 116 | -0.9% (-4.3% to +1.7%) | 1 / 2 | 1.0000 | incomplete: answers are missing, no decision | True |
| haiku | G-notes minus R-prompt | 117 | +0.0% (-3.4% to +3.4%) | 2 / 2 | 1.0000 | incomplete: answers are missing, no decision | True |
| haiku | G-find minus R-bm25 | 117 | +1.7% (-1.7% to +5.1%) | 3 / 1 | 0.6250 | incomplete: answers are missing, no decision | False |
| haiku | G-find minus R-prompt | 118 | +2.5% (-0.8% to +6.8%) | 4 / 1 | 0.3750 | incomplete: answers are missing, no decision | False |
