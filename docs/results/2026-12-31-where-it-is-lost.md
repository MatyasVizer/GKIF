---
id: RES-2026-12-31-01
type: research
title: "Where performance is lost, stage by stage"
status: current
date: 2026-12-31
owner: maintainer
author_kind: agent
track: results
derived_from: [results/2026-12-24-assisted-reader.md, experiments/stage_report.py, experiments/regression.py]
---

# Where performance is lost, stage by stage

> **Correction, 2026-12-31, evening. The figures of caught statements on this page are too good.** They were measured against labels made by a script that passes over whole classes of statements. Two independent readers went through every wiki page and agree on 573 outdated statements, not 309. Of those the layer catches **435 (76%) with a reader and 328 (57%) with fixed rules alone**. Most of what it misses is never compared at all: "called by" lists, on-call sheets, lists of services per team, diagrams. It also says "values match" of a passage in which only some values were compared. Both are being repaired; the new labels and figures will replace these.

**Question.** When the layer misses an outdated statement or cannot answer, which stage is responsible: taking files in, reading them, comparing, building the overlay, or retrieval?

**Method.** `experiments/stage_report.py` takes each statement of a wiki that the labels mark outdated and that no shown finding covers, and charges it to the first stage that failed, in the order in which the layer works. For retrieval it asks every fact question as it is worded and looks whether the answer leads with the fact that the layer holds. No model is involved. All eight estates are development data, so this shows where the layer is weak, not how it does elsewhere.

## Answer

**Reading the source files was the weak stage, and only without a reader.** The fixed rules did not know many common file formats, or did not recognise that a file belongs to a service. Taking files in and building the overlay lose nothing. Retrieval was the second weak place: some facts that the layer held did not lead the answer to a plain question.

Outdated statements missed, of 309 on eight estates:

| Stage | Fixed rules, before | Fixed rules, after | With a reader, before | With a reader, after |
|---|---|---|---|---|
| Taking files in | 0 | 0 | 0 | 0 |
| **Reading the source file** | **66** | **9** | 0 | 0 |
| Reading the page | 15 | 22 | 3 | 3 |
| Comparing the two | 10 | 12 | 0 | 0 |
| Showing the difference | 4 | 0 | 0 | 0 |
| **All** | **95** | **43** | **3** | **3** |

A loss is charged to the earliest stage. Page reading and comparison seem worse after the repair because statements now reach them that used to be lost before.

Building the overlay: every fact the map holds is on its pages (395 of 395 with a reader, 295 of 295 with rules, measured before the repairs).

## Retrieval

Each question was put to `find` once, word for word.

| Questions | Measure | Before | After |
|---|---|---|---|
| 395 facts the layer holds (with a reader) | the answer leads with the right fact | 356 | 383 |
| 82 questions of kinds that are not compared (error codes, forbidden callers, company rules) | no line of the result holds the answer | 16 | 0 |

Two kinds of question had no answer at all and were found only by asking them: which services meet a condition ("6 or more copies in production"), and the complete list of pages that state an outdated value, which left out pages whose difference another stage had already shown. Both are repaired.

## What was repaired

- **Formats read by fixed rules:** Quadlet units, HAProxy, Kong, KrakenD, Azure API Management policies, CloudFormation for ECS, Bicep parameters, owner maps in Terraform; JSON5, HOCON, Elixir and Python settings, Spring and Quarkus profiles, call graphs in DOT and Structurizr, API Blueprint, TypeSpec, Go routes.
- **Page statements:** more words for a time limit, units in a column head, `key = value` in the text, methods and paths in separate columns, tables of callers and callees.
- **Retrieval:** questions in plain words, who must not call a service, error codes, one fact across all services, a scope for large knowledge bases.

| All eight estates | Fixed rules, before | after | With a reader, before | after |
|---|---|---|---|---|
| Outdated statements caught, of 309 | 214 | **266** | 306 | 306 |
| Questions the fact sheet answers, of 398 | 295 | **365** | 395 | 395 |
| Findings shown | 283 | 333 | 446 | 439 |
| of these on lines the labels call correct | 31 | 28 | 52 | 49 |

On eight public repositories the repaired rules show no difference that was not shown before, and one flagged line of `podinfo` fewer.

## Limits

- **These estates were used for the repair.** The Sonnet 5.6 workers that wrote the readers of formats were not allowed to open them, but the list of formats came from the misses. How the rules do on formats nobody has listed is not known. A held-out estate is needed for a claim ([issue 1](https://github.com/MatyasVizer/GKIF/issues/1)).
- **The labels are not complete.** While preparing [the comparison with an agent alone](2026-12-31-agent-alone-or-with-the-layer.md) eight of sixteen lists of outdated pages turned out to miss a page. Statements the labels pass over count here as neither caught nor missed.
- "On lines the labels call correct" is an upper bound of false findings, not a count of them: a line can hold two values.

## Run it again

```powershell
py -3.12 -m experiments.regression
```

It scans every estate with rules only and with the saved lines of the readers, prints these tables and fails when a figure falls below its floor in `experiments/regression_floors.json`. It takes three to four minutes and needs no model.
