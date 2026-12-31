---
id: RES-2026-12-31-03
type: research
title: "What the layer misses, and what it did not say"
status: current
date: 2026-12-31
owner: maintainer
author_kind: agent
track: results
derived_from: [results/2026-12-31-where-it-is-lost.md, experiments/recall.py, experiments/regression.py]
---

# What the layer misses, and what it did not say

**Question.** Pages of a knowledge base state values that the sources have changed. Does the layer let one of them pass without a word?

**Answer.** It did, far more often than this project had published. It passed over 141 of 574 outdated lines with a reader and 251 without. After the repair none of the 574 passes unnoticed. On a company that no rule was made for, 1 of 75 still does with a reader, and 6 of 75 without. **"Noticed" is not "found": without a reader, on file formats the rules do not know, the layer finds 11 of 75 and says of 58 only that it could not check them.**

All figures `[verified]` on 2026-12-31 by the command at the end of this page. The companies are invented and were written by models.

## What was wrong

1. **The measure had the blind spots of the tool.** "306 of 309 outdated statements caught" was counted against labels that a script made. The script looks for the same shapes of statement as the layer, so whole classes were missing on both sides: "called by" lists, on-call sheets, lists of services per team, diagrams, retries in words.
2. **Those classes were never compared.**
3. **The layer reassured where it should not.** When one of three values of a passage agreed with a source, it answered `VALUES_MATCH_SOURCE` for the passage.
4. **It kept its doubts to itself.** Differences it was not sure of were hidden, and values it could not compare were not mentioned.

## The new key

Two workers (Sonnet 5.6) read every page of every wiki, independently of each other, of the layer and of the old labels, with the list of changed facts beside them. A line counts when both have it: 574 lines on estates A to H, 75 on estate I. The key is `outdated_lines.json` in each estate. A line that only one of them saw is not in it, so the key may lack a few.

## What was repaired

- **Every value on a page has one of four states:** it agrees with a source, differs, is to check (probably differs, with the reason), or was not checked (with the reason). `VALUES_MATCH_SOURCE` needs every value asked about to agree. `kblayer unchecked` lists the open ones.
- **New shapes are compared:** callers as well as calls, diagrams, on-call sheets, teams with their services, columns whose head says nothing, retries and deletions in words, keys of settings.
- **A safety net:** a line that names another service, a team, retries, a deletion or an unknown owner, and that no rule has judged, is listed as not checked.

## Figures

What becomes of each outdated line:

| | Lines | Difference shown | To check | Said to be unchecked | **Unnoticed** |
|---|---|---|---|---|---|
| **Eight known companies, with a reader**: before | 574 | 433 | – | – | **141** |
| after | 574 | 465 | 61 | 48 | **0** |
| **Eight known companies, fixed rules only**: before | 574 | 323 | – | – | **251** |
| after | 574 | 385 | 62 | 127 | **0** |
| **Unseen company, with a reader**: before | 75 | 60 | – | – | **15** |
| after | 75 | 64 | 8 | 2 | **1** |
| **Unseen company, fixed rules only**: before | 75 | 11 | – | – | **64** |
| after | 75 | 11 | 0 | 58 | **6** |

95% interval (Wilson) for the share unnoticed on the unseen company with a reader: 1 of 75 is 0.2 to 7.2%. With fixed rules, 6 of 75 is 3.7 to 16.4%.

What it costs:

| | Lines flagged that the key does not have, shown | to check | Values said to be unchecked |
|---|---|---|---|
| Known, with a reader | 1 | 6 | 2,602 of 5,744 (45%) |
| Known, fixed rules only | 4 | 11 | 3,026 of 5,709 (53%) |
| Unseen, with a reader | 1 | 7 | 232 of 653 (36%) |
| Unseen, fixed rules only | 4 | 0 | 363 of 579 (63%) |

Questions about facts answered by `kb_facts`: 395 of 398 with a reader and 365 with rules on the known companies, as before; on the unseen company 49 of 50 with a reader and **1 of 50 with rules only**.

On ten public repositories no difference is shown, as before. Five lines are given to check: three in `podinfo`, which look correct as they stand, and two in `opentelemetry-demo`, whose reasons are weak `[judgement]`. None of these repositories was read by a model for this.

**The gate of phase 0.** It asks that 83% of the outdated statements are found. The fifth attempt reported 42 of 43 on estate H, by the old labels. Counted against the new key, the code of 2026-12-31 before this repair, which is newer than that of the attempt, found 60 of 77 lines there: 78%, 95% interval 67 to 86. On estate G it was 56 of 74 and on F 55 of 79, each with a reader. So the reported pass on detection does not hold for all outdated lines. The gate has not been run again.

## What this means

- **Have the files read by a model once.** On formats the rules do not know, fixed rules alone find almost nothing. They now say so, and that is all they do.
- **"Not checked" is a request to look.** On the unseen company with a reader, a person would have to go through 232 unchecked values to come upon two more outdated lines. Making that list shorter is the next work.

## Limits

- **Estates A to H were used for the repair**, line by line. Zero there shows that the known gaps are closed, not that there are no others. Estate I is the evidence.
- **Estate I was measured after each repair**, by totals only. Nobody looked at which of its lines were missed and no rule was made for it, but the last figure may be slightly favourable. It is one company, by the same generator and with the same kinds of fact as the others.
- **All workers belong to one family of models** and were started from a session of this project, so none was blind to it. A person has not checked the key.
- "Unnoticed" counts facts that the change set touched. Pages can be wrong in other ways: something they leave out, or a sentence that no value carries.
- The earlier [comparison of an agent alone and with the layer](2026-12-31-agent-alone-or-with-the-layer.md) did not show this fault, because those agents could open the files themselves. It has not been repeated since.

## Run it again

```powershell
py -3.12 -m experiments.regression
```

```powershell
py -3.12 -m experiments.regression --estates i --no-floors
```

No model is needed. The first fails when a figure falls below its floor, and the floor for unnoticed lines is 0.
