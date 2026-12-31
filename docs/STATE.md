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

One page, overwritten as things change. What the project is: the [README](../README.md). All documents: [README.md](README.md).

## Now

- **An agent with the layer is not worse than the same agent alone** (2026-12-31, all eight companies in one knowledge base of 1,043 files, known material): 432 of 432 answers right with the layer, 430 of 432 without. It is not shown that answers get better: a good model finds everything at this size. [Results](results/2026-12-31-agent-alone-or-with-the-layer.md). **A question that only the agent alone gets right is a blocking defect.**
- **The record explains an answer.** Questions, what was served and the agent's conclusions are kept; each conclusion is checked against the lines it cites (`kb_conclude`, `kblayer trace --steps`).
- **One mount for every agent:** the server in `.mcp.json` and a text in `AGENTS.md`. No live session of GitHub Copilot has been run.
- **Windows, Linux and macOS.** The tests run on all three with every push; nobody has used it on a Mac yet.
- **On a knowledge base it had never met, the governed agent did not break** (2026-12-24, fifth held-out test, estate H). Wiki only: 2 of 23 affected questions right, 21 confidently wrong. Wiki with the layer: 23 of 23, twice. Wiki and sources without the layer: 23 of 23. Unaffected questions: 37 of 37 in every arm. [Results](results/2026-12-24-assisted-reader.md), [rules and attempts](../bench/PREREGISTRATION.md).
- **How.** A model reads each source file and page once and proposes facts that point at the file's own text. Fixed rules keep a proposal only when the text is there, and do all comparison, status and trace. The agent asks the layer for the facts of a service instead of searching pages. The core calls no model.
- **The phase 0 gate is not passed, because of real material.** One of 59 shown findings on the estate was judged false, and all five on the public repository `podinfo`: 6 of 64, upper bound 17.7% against a limit of 10%. The causes are repaired. **Its other half, detection, was reported as passed on incomplete labels** (42 of 43); against the full key the layer of 2026-12-31, before the repair, found 60 of 77 (78%, where 83% are needed). The gate has not been run since ([issue 1](https://github.com/MatyasVizer/GKIF/issues/1)). None of the ten public repositories shows a difference now (five lines are given to check), so nothing shows yet that the layer finds real errors in one.
- **No outdated line passes unnoticed on the eight known companies** (0 of 574; until 2026-12-31 it was 141 with a reader and 251 without, and the figures published before were wrong). On the held-out company: 1 of 75 with a reader (64 shown, 8 to check, 2 not checked); with fixed rules only 6 of 75, and only 11 shown. Every value on a page is now one of: agrees, differs, to check, not checked. [What is missed](results/2026-12-31-what-is-missed.md), [stage by stage](results/2026-12-31-where-it-is-lost.md).
- **Open:** a third to a half of the values are listed as not checked ([issue 21](https://github.com/MatyasVizer/GKIF/issues/21)), and fixed rules alone find almost nothing in formats they do not know ([issue 16](https://github.com/MatyasVizer/GKIF/issues/16)). The comparison of agents has not been repeated since the repair ([issue 18](https://github.com/MatyasVizer/GKIF/issues/18)).
- **Limits of the result:** one fresh estate, written by a model; one answering model; sixty questions, most of the kinds the layer reads; no blind workers; no knowledge base of a company has been mounted. On estates of this size an agent that reads the sources does as well.
- **The layer** is the `kblayer` package (placeholder name). Contract: [CONTRACT.md](../kblayer/CONTRACT.md). One command mounts it: [mounting.md](guides/mounting.md). Tests: 1,064 of the layer, 57 of the harness, and those of the kit.
- **Nine fictional estates** in `experiments/`: A to H are development data; **I is held out**, only its totals have been read, and it has not been used with an agent yet. The lines that readers wrote are in `experiments/estate*/readings/`, so that everything but the agents can be measured without a model. Ten public repositories were used and are not in git.

## Next

Work is kept as [issues](https://github.com/MatyasVizer/GKIF/issues) in [milestones](https://github.com/MatyasVizer/GKIF/milestones). The milestones have an order and conditions, no dates.

1. **Measuring anyone can repeat:** tests and model-free measurements on every push, with a floor of 0 for unnoticed lines (done), the comparison with blind workers, the share of misread files.
2. **Evidence on unseen material:** the agent alone against the agent with the layer on a knowledge base the layer has never met, and on one too large to search; the gate; a knowledge base no model wrote.
3. **First usable release:** a live session of GitHub Copilot, a Mac, licence, installation, a short list of unchecked values, fewer tokens, withdrawing a wrong reading, the reading loop at full length.
4. **Wider reach:** kinds of fact the layer lacks, exported pages, formats the rules do not know, access control, a screen for people.

## Blocked on the owner

- **A live session of GitHub Copilot** ([issue 12](https://github.com/MatyasVizer/GKIF/issues/12)): it needs someone who is signed in.
- **A real knowledge base** with the code it describes ([issue 2](https://github.com/MatyasVizer/GKIF/issues/2)).
- **The licence** ([issue 13](https://github.com/MatyasVizer/GKIF/issues/13)). Until then nobody may reuse the code.

## Working on it

```powershell
py -3.12 -m unittest discover -s tests_kblayer -t .
```

```powershell
py -3.12 -m unittest experiments.test_kit
```

```powershell
py -3.12 -m experiments.regression
```

The last scans companies A to H and fails when a figure is worse than its floor; run it before and after every change of a rule. `init` and `mount --project` write `.claude/settings.json` and `.mcp.json` with paths of the machine; do not commit those. `uninstall` removes exactly what was added.

Planning and research notes are kept outside this repository. Older documents mention them.

## Known defects in the frozen 0.3.0 prototype

Recorded so that they are not carried forward. They are not scheduled for repair.

- Unsupported and hidden files are skipped with no report.
- A claim anchored in a derived summary can be published as reviewed, and contradictory claims are published with no warning.
- Its review ledger does not protect against someone who can write to its database. The review is a procedure on one machine, not an access control.
- One test errors on every Python 3.12 run; one fails now and then on Windows.
