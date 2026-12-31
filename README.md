# GKIF

**A governance layer between a knowledge base and the agents that read it.**

A wiki is written once and the systems it describes keep changing. An agent that reads the wiki repeats what has become wrong, with full confidence, and nothing tells it or you which answers to distrust.

`kblayer`, the current work in this repository, reads the wiki *and* the code, configuration and specifications it describes. It compares the two by fixed rules and gives an agent the values the source files state, each with file, line and quoted text. Where a page says something else, the agent and you are told. Every answer it serves is recorded.

- **Local.** Python 3.12 and its standard library. No service to run, nothing to install, no model inside.
- **Read-only.** It never writes into the folders it scans.
- **For agents first.** Hooks for Claude Code, an MCP server and a command line. For people: alerts, a report and browsable pages.

> **Status: research prototype.** The results below come from fictional companies written by a language model. The project's own quality gate is **not passed**. There is no licence yet, see [Licence](#licence).

## What has been measured

The main test uses an invented company the layer had never met: 6 repositories, 117 source files and a wiki of 21 pages. After the wiki was written, 22 facts in the sources were changed. A small model then answered 60 questions, 23 of them affected by the changes.

| What the agent had | Affected questions right | Wrong with high confidence | Unaffected questions right |
|---|---|---|---|
| The wiki | 2 of 23 | 21 | 37 of 37 |
| The wiki and the layer | **23 of 23** | 0 | 37 of 37 |
| The wiki and the source files, no layer | 23 of 23 | 0 | 37 of 37 |

Each row was run twice with the same counts. Wiki against wiki with layer: exact McNemar p < 0.000001. The 95% interval for 23 of 23 is 86 to 100%, and it is optimistic, because twelve questions share one session.

**Read this before you quote it**

- **An agent that reads the source files does as well as one with the layer**, for about the same number of tokens at this size. The layer is meant for estates too large to read, for agents that do not look, and for telling people. That it helps on a large estate has not been measured.
- **Its findings on real repositories are unproven.** In the same test the layer showed five differences in a real public repository, and all five were judged false. The causes are repaired. It now shows no difference in ten public repositories, so it has not yet found a real error in one either.
- **The quality gate asks for under 10% false findings at the upper end of the interval.** The result was 6 of 64, upper bound 17.7%.
- **Without a reader it finds much less.** Fixed rules alone catch 72 of 163 outdated statements (44%) on the four estates whose file formats were new to them, and 142 of 146 on the four they were tuned on.
- **One family of models** wrote the companies, read the files, answered and judged. No worker was blind to the project.

Rules, deviations and every attempt, including the failed ones: [pre-registration](bench/PREREGISTRATION.md). Results: [the latest note](docs/results/2026-12-24-assisted-reader.md) and [all documents](docs/README.md).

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

The first gives the time limits of a service with file and line. The second says which lines of a page differ from their source. The third writes one page per service and team; open `index.md`, or look at [this example](docs/results/2026-12-24-overlay-estate-h/index.md).

## Use it on your own folders

```powershell
py -3.12 -m kblayer mount <repository> <repository> <wiki> --state <state folder> --project <project folder of your agent>
```

This scans the folders, adds hooks and the MCP server to the agent's project, and says what to do next. `uninstall` takes the entries out again.

The files still have to be read once. Your agent can do that: the layer hands it one file at a time and checks each line it hands back. The whole path is in the [mounting guide](docs/guides/mounting.md). Before you start:

- **The state folder holds copies of your files' text.** Protect it like the files themselves. Values that look like secrets are withheld, but the search for them can miss an unusual one.
- **There is no access control.** Whoever can read the state can read everything that was scanned. Do not mount folders with different readers into one state.
- **A model that reads your files receives their text.** If it runs as a service, it needs the same approval as any other service.

## How it works

1. **Scan.** The text of code, configuration, specifications and documents is stored with its digest. What was skipped is listed.
2. **Read.** Fixed rules read the formats they know. For the rest a reader (a model, an agent or a person) proposes facts that point at a file, a line and a quote. The layer keeps a proposal only when that text stands there. It cannot check that the reader understood it.
3. **Compare.** Fixed rules bring together statements about the same service, kind of fact and environment. Doubtful differences are recorded and not shown.
4. **Serve.** An agent asks for the facts of a service, or gets a note when it opens a page that differs. Each value says what it rests on.
5. **Trace.** Each answer is recorded, so you can see what an agent was shown, and which files it was not.

| Tool for the agent | What it answers |
|---|---|
| `kb_facts` | What the source files say about a service, and which pages differ |
| `kb_check` | Whether a page or some of its lines differ from their source |
| `kb_find` | Where a name, endpoint, key or error is described |
| `kb_evidence` | Both sides of a difference, quoted |
| `kb_versions`, `kb_changes` | Which version of a document is current, and what changed |
| `kb_read_next`, `kb_read_submit` | The next unread file, and a check of what the agent found in it |
| `kb_status` | How much was scanned, and when |

It covers owners, versions, ports, time limits, retries, rate and body limits, memory, replicas, calls, endpoints and settings. It does not cover error codes, company rules, or who must not call a service. A page without a note is unverified, not right.

Tried with Claude Code. GitHub Copilot and other MCP clients have not been tried.

## What comes next

Open work is in the [issues](https://github.com/MatyasVizer/GKIF/issues), grouped into [milestones](https://github.com/MatyasVizer/GKIF/milestones).

## In this repository

| Folder | What it holds |
|---|---|
| `kblayer/` | The layer. Its rules are in [CONTRACT.md](kblayer/CONTRACT.md) |
| `tests_kblayer/` | Its tests: `py -3.12 -m unittest discover -s tests_kblayer -t .` (about four minutes) |
| `experiments/` | Eight invented companies and the [measuring kit](experiments/README.md) |
| `bench/` | The benchmark on public data: [runbook](bench/RUNBOOK.md), rules and results |
| `docs/` | Guides, results and the [state of the project](docs/STATE.md); start at [docs/README.md](docs/README.md) |
| `gkif/`, `tests/`, `examples/`, `benchmarks/` | The earlier prototype, version 0.3.0. Frozen |

**The 0.3.0 prototype** let a local model propose a vocabulary and claims from Markdown, which a person reviewed before they were published. It still runs (`gkif_server.py`), is not developed further, and has [its own README](docs/archive/README-v0.3.0.md). `SHA256SUMS.txt` and `release-manifest.json` describe that release of 15 December 2026, not the present files.

## Licence

None has been chosen, so all rights are reserved: you may read the code here, but you have no permission to reuse it. This is [an open issue](https://github.com/MatyasVizer/GKIF/issues/13).
