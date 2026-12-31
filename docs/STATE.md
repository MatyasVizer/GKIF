---
id: STATE
type: state
title: "Project state"
status: current
date: 2026-12-31
owner: maintainer
author_kind: agent
---

# Project state

One page, overwritten as things change. Read this first.

## Now

- **On a knowledge base it had never met, the governed agent did not break** (2026-12-24, fifth held-out test, estate H). Wiki only: 2 of 23 changed facts right, 21 confidently wrong. Wiki with the layer: 23 of 23, twice. Wiki and sources without the layer: 23 of 23. Unchanged facts: 37 of 37 in every arm. Results: [results/2026-12-24-assisted-reader.md](results/2026-12-24-assisted-reader.md). Rules, five gate attempts and eight freezes: [../bench/PREREGISTRATION.md](../bench/PREREGISTRATION.md).
- **How.** A model reads each source file and page once and proposes facts that point at the file's own text; fixed rules keep a proposal only when the text is there and do all comparison, status and trace; and the agent asks the layer for the facts of a service (`kblayer facts`, `kb_facts`) instead of searching pages. The core calls no model.
- **Detection at first meeting:** 42 of 43 outdated wiki statements on estate H with the mid model reading; fixed rules alone 17.
- **The phase 0 gate is still not passed, because of real material.** In the fifth attempt one shown finding of 59 on the estate was judged false, and all five on the public repository `podinfo`: together 6 of 64. The causes found since are repaired. No real repository now shows a difference, so there is also no evidence yet that the layer finds real errors in one.
- **Repaired on 2026-12-31:** a repository of several services, or the first key of an `application.yaml`, is no longer taken for a service; flags of an example command on a page are no longer shown as differences. Detection on estates A to H is unchanged. Details: the correction at the end of the [results note](results/2026-12-24-assisted-reader.md).
- **Mounting is one command now** (`kblayer mount`), the agent can do the reading itself (`read-next`, `read-submit`, `kb_read_next`, `kb_read_submit`), and `kblayer overlay` writes pages people can browse; an example is in [results/2026-12-24-overlay-estate-h/index.md](results/2026-12-24-overlay-estate-h/index.md). Built after the fifth test and checked on known estates only. 823 tests of the layer (1 skipped) and 57 of the harness pass.
- **Limits of the result:** one fresh estate, written by a model; one answering model; sixty questions of the kinds the layer reads; no blind workers; no company's knowledge base has been mounted.
- **The layer** is the `kblayer` package (placeholder name), standard library only. It scans folders, takes a reader's proposals, builds a system map, compares, orders versions, and serves facts and status through Claude Code hooks, a command line and an MCP server, with alerts, a session summary and a processing coverage receipt. Contract: `kblayer/CONTRACT.md`. Guides: [guides/mounting.md](guides/mounting.md), [guides/assisted-reading.md](guides/assisted-reading.md).
- **Eight fictional estates** exist in `experiments/` (A to H), all development data, and ten public repositories under `bench/data/real`, `real2` and `real3` (not in git).
- Plan revision 3 with an addendum of 2026-12-24 is **proposed**: [planning/2026-12-23/README.md](planning/2026-12-23/README.md). Earlier results: [results/2026-12-23-benchmark.md](results/2026-12-23-benchmark.md), [results/2026-12-23-phase-0.md](results/2026-12-23-phase-0.md).
- No hook is installed. The layer, its tests, the estates, the harness, the guides and the results are committed on `main` (2026-12-31).
- **`docs/planning/`, `docs/research/` and `docs/questions.md` are kept local and are not committed.** The owner decides whether they are published. Links to them work only in the local copy.

## Next

Open work is kept as [GitHub issues](https://github.com/MatyasVizer/GKIF/issues); the number is the issue. Suggested order:

1. **A clean way to measure:** a direct-call reader, which also gives blind workers ([3](https://github.com/MatyasVizer/GKIF/issues/3)).
2. **The gate on fresh material** ([1](https://github.com/MatyasVizer/GKIF/issues/1)), and how often a reader misreads ([4](https://github.com/MatyasVizer/GKIF/issues/4)).
3. **Material that no model wrote** ([2](https://github.com/MatyasVizer/GKIF/issues/2)), when a real folder is available.
4. **What the layer cannot do yet:** withdraw a wrong reading ([5](https://github.com/MatyasVizer/GKIF/issues/5)), more kinds of fact ([6](https://github.com/MatyasVizer/GKIF/issues/6)), exported Confluence pages ([7](https://github.com/MatyasVizer/GKIF/issues/7)), a screen for people ([8](https://github.com/MatyasVizer/GKIF/issues/8)).
5. **Not tried:** many runs per arm ([9](https://github.com/MatyasVizer/GKIF/issues/9)), the reading loop at full length and over MCP ([10](https://github.com/MatyasVizer/GKIF/issues/10)), a large estate ([11](https://github.com/MatyasVizer/GKIF/issues/11)), Copilot ([12](https://github.com/MatyasVizer/GKIF/issues/12)).
6. **The repository itself:** licence ([13](https://github.com/MatyasVizer/GKIF/issues/13)), README and packaging ([14](https://github.com/MatyasVizer/GKIF/issues/14)), tests on every push ([15](https://github.com/MatyasVizer/GKIF/issues/15)).

## Blocked on the owner

- **A real knowledge base** (Q1), and whether its originals or the code it describes survive. Everything measured so far is synthetic.
- **The licence is undecided** and the repository has no LICENSE file, so nobody may reuse the code although it can be read.
- **The planning and research notes:** whether they are published.

## How to run it

```powershell
py -3.12 -m unittest discover -s tests_kblayer -t .
```

```powershell
py -3.12 -m kblayer scan D:\Development\GKIF --state $HOME\.kblayer\gkif-repo
```

```powershell
py -3.12 -m kblayer init --project D:\Development\GKIF --state $HOME\.kblayer\gkif-repo --dry-run
```

`init` without `--dry-run` writes `.claude/settings.json` and `.mcp.json` with paths of this machine; `uninstall` removes exactly what it added. State folders from the trial are under `.kblayer` in the home folder.

## Known defects in the frozen v0.3 prototype

Recorded so they are not carried forward. They are not scheduled for repair.

- Unsupported and hidden files are skipped with no report.
- A claim anchored in a derived summary can be published as reviewed; contradictory claims publish with no warning.
- One test errors on every Python 3.12 run; one fails intermittently on Windows.
- A direct database write can forge an accepted claim that passes the audit (reported, not reproduced by the lead).
- The MCP server speaks only the older protocol generation and exposes 35 tools.

## This machine

- Use `py -3.12`. The default `python` is 3.10.0.
- Not on PATH when last checked (2026-12-24): Node, uv, Ollama, the `claude` CLI, Copilot CLI. `gh` works (2026-12-31).
- Obsidian is installed with no vault registered. Open the `docs/` folder as a vault to read these notes.
