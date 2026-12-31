# Track D, split dev (development, not evidence for the claim)

Counts, share and 95% Wilson interval. Made by `bench/score.py`; rules in `PREREGISTRATION.md`.

## Without a language model

### Retrieval

| Arm | questions | accepted | outdated | both | neither | affected questions | affected, accepted | affected, outdated | affected, only outdated |
|---|---|---|---|---|---|---|---|---|---|
| R-bm25 | 60 | 21 | 7 | 0 | 32 | 18 | 0 | 7 | 7 |
| S-bm25 | 60 | 56 | 3 | 3 | 4 | 18 | 18 | 3 | 0 |
| G-notes | 60 | 21 | 7 | 0 | 32 | 18 | 0 | 7 | 7 |

### Tool alerts

| Arm | Level | Recall | Precision | Alert otherwise |
|---|---|---|---|---|
| G-notes | by passage any outdated value | 13/32 (40.6%, 25.5% to 57.7%) | 13/14 (92.9%, 68.5% to 98.7%) | 1/268 (0.4%, 0.1% to 2.1%) |
| G-notes | question affected | 3/18 (16.7%, 5.8% to 39.2%) | 3/14 (21.4%, 7.6% to 47.6%) | 11/42 (26.2%, 15.3% to 41.1%) |
| G-notes | outdated value served | 3/7 (42.9%, 15.8% to 75.0%) | 3/14 (21.4%, 7.6% to 47.6%) | 11/53 (20.8%, 12.0% to 33.5%) |

## Answers

No answers yet.

## Comparisons and decision

No pair of arms has answers yet.
