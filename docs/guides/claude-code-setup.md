---
id: GUIDE-CLAUDE-CODE
type: guide
title: "Set up Claude Code"
status: draft
date: 2026-12-23
owner: maintainer
author_kind: agent
---

# Set up Claude Code

Connect a project to the tool, know what the hooks see, and remove everything again.

**What was tried.** The commands below, and the hook command with inputs in the documented shape, were run against a temporary project on 2026-12-23. The hooks, the one for the shell included, have since run in the live sessions of the benchmark (see [the results](../results/2026-12-23-benchmark.md)).

**Shorter.** `kblayer mount FOLDER... --state STATE --project PROJECT` scans and installs in one step: see [mounting.md](mounting.md).

## Install

Run from anywhere. `PROJECT` is the folder you open in Claude Code, `STATE` a folder outside it.

```bash
KB="python /path/to/tool/kblayer/__main__.py"

$KB scan "$PROJECT" --state "$STATE"
$KB init --project "$PROJECT" --state "$STATE" --dry-run    # shows both files, changes nothing
$KB init --project "$PROJECT" --state "$STATE"
$KB doctor --project "$PROJECT" --state "$STATE"
```

On Windows, `py -3.12` instead of `python`. Python 3.12 is required.

`init` adds the following and keeps the rest of each file as it was:

| File | Entry | What it does |
|---|---|---|
| `.claude/settings.json` | `PostToolUse` for `Read\|Grep\|Glob\|Bash\|PowerShell` | A short note for the agent when a file it read has a problem, and a trace row |
| `.claude/settings.json` | `Stop` | A summary for you when the agent has finished responding |
| `.mcp.json` | server `kblayer` | Lookup tools for the agent |
| `.claude/settings.json` | `PreToolUse` for `mcp__kblayer__.*` | Joins the calls of the server and the files the agent opened into one record |
| `AGENTS.md` | a marked block | Says when to ask those tools; other agents read it too |

Claude Code reads `AGENTS.md` only where the project has no `CLAUDE.md`. If yours has one, add the line `@AGENTS.md` to it; `mount` and `doctor` say so.

The entries hold paths of your machine. Look at them before you commit the files. The MCP server needs a new session and your approval.

An installation made before the shell hooks existed must be replaced: run `uninstall`, then `init`.

## What you see

When a turn ends and there is something new to say, a message like this appears. The agent does not act on it.

```text
kblayer: the agent was shown 3 scanned files in this session.
1 with a problem:
  docs/pay.md: DIFFERS_FROM_SOURCE, line 9: the page says 60 seconds; the source says 30 seconds; specs/pay.md:8, probable source
2 unverified, which does not mean approved.
1 shell command read files that could not be identified.
```

To ask what an agent was shown of the files it should have read:

```bash
$KB coverage --state "$STATE" --session SESSION_ID --expect "docs/**/*.md"
```

To ask what the source files say about a service, with file and line, and which pages say something else:

```bash
$KB facts SERVICE --state "$STATE"
$KB facts SERVICE --kind timeout --environment production --state "$STATE"
```

The agent has the same as the tool `kb_facts`, and a note on a page about one service names the command. The kind can be `owner`, `port`, `timeout`, `retries`, `rate`, `body`, `memory`, `replicas`, `version`, `calls`, `callers`, `endpoints`, `setting` or the name of a key. The answer is what the files say. A kind that is missing was not read or not stated, which does not mean "none".

`trace --state "$STATE"` summarises everything recorded. The answer to `coverage` is a processing coverage receipt: it says what reached the agent, not what the agent understood or used.

## What the hooks see

| Seen | Seen as a gap | Not seen |
|---|---|---|
| Read; Grep and Glob, as far as the result lists its files | Wildcards, variables, loops, `xargs`, `find -exec`, searches through a folder | Programs the tool does not know, such as a build or a test runner |
| `cat`, `head`, `tail`, `less`, `sed`, `awk`, `grep`, `rg`, `jq`, `diff`, `sort` and similar with named files | Scripts, encoded commands, commands in the background | Commands that end with an error, which Claude Code reports through another event |
| `Get-Content`, `Select-String`, `findstr`, `type` in PowerShell | `git show`, `git diff`, `git grep`, `git blame` | Files inserted without a tool call, such as `@file` mentions |
| `< file`, pipelines, `cd folder && …`, `bash -c`, `python -c "open('file')"` | A named file that cannot be found afterwards | Remote commands, such as `ssh` or `docker exec` |

- A gap is one trace row with the outcome `unresolved_shell_read`. It is counted in the summary and in the receipt.
- A read whose output went to a file, or was only counted (`| wc -l`), is left out, because the agent did not see the content.
- A file counts as shown when any part of it was shown.
- A Glob, or a Grep that lists names, shows that the agent knew of a file, not that it saw its content. The receipt lists these files as `named_only`.
- Subagents share the session, so their reads are included.

## Uninstall

```bash
$KB uninstall --project "$PROJECT" --state "$STATE"
```

This removes exactly the entries that `init` added. If you did not edit the files meanwhile, they are byte-identical to before. The scan and the trace stay in the state folder; delete it to remove them.
