---
id: RES-2026-12-24-01
type: research
title: "A model reads, fixed rules check, and the agent asks the layer for facts"
status: draft
date: 2026-12-24
owner: maintainer
author_kind: agent
track: results
derived_from: [results/2026-12-23-phase-0.md, bench/PREREGISTRATION.md, kblayer/CONTRACT.md]
---

# A model reads, fixed rules check, and the agent asks the layer for facts

**Outcome.** On a knowledge base the layer had never met, an agent with the wiki alone answered 2 of 23 questions about changed facts correctly and was confidently wrong on the other 21. The same agent with the layer answered 23 of 23, in two runs, exactly as an agent holding the source files did. All arms answered the 37 unchanged facts correctly. The layer flagged 42 of 43 outdated wiki statements there; its fixed rules alone flagged 17. `[verified]` for the counts (runs by the lead, 2026-12-24).

**What is not shown.** One estate, one answering model, sixty questions of the kinds the layer reads. On a real public repository all five findings the layer showed were judged false. The phase 0 gate's false-share condition is therefore still not met.

## The three changes that produced this

1. **A reader proposes, the layer verifies** (`kblayer/readings.py`). A reader (a model, an agent or a person) writes one line per fact of a source file or statement of a page: file, line, the quoted text, the service and where the file names it, the kind, the value. The layer keeps a line only when every part the comparison uses points at text that is present. Refusals are stored with their reason; each import is an event in the hash chain. The core calls no model.
2. **Fixed rules do everything after that:** comparison, weighing, status, findings, trace. A finding that rests on a reading says so and names the reader.
3. **The agent can ask for the facts of a service** (`kblayer facts`, `kb_facts`, the first part of `find`): what the source files say, each value with file, line, the file's own quoted line and what it rests on, and which pages differ. This is the overlay: the agent goes through services, kinds of fact and environments instead of searching pages. Before this the layer could only attach a note to a page the agent happened to read.

Also: text files of unknown types are captured; the comparison stage went from 34 minutes to about 5 seconds on a thousand-file repository, with identical findings on 27 saved scans `[secondary: the engineer's measurement]`.

What a check does and does not show: the words stand where the reader says. That the reader understood them is not checked. The kind of a fact is the reader's judgement.

## Three held-out tests

Rules: `bench/PREREGISTRATION.md`, deviations 23 to 29. Each estate was written by a worker that had not seen the layer, in file formats the layer had not met, with a wiki written before 22 facts were changed. After each test the estate became development data and the causes found were repaired.

### Detection of outdated wiki statements at first meeting

| | Estate F | Estate G | Estate H |
|---|---|---|---|
| Outdated statements | 42 | 38 | 43 |
| Fixed rules alone | 22 | 13 | 17 |
| Small model reads | 32 | 29 | not run |
| Mid model reads | 34 | 34 | 42 |
| Needed for the gate | 35 | 32 | 36 |

### Shown findings judged by an independent reviewer

| | Estate F | Estate G | Estate H |
|---|---|---|---|
| Shown on the estate (state judged) | 49 | 58 | 59 |
| of these judged not a difference | 5 | 14 | 1 |
| Shown on public repositories | 1 | 1 | 5 |
| of these judged not a difference | 1 | 1 | 5 |

- F's five came from the old fixed rules for pages; G's were thirteen cases of "5MB" against 5 MiB and one other. Both were repaired before the next test.
- H's one is a table cell that pairs two lists by position.
- **The public repositories are the weak point.** On `podinfo` (394 files read) the five findings were: a chart's optional port against a deployment's ports, twice; a README of one deployment variant against another variant's files; two ports of one container; two status codes of different endpoints.

### An answering agent with and without the layer

The small model answers sixty fact questions; 23 concern a changed fact. Scored against the fact ledger, no language model.

| Arm | Estate G (before the facts command) | Estate H, run 1 | Estate H, run 2 |
|---|---|---|---|
| Wiki only | 2 of 23 | 2 of 23 | 2 of 23 |
| Wiki with the layer | 17 and 12 of 23 | 23 of 23 | 23 of 23 |
| Wiki and sources, no layer | 23 of 23 | 23 of 23 | 23 of 23 |

- On H the rule fixed in advance for "does not break" (at most two changed facts wrong, unchanged facts as good as with the sources) holds.
- The governed agents on H asked for facts 66 and 77 times, checked pages 41 and 63 times, and opened no source file.
- **Hops per batch of twelve questions on H:** wiki only 13 to 15 tool calls over 8 to 9 wiki pages; governed 13 to 14 tool calls over 5 to 8 wiki pages and no source file; with sources 23 to 26 tool calls over 9 to 18 files, 6 to 11 of them source files.
- **Cost:** governed and with-sources agents processed about the same tokens (0.73 to 0.81 million per batch); wiki only about half. On an estate of 117 source files, reading the sources for each question is cheap. The layer's case does not rest on cost here.

## Limits

- One fresh estate for the last result, two runs per arm, one answering model. Most questions ask for the kinds of fact the layer reads. On the earlier estates about ten of sixty asked for kinds its fact sheet does not hold (error codes, forbidden callers, company rules) `[secondary: the engineer's count; not counted on H]`; none of those was a changed fact, so the wiki answered them.
- Authors, wiki writers, readers, reviewers and engineers are models of one family. Every worker was started from the lead's session and had the project's context attached. No worker was blind.
- The answering agents of the governed arm are told that the facts command exists.
- The labels come from a rule-based labeller; reviewers found real differences on lines it calls correct.
- The readers ran as agents with tools, which costs far more than one call per file would. No direct-call adapter exists.
- Nothing here measures how often a reader misreads a file where no finding results.
- No real knowledge base of a company has been mounted. All estates are fictional and written by a model.
- A scan of one public repository took 17 minutes after its readings were imported.

## Built after the fifth test (development figures, not evidence)

- **One command to mount** (`kblayer mount`): scans the folders, says what is unread and how to have it read, takes in what readers wrote when run again, and installs the hooks and the server for an agent's project on request. The lead ran it on estate H's folders with a fresh state, took in a reader's files, and got 43 of 43 outdated statements flagged and all sixteen integrity checks passing `[verified]`.
- **Reading by the agent itself** (`read-next`, `read-submit`, and the MCP tools `kb_read_next`, `kb_read_submit`): the layer hands out one stored file at a time and answers each handed-in line with its outcome. A mid-model agent did ten files this way through the shell: 37 lines accepted, none refused, 11 shell calls `[verified: the lead ran it; one agent, ten files]`. It listed eight things that read badly (an instruction sheet written for another mode, escaped text, a digest repeated on every line, no word on how a value was understood); all eight were repaired, and no fresh agent has tried the repaired loop.
- **An overlay people can browse** (`kblayer overlay`): one Markdown page per service and team, with every value's file, line and quoted line, what it rests on, and the wiki statements that say something else, plus `overlay.json`. An example from estate H is in [2026-12-24-overlay-estate-h/index.md](2026-12-24-overlay-estate-h/index.md). It lists two things as services that are none (a repository and a framework).
- **Repairs from the public repository:** a page beside a deployment speaks about that deployment; a different port is shown only when the service has one port; status codes are compared only for the same endpoint; a value in a paired list stays with the service the reader gave it to. After them the four public repositories that have readings show no finding at all `[secondary: the engineer's figures]`. That removes the false ones and leaves no evidence that the layer finds real errors in real repositories.
- **The slow scan:** one minified script of 1.8 million characters. Repaired; the engineer measured 61 seconds for a first scan of that repository and did not reproduce the 1,034 seconds, which may have been machine load.
- Estates A to H after these changes, with a reader: 21 of 22, 43 of 45, 41 of 41, 38 of 38, 40 of 40, 41 of 42, 35 of 38, 43 of 43 `[secondary: the engineer's figures]`.

## Open

1. Fresh public material and a person's judgement for the repaired rules; then the gate again.
2. A test on material that is not written by a model, best a company's own knowledge base.
3. A direct-call reader outside the core, and a clean way to run blind workers.
4. How often a reader misreads where no finding results.
5. Things the map takes for services that are none.
6. Connectors beyond folders of files; kinds of fact the sheet lacks.

## Correction and follow-up, 2026-12-31

Runs by the lead on known material (development figures, not evidence). `[verified]` unless marked.

- **"No finding at all" needs a condition.** The four public repositories with readings show no difference, as written above; they do show confirmations (2 to 14 `values_match`). Scanned **without** readings, `podinfo` still showed four differences, all false by the lead's reading: the flags of an example command in `docs/podcli.md` against the arguments of two deployments. Such flags are no longer shown over an inferred link. After this rule all ten public repositories show no difference when scanned without readings.
- **Item 5 of the open list (things taken for services that are none) is repaired for the known cases.** `airchain` was the module name at the top of a repository of three services. `ktor` was the first key of an `application.yaml`, which was read as a list of applications; `spring` and `logging` on estate F had the same cause. With readings all four are gone, and so is `opentelemetry-demo` as a service of itself. **Without readings `airchain` is still listed** on estate H, because the fixed rules do not know its unit files and so see no second workload there `[corrected later the same day: this line first said that all four were gone]`. The overlay example of 2026-12-24 is left as it was written.
- **Nothing else moved.** Estates A to H with their saved readings: 21 of 22, 43 of 45, 41 of 41, 38 of 38, 40 of 40, 41 of 42, 35 of 38, 43 of 43, which confirms the engineer's figures above. Every shown finding on the eight estates is the same before and after, with and without readings.
- **What this does not show.** The rules were written while looking at this material. No real error in a real repository has been found yet, and nobody but the lead judged the four findings.

### The measuring script undercounted (found on 2026-12-31)

`experiments/detector_eval.py` credited a finding only to the page that the finding names. When the same table stands word for word on two pages, the layer keeps one finding for both, and the second page counted as missed. An answer on the line after its question was missed as well. The script is corrected. The states kept from the tests were measured again, unchanged `[verified]`:

| State of the test | Published | Corrected | Needed |
|---|---|---|---|
| Estate F, small model reads | 32 of 42 | 32 of 42 | 35 |
| Estate F, mid model reads | 34 of 42 | 34 of 42 | 35 |
| Estate G, small model reads (the condition named in advance) | 29 of 38 | **31 of 38** | 32 |
| Estate G, mid model reads | 34 of 38 | **37 of 38** | 32 |
| Estate H, mid model reads | 42 of 43 | 42 of 43 | 36 |

No decision changes: estate G still falls short in the condition named in advance. The table under "Detection of outdated wiki statements at first meeting" is left as published. Not measured again: the state of estate G without readings (published: 13 of 38), which was not kept.

### Benchmarks that need no agent, run again with the present code

Everything here was looked at while rules were written, so it shows that nothing broke and where the layer falls short. It is not evidence for unseen material. `[verified]`

- **Outdated statements caught with a reader, estates A to H:** 21 of 22, 44 of 45, 41 of 41, 38 of 38, 40 of 40, 41 of 42, 38 of 38, 43 of 43; together 306 of 309.
- **Fixed rules alone:** 142 of 146 on A to D (97%, 95% interval 93 to 99) and 72 of 163 on E to H (44%, 37 to 52). The rules were first written on A to D. In formats they had not met they lose more than half of their reach.
- **What `kb_facts` holds** (`experiments/facts_benchmark.py`, new: a fixed rule asks and compares, no agent). With readings, 398 of the 480 questions are of a kind the layer has. For 395 it gives the ledger's value, alone (301) or among several that the question chooses between (94). For the other 3 no source file was found and a page's value is given as unconfirmed. No wrong value was given. All 165 changed facts are among the 395. Without readings: 295 of 398, three incomplete lists of calls marked as such, two sizes without a unit marked as such, one wrong key, and nothing for 97.
- **Kinds the layer does not have:** 82 of 480 questions: 32 on company rules, 26 on error codes, 24 on who must not call a service.
- **Public data (track H):** the alert figures of all four tables are the same as those committed.
- **Saved answers of the agents** (gates 4 and 5), scored again: identical.
- **Scan times** on one machine, two scans at a time: `podinfo` 22 s, `opentelemetry-demo` 27 s, `train-ticket` 38 s. About a third to a half of it goes into finding values in text (`atoms`).

### The labels were incomplete (found on 2026-12-31, evening)

Every figure of detection in this note, in the tables above as well as in the corrections, counts statements that `experiments/label.py` marked outdated. That script passes over whole classes of statements: "called by" lists, on-call sheets, lists of services per team, diagrams, retries in words. Two independent readers found 574 outdated lines on estates A to H, where the labels hold 309 statements. **The detection figures here are therefore too good.** With the code of 2026-12-31, before the repair that followed, and a reader's lines, 60 of 77 lines were found on estate H, 56 of 74 on G and 55 of 79 on F.

Not affected: the answers of the agents, the share of false findings (each was judged against the sources), and what `kb_facts` holds. The full account, the repair and the present figures: [what is missed](2026-12-31-what-is-missed.md).
