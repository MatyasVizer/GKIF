# GKIF

**A governance layer between a knowledge base and the agents that search it.**

GitHub Copilot, Claude Code and Codex search a knowledge base by trial: they list, grep and open files until something looks like an answer. It mostly works, and afterwards nobody can say what was looked at, why, or what the answer rests on. And where a wiki has fallen behind the systems it describes, an agent repeats what has become wrong, with full confidence.

`kblayer`, the current work in this repository, is mounted onto the folders you have. The same agent then searches through it:

- **Retrieval.** One question gives the values the source files state, each with file, line and quoted text, for one service or compared across all.
- **Fact checking.** Pages are compared with the code, configuration and specifications they describe, by fixed rules. Every value on a page is marked: it agrees with a source, differs, is to check, or was not checked. The agent and you are told which.
- **A record.** Each question, what was served for it, and what the agent concluded from which lines is kept, and each conclusion is checked against the lines it cites. `kblayer trace --steps` prints the whole investigation.

It is **the same for every agent**: one command adds an MCP server and a short text of instructions, which Copilot and Claude Code both read. It is **local** (Python 3.12 and its standard library, no service, no model inside), runs on **Windows, Linux and macOS** (tested on all three with every push; not yet used by a person on a Mac), and is **read-only** towards your folders.

> **Status: research prototype.** The results below come from fictional companies written by a language model. The project's own quality gate is **not passed**. No live session with GitHub Copilot has been run yet. There is no licence, see [Licence](#licence).

## What has been measured

### The same agent, alone and with the layer

This is the comparison the tool is judged by: it must never make an agent worse than its own search. All eight invented companies stand in one knowledge base of 1,043 files. 432 answers on each side, over every kind of investigation: values, lists across services, outdated pages, rules, faults, plans, and things no file states.

| | Questions | Alone | With the layer |
|---|---|---|---|
| Sonnet 5.6 | 280 | 280 | 280 |
| Haiku 5.5 | 152 | 150 | 152 |

**No question was answered worse with the layer, and it is not shown that answers get better**: two errors are too few to tell from chance. A good model finds what it needs among a thousand files. What the layer adds there is the record, the check of each conclusion and the list of what is out of date. It cost 16 to 26% more tokens with Sonnet. All eight companies had been used to develop the layer. [Everything about this test](docs/results/2026-12-31-agent-alone-or-with-the-layer.md).

### An agent that only has the wiki

This test uses an invented company the layer had never met: 6 repositories, 117 source files and a wiki of 21 pages. After the wiki was written, 22 facts in the sources were changed. A small model then answered 60 questions, 23 of them affected by the changes.

| What the agent had | Affected questions right | Wrong with high confidence | Unaffected questions right |
|---|---|---|---|
| The wiki | 2 of 23 | 21 | 37 of 37 |
| The wiki and the layer | **23 of 23** | 0 | 37 of 37 |
| The wiki and the source files, no layer | 23 of 23 | 0 | 37 of 37 |

Each row was run twice with the same counts. Wiki against wiki with layer: exact McNemar p < 0.000001. The 95% interval for 23 of 23 is 86 to 100%, and it is optimistic, because twelve questions share one session.

**Read this before you quote it**

- **An agent that can read the source files does as well as one with the layer.** At this size the layer adds a record and a list of what is outdated, not better answers. That it helps on an estate too large to search has not been measured.
- **Its findings on real repositories are unproven.** In the same test the layer showed five differences in a real public repository, and all five were judged false. The causes are repaired. It now shows no difference in ten public repositories, so it has not yet found a real error in one either.
- **The quality gate is not passed.** It asks for under 10% false findings at the upper end of the interval; the result was 6 of 64, upper bound 17.7%. It also asks that 83% of outdated statements are found. That was reported as met (42 of 43), but the labels were incomplete: against the full key the layer of that week found 60 of 77 (78%). The gate has not been run again since the repair.
- **It used to miss a lot, and said nothing.** Until 2026-12-31 it passed over 141 of 574 outdated lines on the eight known companies, 251 without a reader; earlier figures of this project (306 of 309 caught) were wrong, because the labels had the same blind spots as the layer. Every line is now compared, given to check, or listed as not checked: 0 of 574 pass unnoticed. **On a company no rule was made for: 1 of 75** (it finds 64, gives 8 to check and lists 2). The price is that 36% of the values there are listed as not checked. [What is missed](docs/results/2026-12-31-what-is-missed.md).
- **Without a reader it finds little in formats it does not know.** On that company the fixed rules alone find 11 of 75 outdated lines, list 58 as not checked, pass over 6, and can answer 1 of 50 questions about facts. Let a model read the files once. [Where performance is lost](docs/results/2026-12-31-where-it-is-lost.md) goes through it stage by stage.
- **One family of models** wrote the companies, read the files, answered and judged. No worker was blind to the project.

Rules, deviations and every attempt, including the failed ones: [pre-registration](bench/PREREGISTRATION.md). Results: [an agent alone or with the layer](docs/results/2026-12-31-agent-alone-or-with-the-layer.md), [the held-out tests](docs/results/2026-12-24-assisted-reader.md) and [all documents](docs/README.md).

## Try it

You need Python 3.12 and a clone of this repository. The example is the invented company from the table. The lines a model wrote when it read the files are included, so no model is needed. It takes about ten seconds.

**PowerShell**, from the repository folder:

```powershell
$state = "$HOME\.kblayer\demo"
$folders = (Get-ChildItem experiments\estate_h\repos -Directory).FullName + (Resolve-Path experiments\estate_h\wiki).Path
py -3.12 -m kblayer mount $folders --state $state

New-Item -ItemType Directory -Force "$state\reading\out\saved-reader" | Out-Null
Copy-Item experiments\estate_h\readings\*.jsonl "$state\reading\out\saved-reader"
py -3.12 -m kblayer mount --state $state
```

**Bash:**

```bash
state=~/.kblayer/demo
python3.12 -m kblayer mount experiments/estate_h/repos/* experiments/estate_h/wiki --state "$state"

mkdir -p "$state/reading/out/saved-reader"
cp experiments/estate_h/readings/*.jsonl "$state/reading/out/saved-reader/"
python3.12 -m kblayer mount --state "$state"
```

Then ask it something (in Bash, `python3.12` for `py -3.12`):

```powershell
py -3.12 -m kblayer facts solano --kind timeout --state $state
```

```powershell
py -3.12 -m kblayer check wiki/api-reference.md --state $state
```

```powershell
py -3.12 -m kblayer overlay --state $state --out "$HOME\.kblayer\demo-pages"
```

The first gives the time limits of a service with file and line; `facts "*" --kind timeout` compares all services. The second says which lines of a page differ from their source. The third writes one page per service and team; open `index.md`, or look at [this example](docs/results/2026-12-24-overlay-estate-h/index.md).

## Use it on your own folders

```powershell
py -3.12 -m kblayer mount <repository> <repository> <wiki> --state <state folder> --project <project folder of your agent>
```

This scans the folders and adds three things to the agent's project: the MCP server in `.mcp.json`, a short marked text in `AGENTS.md` that tells an agent to search through the layer first, and hooks that only Claude Code uses. It is the same for GitHub Copilot, Claude Code and any other agent that reads the first two. `doctor` checks that the server answers, and `uninstall` takes everything out again.

The files still have to be read once. Your agent can do that: the layer hands it one file at a time and checks each line it hands back. The whole path is in the [mounting guide](docs/guides/mounting.md). Before you start:

- **The state folder holds copies of your files' text.** Protect it like the files themselves. Values that look like secrets are withheld, but the search for them can miss an unusual one.
- **There is no access control.** Whoever can read the state can read everything that was scanned. Do not mount folders with different readers into one state.
- **A model that reads your files receives their text.** If it runs as a service, it needs the same approval as any other service.

## How it works

1. **Scan.** The text of code, configuration, specifications and documents is stored with its digest. What was skipped is listed.
2. **Read.** Fixed rules read the formats they know. For the rest a reader (a model, an agent or a person) proposes facts that point at a file, a line and a quote. The layer keeps a proposal only when that text stands there. It cannot check that the reader understood it.
3. **Compare.** Fixed rules bring together statements about the same service, kind of fact and environment. A difference that is only probable is given as one to check, with the reason, and a value that could not be compared is listed as not checked.
4. **Serve.** An agent asks for the facts of a service, or gets a note when it opens a page that differs. Each value says what it rests on.
5. **Conclude.** Before it answers, the agent hands in what it concluded and the lines that show it. The layer checks that the lines exist, hold the value and are not known to be outdated. It does not judge the reasoning.
6. **Trace.** Every question, everything that was served and every conclusion is kept in a chain of digests, so a later change to the record is noticed. `kblayer trace --steps --session last` prints the investigation step by step. What an agent opens by itself is recorded only in Claude Code, through the hooks.

| Tool for the agent | What it answers |
|---|---|
| `kb_facts` | What the source files say about a service, or one kind of fact across all services, and which pages differ |
| `kb_check` | Which values of a page, or of some of its lines, agree with a source, differ, are to check or were not checked |
| `kb_find` | Where a name, endpoint, key or error is described |
| `kb_evidence` | Both sides of a difference, quoted |
| `kb_conclude` | Whether the lines an agent cites hold what it concluded; kept in the record |
| `kb_versions`, `kb_changes` | Which version of a document is current, and what changed |
| `kb_read_next`, `kb_read_submit` | The next unread file, and a check of what the agent found in it |
| `kb_status` | How much was scanned, and when |

It compares pages with sources for owners, versions, ports, time limits, retries, rate and body limits, memory, replicas, calls, endpoints and settings. For error codes and for who must not call a service it gives the places but compares nothing. Company rules are found as text only. A page without a note is unverified, not right. `kblayer unchecked` lists what is open.

Tried in live sessions of Claude Code. GitHub Copilot reads the same two files by its documentation; no live session has been run ([issue 12](https://github.com/MatyasVizer/GKIF/issues/12)).

## What comes next

Open work is in the [issues](https://github.com/MatyasVizer/GKIF/issues), grouped into [milestones](https://github.com/MatyasVizer/GKIF/milestones).

## In this repository

| Folder | What it holds |
|---|---|
| `kblayer/` | The layer. Its rules are in [CONTRACT.md](kblayer/CONTRACT.md) |
| `tests_kblayer/` | Its tests: `py -3.12 -m unittest discover -s tests_kblayer -t .` (two to four minutes) |
| `experiments/` | Nine invented companies, one of them held out, and the [measuring kit](experiments/README.md) |
| `bench/` | The benchmark on public data: [runbook](bench/RUNBOOK.md), rules and results |
| `docs/` | Guides, results and the [state of the project](docs/STATE.md); start at [docs/README.md](docs/README.md) |
| `gkif/`, `tests/`, `examples/`, `benchmarks/` | The earlier prototype, version 0.3.0. Frozen |

**The 0.3.0 prototype** let a local model propose a vocabulary and claims from Markdown, which a person reviewed before they were published. It still runs (`gkif_server.py`), is not developed further, and has [its own README](docs/archive/README-v0.3.0.md). `SHA256SUMS.txt` and `release-manifest.json` describe that release of 15 December 2026, not the present files.

## Licence

None has been chosen, so all rights are reserved: you may read the code here, but you have no permission to reuse it. This is [an open issue](https://github.com/MatyasVizer/GKIF/issues/13).
