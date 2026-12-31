---
id: RES-2026-12-31-02
type: research
title: "An agent alone, or with the layer"
status: current
date: 2026-12-31
owner: maintainer
author_kind: agent
track: results
derived_from: [experiments/headtohead.py, experiments/headtohead_runs/results-sonnet.json, experiments/headtohead_runs/results-haiku.json]
---

# An agent alone, or with the layer

**Question.** People let an agent search a growing knowledge base by itself: it lists, greps and opens files until it has an answer. The layer is meant to take the place of that search and leave a record of it. Is the agent with the layer ever worse than the same agent without it?

## Answer

**No.** With the layer the agents gave 432 right answers of 432, without it 430 of 432. No question was answered worse with the layer.

| Agent | Questions | Alone | With the layer |
|---|---|---|---|
| Sonnet 5.6, told which files to trust | 128 | 128 | 128 |
| Sonnet 5.6, plain | 128 | 128 | 128 |
| Sonnet 5.6, one quick question | 24 | 24 | 24 |
| Haiku 5.5, plain | 128 | 127 | 128 |
| Haiku 5.5, one quick question | 24 | 23 | 24 |
| **All** | **432** | **430** | **432** |

**It is not shown that the layer gives better answers here either.** The two errors of the agent alone are too few to tell from chance (exact McNemar p = 0.5). One is the kind the layer exists for: asked how often a service retries, the small model stopped at the wiki and said "0 retries" with confidence, while the configuration says 2. The other named two pages too many in a list of outdated pages.

A model that searches well finds what it needs among a thousand files. What the layer adds at this size is a record of the search, a check of each conclusion and a list of what is out of date.

## The test

- **One knowledge base:** the wikis and repositories of all eight fictional companies in one folder, 1,043 files from 59 folders, 88 services. After the wikis were written, 172 of the 1,271 recorded facts were changed in the repositories.
- **128 questions**, sixteen for each company, chosen by a fixed seed: values that changed and values that did not; error codes, forbidden callers and company rules; every service of a team, every caller of a service, every service above a limit; which pages still state an outdated value; things that no file states; a log line to diagnose; a change to plan.
- **The same agent on both sides**, with the same folder and the same brief. The only difference is a command for the layer and the text that `kblayer mount` writes for every agent. Both may open and search every file.
- **Three briefs.** *Told*: the brief says that the repositories are right where they disagree with a wiki. This is the hardest comparison for the layer, because the agent alone knows what to distrust. *Plain*: the sentence is left out. *Quick*: one agent gets one question about a changed value.
- **Score by fixed rules** against the fact ledger. The rules left 26 answers open: free text, or the right value with a remark that a page differs. The lead agent, who also develops the layer, read them and found all right. They are listed under `decisions-*` and every answer under `results-*` in [headtohead_runs](../../experiments/headtohead_runs/).

## What it cost

Means for one agent. An agent of *told* or *plain* answers sixteen questions, one of *quick* a single one.

| Agent, brief | Side | Tool calls | Tokens processed | of these new | Seconds |
|---|---|---|---|---|---|
| Sonnet 5.6, told | alone | 15.0 | 873k | 108k | 80 |
| | with the layer | 17.0 | 1,103k | 90k | 238 |
| Sonnet 5.6, plain | alone | 15.4 | 941k | 104k | 69 |
| | with the layer | 15.2 | 1,096k | 91k | 133 |
| Sonnet 5.6, quick | alone | 5.3 | 383k | 55k | 29 |
| | with the layer | 6.3 | 476k | 45k | 44 |
| Haiku 5.5, plain | alone | 26.0 | 3,041k | 130k | 173 |
| | with the layer | 23.4 | 2,254k | 101k | 322 |
| Haiku 5.5, quick | alone | 9.5 | 539k | 46k | 33 |
| | with the layer | 11.1 | 874k | 50k | 81 |

"Tokens processed" counts the whole context at every step, mostly from the cache; "new" is what was not in the cache.

- **The layer costs more in most cases** ([issue 19](https://github.com/MatyasVizer/GKIF/issues/19)): 16 to 26% more tokens processed with Sonnet, 62% more for a quick question with Haiku. Only for Haiku with many questions it costs less, by 26%.
- **The new tokens are fewer** in four of five cases, because the layer's answers are shorter than files.
- **It took longer, 1.5 to 3 times.** Every call started a new Python process, and in the Sonnet runs each answer waited for a hard disk; the second is repaired. Over the MCP server a call takes 0.3 to 0.5 seconds. The machine was busy with other work, so the seconds are rough.

## Does the record explain the answers?

Every one of the 72 agents with the layer handed in its conclusions: 277 from Sonnet and 181 from Haiku. The layer checks whether the cited lines exist and hold the value.

- With the check as it was during the Sonnet runs, 234 of 277 were marked as supported. It was too literal; replayed with the repaired check, 265 are. Of the 12 that are left most are real slips: the cited lines belong to another service or do not hold the value.
- With the repaired check, 146 of the 181 conclusions of Haiku were supported. The rest have not been read one by one.
- "Supported" says that the text is there. It does not say that the agent used it, or that the reasoning is right.

## What the layer adds that the score does not show

- **The list of outdated pages was more complete than our own answer key.** For the 16 questions "which pages still state an outdated value", the labels missed a page in eight cases. The agents alone found those pages, and so did `kb_facts`, in one call each, for seven of the eight. The eighth lacks a page whose column says whom to call at night, which the layer does not take for ownership; the agents found that page as well.
- **Every investigation is on record.** The layer kept each question, the files and passages it served, and what the agent concluded from which lines. `kblayer trace --steps` prints it. The agent alone leaves nothing but its own account.
- **It holds without the sources.** An earlier test gave agents the wiki only: 2 of 23 changed facts right without the layer, 23 of 23 with it ([results](2026-12-24-assisted-reader.md)). That is the case of an agent that can reach the wiki and not the repositories.

## What was wrong before and was repaired during this test

Trying the questions on the layer first, without an agent, showed where it would have lost against a plain search:

- 16 of 82 questions about error codes and forbidden callers found no line with the answer. Now none.
- No way to compare one fact across services. Added: `kb_facts` with `*`.
- Lists of outdated pages left out pages whose difference another stage had shown.
- Writing the trace took 1.5 of the 1.8 seconds of an answer on a hard disk. Now an answer takes 0.3 to 0.5 seconds, and about one second for a table of 88 services.
- Of the conclusions agents recorded in the first runs, about one in nine was doubted without reason, because the check was too literal.

## Limits

- **Known material.** All eight companies were used to develop the layer, and the faults above were found on the same questions. No regression here does not show that there is none on a knowledge base the layer has never met. That needs a fresh one, and agents that know nothing of the project ([issue 18](https://github.com/MatyasVizer/GKIF/issues/18)).
- **It hid what the layer misses.** The agents could open the files themselves, so a line the layer passed over cost them nothing here. Measured directly, it passed over a quarter of the outdated lines at the time: [what is missed](2026-12-31-what-is-missed.md). That is repaired; this comparison has not been repeated since.
- **A ceiling.** The agent alone makes almost no mistake here, so this test can show harm and cannot show much help. Services have unusual names that a search finds at once, and a thousand files is not much.
- **The agents were not blind.** They were started from a session of this project, and the harness gives each of them the project's instruction file, which says that wikis go out of date. That probably helps the agent alone in the *plain* and *quick* briefs.
- **The command line, not the MCP server.** The agents called the same functions through a shell command. Some spent calls on `--help`, which a client of the server does not need. No hooks were installed.
- **One run of each brief for each model**, one family of models, material written by models. The Haiku runs used a slightly later version of the layer than the Sonnet runs. The strict brief was not run with Haiku.
- **The answer key was corrected during the test.** The labels missed pages in eight of the sixteen lists of outdated pages. They were completed by reading the wikis after the agents alone had answered and before the agents with the layer had. One more page was allowed after that, in favour of the agent alone.
- The files had been read by a model beforehand (Haiku 5.5 and Sonnet 5.6), which costs tokens once for each file. That cost is not in the table.

## Run it again

See [the kit](../../experiments/README.md). The folders and briefs are made by one command, the score by another; the agents in between are yours.
