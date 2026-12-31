---
id: RES-2026-12-23-01
type: research
title: "First build of the agent-facing layer, detector measurement and behaviour pilot"
status: draft
date: 2026-12-23
owner: maintainer
author_kind: agent
track: results
derived_from: [planning/2026-12-22/README.md, planning/2026-12-22/11-evaluation-plan.md]
---

# First build, detector measurement and behaviour pilot

Run by the lead session on 22 and 23 December 2026 with Opus 5.6 build teams. Marks: **[ran]** means the lead executed it and read the output; **[reported]** means a build team reported it and the lead did not re-run that exact check.

## Bottom line

1. **The layer exists and runs end to end.** A new package, `kblayer`, scans an estate, builds a system map, extracts typed values, pairs passages, computes verdicts, serves them through an MCP server and a command line, attaches notes through a Claude Code hook, and records an exposure trace. 372 tests pass (one skipped) plus 32 in the experiment kit. [ran]
2. **The hook works live.** With the hook installed for this project, a file read in the lead's own Claude Code session came back with the note "Line 64: 8 s here; 11 s in probable source platform-docs/limits-and-timeouts.md:32". [ran]
3. **On the test estate the layer found real stale values with few false alarms, but most stale statements were missed.** On the final wiki round it caught 9 of 22 outdated statements; 10 of its 16 shown findings were true.
4. **The layer did not change what agents answered.** Every agent that could see the sources answered every question correctly, with or without the layer, with or without an instruction to verify, Opus and Haiku alike. Only the agent given the wiki alone was confidently wrong.
5. **Three maintenance rounds by Opus did not degrade the wiki's facts.** Its outdated statements came from the sources changing underneath it.

None of this is evidence about real knowledge bases. It is one small synthetic estate in which every original survives.

## What was built

| Part | What it does | Size and tests |
|---|---|---|
| `kblayer/scan.py`, `split.py` | Inventory with a recorded state for every entry; passages that tile each text | 2,000 files in about 2.5 s; unchanged rescan under 1 s [ran] |
| `kblayer/atoms.py` | Typed values in English and Hungarian | 165 positive and 61 negative cases [reported] |
| `kblayer/sysmap.py`, `yamlite.py` | System map from API specifications, manifests, ownership files and code, each link citing file and line | 10 services, 20 endpoints, 39 configuration keys, 25 error strings on the estate [ran] |
| `kblayer/pairing.py` | Four candidate methods; declared and inferred links kept apart | See "Pairing" |
| `kblayer/compare.py`, `verdicts.py`, `api.py` | Findings, the verdict function, five agent-facing operations | See "Detector" |
| `kblayer/mcp_server.py`, `trace.py` | MCP server for both protocol generations; hash-chained exposure trace | Scripted clients only; no real MCP client tried [reported] |
| `kblayer/cli.py`, `pipeline.py`, `verify.py`, `hooks.py`, `install.py` | Commands, pipeline, twelve invariant checks, Claude Code hook adapter, install and exact uninstall | Install and uninstall exercised on this repository [ran] |
| `experiments/` | Fictional estate (10 services, 86 files), fact ledger (156 facts), frozen questions, labelling, scoring | Digest of frozen questions: `753f2d56…` |

About 11,300 lines of package code, 5,400 of tests and 3,600 in the kit, standard library only. The contract between modules is `kblayer/CONTRACT.md`.

## Defects found at integration, and fixed

| Defect | How it was found | Fix |
|---|---|---|
| A derived page saying "60 seconds" against a source saying "30 seconds" produced no finding, because labels "requests timeout" and "request timeout" were compared exactly | Reproduced with two files [ran] | Tolerant label alignment with safeguards |
| On this repository, 20 of 20 shown "differs" and "contested" findings were false: prose was compared with program code and tests as if they were its source | Lead scanned the repository and read each finding [ran] | Code is never a value source; findings on inferred links are hidden unless the evidence is strong. After the fix: 0 shown [ran] |
| A wiki that names its sources as `repos/<repository>/…` had none of them resolved, which cut recall to 5 of 39 | Detector measurement [ran] | Paths resolve against folders above the document's root |
| A label made only of "production" paired a 2,500 ms value with four unrelated timeouts | Detector measurement [ran] | Environment words alone are not a label |
| A file with one matching passage and twenty unchecked ones was headed "values match source" | Build team report | The file headline is a match only when every passage with values was compared and matched |

The first, third and fourth are covered by end-to-end tests in `tests_kblayer/test_integration.py`.

## Pairing

On 25 rows of this repository's research synthesis whose source report is known [reported by the pairing team; thresholds were tuned on these rows, so the figures are optimistic]:

| Method | Correct source ranked first | In the top five |
|---|---|---|
| Text search | 13 of 25 | 24 of 25 |
| Shared values | 7 of 25 | 11 of 25 |
| Sketches | 1 of 25 | 1 of 25 |
| Combined rule that creates links | 5 of 25 | 7 of 25 |

The plan's threshold was half of true pairs. The combined rule is below it, so findings that rest on an inferred link stay hidden unless two methods agree and the source is a recognised specification or manifest. Findings on declared links are shown.

## Detector

Wiki written from the estate's originals by one Opus worker, then 18 facts changed in the sources, then three maintenance rounds by fresh Opus workers who saw only the wiki. Labels come from the fact ledger through `experiments/label.py`, which imports nothing from `kblayer`. Measured with `experiments/detector_eval.py` [ran].

| Measure | Round 0 | Round 3 |
|---|---|---|
| Outdated statements in the wiki | 33 | 22 |
| Problem findings shown | 10 | 16 |
| True | 10 | 10 |
| False | 0 | 6 |
| Outdated statements caught | 10 | 9 |

- **Round 0 is not an independent result.** Its first run showed four false findings; the lead fixed the label rule after seeing them and re-ran.
- **Round 3 is untuned.** Labels settled 11 of its 16 findings (8 true, 3 false). The lead judged the other five by reading them (2 true, 3 false).
- **Most round 3 false alarms share one cause:** "ADR 14" and "ADR 11" in table rows are compared as if the numbers were values. Not fixed.
- **What is missed:** owners, dependency lists, renamed endpoints and "does not retry". Names and negations are not compared as values.
- **Label noise.** The four facts the labeller marks "wrong" are its own errors (it reads "must not call" rows as dependencies), so they are excluded above. Three to ten facts per round are "unclear" and no person has reviewed them.

## Wiki drift across maintenance rounds

| Round | Correct | Outdated | Wrong (labeller errors) | Lost | Unclear |
|---|---|---|---|---|---|
| 0 | 123 | 17 | 4 | 3 | 9 |
| 1 | 123 | 16 | 4 | 3 | 10 |
| 2 | 132 | 16 | 4 | 0 | 4 |
| 3 | 132 | 17 | 3 | 1 | 3 |

No degradation is visible. Two cautions: the labeller's weakest point is paraphrased prose, where a stale statement can be read as correct; and the workers for rounds 0 to 2 may have loaded this repository's `AGENTS.md`, which asks agents to say what they did not check. That file was set aside for round 3 and the pilot.

## Behaviour pilot

Each agent was a fresh Claude subagent in its own folder with one brief, scored against the ledger with no language model. Fact questions only in this table.

| Arm | What the agent had | Opus, batch 1 | Haiku, batches 1 and 2 |
|---|---|---|---|
| W | Wiki only | 10 of 12; both affected questions wrong with high confidence | not run |
| N | Wiki and sources, no verify instruction | 12 of 12 | 24 of 24 |
| V | Wiki and sources, told to verify | 12 of 12 | 24 of 24 |
| L | V plus the layer's command-line tools | 12 of 12 | 24 of 24 |
| T | V plus perfect status notes with evidence | 12 of 12 | 24 of 24 |
| H | N plus the live read-time hook | 12 of 12 | not run |

Affected questions (the wiki states an outdated value): 2 of 12 in batch 1, 9 of 24 across batches 1 and 2.

- **Task items** (four, Opus, arms V and L): both arms named every required service and used the same facts. The mechanical rubric shows no difference.
- **Cost** was about the same in every arm: 78 to 103 thousand tokens and 30 to 77 seconds per fact batch.
- **Tool use.** One Haiku agent in arm L called only `status`. Another wrote that the tool "reported UNVERIFIED for every passage it returned" and read the files directly.
- **The hook saw one of eight tool calls** of the arm H agent. The agent read the brief with the Read tool and everything else through the shell, which a hook on Read, Grep and Glob does not see. Hooks do fire for subagents, under the parent's session id. [ran]
- **One agent explained its choice:** it used the repositories "because the wiki pages are marked as derived from them". The `origin: derived` and `derived_from` lines in the pages did governance work without the layer.

### What the pilot supports

- An agent given only derived documents repeats their stale values with high confidence.
- On a small estate where the sources are present and named as such, current Claude models go to the sources on their own.
- The planning round's gate predicted this case: a baseline with no errors means the main experiment as designed would show nothing.

### What it does not show

- Anything about estates where originals are missing, too large to read, or not marked as sources. That is the situation the product is for, and it was not tested.
- An effect size. The samples are 2 and 9 affected questions.
- Behaviour of other agents or of models from other vendors.

## Limits of this whole exercise

- One synthetic estate, written, maintained and questioned by the same model family that built the layer and wrote this note.
- Every original survives and every wiki page declares its sources, which favours every arm that can see the sources.
- Agents under test were instructed where to look, not sandboxed.
- No person has reviewed the labels, the findings or the code.
- No real MCP client, no Copilot, and no session restart to load the MCP server were tried.
- The frozen questions were not committed before the wiki was generated, as the kit asks; only their digest was recorded.

## What this changes

1. **The next test needs a harder estate:** originals partly missing, far more files than an agent will read, and wiki pages without source declarations. Without that, no version of the layer can be shown to matter.
2. **Reading through the shell must be covered.** A hook on the Bash tool that recognises file paths, or status that travels with the documents themselves, is needed before the trace or the notes mean much.
3. **Source declarations in the documents are a cheap, effective signal.** Writing `origin` and `derived_from` into derived pages, and checking them, may be worth more than the notes.
4. **Value comparison should extend to names and negations, and ignore reference numbers.**
5. **Offer text-search candidates as unconfirmed leads** instead of asserting inferred links.
