---
id: DOCS-INDEX
type: index
title: "Documents"
status: current
date: 2026-12-31
owner: maintainer
author_kind: agent
---

# Documents

Start with the [README](../README.md) of the repository. Where the project stands today: [STATE.md](STATE.md).

## Guides

| Guide | For |
|---|---|
| [From folders to a governed agent](guides/mounting.md) | The whole path in three commands. Start here |
| [Assisted reading](guides/assisted-reading.md) | Having files read by a model, an agent or a person of your own |
| [Set up Claude Code](guides/claude-code-setup.md) | What the hooks see and do not see, and how to remove them |
| [Saying where a kind of fact lives](guides/declaring-sources.md) | When your files use other words, or two files disagree |
| [Alerts in a pipeline](guides/alerts-in-ci.md) | Failing a build when a change adds a new difference |

## Results, newest first

Dated notes are not rewritten. A correction stands at the end of the note it corrects.

| Note | What it says |
|---|---|
| [An agent alone, or with the layer](results/2026-12-31-agent-alone-or-with-the-layer.md) | The comparison the tool is judged by: no regression, no gain in right answers, and what it costs |
| [What is missed](results/2026-12-31-what-is-missed.md) | How many outdated lines pass without a word, before and after the repair, on known companies and on one never met. Corrects earlier figures |
| [Where performance is lost](results/2026-12-31-where-it-is-lost.md) | Which stage loses what, and what was repaired |
| [A model reads, fixed rules check](results/2026-12-24-assisted-reader.md) | Three held-out tests with an assisted reader; the source of the table in the README. **Read its correction of 2026-12-31** |
| [Phase 0: repairs and the gate](results/2026-12-23-phase-0.md) | Fixed rules alone on fresh estates: the first failed attempts at the gate |
| [Benchmark with and without the layer](results/2026-12-23-benchmark.md) | Two public datasets and two estates, including where the layer changes nothing |
| [Build and pilot experiment](results/2026-12-23-build-and-pilot.md) | The first build and its small first trials |

Examples of output: [overlay pages](results/2026-12-24-overlay-estate-h/index.md), alerts for [estate B](results/2026-12-23-alerts-demo/alerts.md) and [estate C](results/2026-12-23-alerts-demo-estate-c/alerts.md).

## How it is measured

- [Pre-registration](../bench/PREREGISTRATION.md): the rules, fixed before each test, with every deviation dated.
- [Benchmark runbook](../bench/RUNBOOK.md) and [data](../bench/DATA.md).
- [Experiment kit](../experiments/README.md): the invented companies and the scripts.
- [Contract of the layer's modules](../kblayer/CONTRACT.md): what each rule does.

## The 0.3.0 prototype and earlier

Frozen, kept for the record: [README](archive/README-v0.3.0.md), [verification report](verification-report.md), [evaluation](evaluation.md), [local models](local-model-research.md), [design decisions](research-update.md), the team briefing (`GKIF_v0.3.0_Team_Briefing.pdf`), [version 0.2](legacy-v02/README.md) and [version 0.1](archive/README-v0.1.0.md).
