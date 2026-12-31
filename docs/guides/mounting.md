---
id: GUIDE-MOUNTING
type: guide
title: "From folders to a governed agent"
status: draft
date: 2026-12-31
owner: maintainer
author_kind: agent
---

# From folders to a governed agent

It is the same for every agent: GitHub Copilot, Claude Code or another one that reads `.mcp.json` and `AGENTS.md`. No live Copilot session has been run yet.

Three commands. You need Python 3.12 and this repository; nothing else is installed. The layer reads your folders and never writes into them.

In the commands, `$KB` stands for `py -3.12 <this repository>/kblayer/__main__.py`. The output of `mount` prints it in full for your machine. `py` exists on Windows only: on macOS and Linux it is `python3` (3.12 or later).

## 1. Mount

```bash
$KB mount <repository> <repository> <wiki> --state <state folder>
```

Name every folder that belongs together: the repositories and the documentation. The state folder must lie outside all of them. The command scans, and then says how many files wait to be read and what to do next.

The layer works from here on. It knows what its fixed rules recognise, which is much less than what a reader finds.

## 2. Have the files read

A reader is a language model, an agent or a person. It writes down what each file states. The layer checks every line against the file, keeps those whose quoted text is there, and refuses the rest with the reason. It cannot check whether the reader understood the file.

**By your agent.** Add the layer to the agent's project first:

```bash
$KB mount --state <state folder> --project <project folder>
```

This adds three things to the project and changes no other text:

- the server `kblayer` in `.mcp.json`;
- a short marked block of instructions in `AGENTS.md`;
- hooks in `.claude/settings.json` (see [claude-code-setup.md](claude-code-setup.md)). Notes at reading time, and the record of files an agent opens by itself, come through these hooks, so only Claude Code has them today.

Claude Code reads `AGENTS.md` only where the project has no `CLAUDE.md`. If yours has one, add the line `@AGENTS.md` to it; `mount` says so when it is needed.

The project folder must not be one of the scanned folders, because `mount` writes nothing there. The entries hold paths of your machine; review them before you commit them.

Check that an agent can use it. This starts the server as the entry does, shakes hands and calls `kb_status` once:

```bash
$KB doctor --project <project folder>
```

In VS Code with Copilot:

1. Open the project folder.
2. Trust the folder when asked (Copilot CLI also asks before it loads project servers).
3. Start the server `kblayer` when asked, or run "MCP: List Servers".
4. Ask in Copilot Chat: "Which port does <one of your services> listen on? Give file and line."

To take it out again: `$KB uninstall --project <project folder>`. What was added is removed, files that only `mount` created are deleted, and other text stays byte for byte. A block or file you edited is left alone and named.

Then tell the agent:

> Read what kblayer has not read yet: call kb_read_next, hand in what the file states with kb_read_submit, and repeat until nothing is left.

In a shell the same loop is two commands. The first prints a file as plain text with a short packet id, and at the start the task; the second takes the lines and prints how each was understood, or why it was refused:

```bash
$KB read-next --state <state folder>
$KB read-submit --state <state folder> --reader <name of the reader> --packet <packet id> <file with the lines>
```

It can stop at any time and go on later. The reader's name that it gives stands beside every value that rests on its reading.

**By a reader of your own.** Give it `INSTRUCTIONS.md`, `worklist.json` and `packets` from `<state folder>/reading`, and give the folder `pages` to another one. Put what they write into `<state folder>/reading/out/<name of the reader>/` as `.jsonl` files. More on this in [assisted-reading.md](assisted-reading.md).

A reader receives the stored text of your files, with secret-looking values withheld. A model behind a service needs the same approval as any other service.

## 3. Mount again

```bash
$KB mount --state <state folder>
```

It takes in what was read, scans so that the readings are used, and reports what is still unread. Run the same command whenever files have changed: only new and changed files have to be read again.

## What you have now

- **The agent** searches through the layer first: `kb_facts` says what the source files state about a service, or one kind of fact across all services, with file and line; `kb_find` takes any question in words. Before it answers it hands its conclusions to `kb_conclude`, which checks them against the lines they cite. In Claude Code it also gets a note when it reads a page with an outdated statement.
- **You** can see how an answer came about: every question, what was served for it, and each conclusion with the lines it rests on and whether they hold it:

  ```bash
  $KB trace --steps --session last --state <state folder>
  ```

  Without `--session` it lists the sessions with their first question. The texts of the questions are kept; set the environment variable `KBLAYER_TRACE_QUERIES=0` to keep only a digest of them. "Supported" says that the cited text is there, not that the reasoning is right.
- **Every value on a page has one of four states**, and the agent is told which:

  | State | Meaning | What to do |
  |---|---|---|
  | agrees | A source states the same value at the place named | Nothing |
  | differs | A source states another value | Use the source; correct the page |
  | to check | It probably differs; the reason is given | Look at both places |
  | not checked | Nothing was found to compare it with, or no rule reads the sentence | Look it up in the source before you rely on it |

  List what is open, for all pages or for one:

  ```bash
  $KB unchecked [PAGE] --state <state folder>
  ```

  This list is long: on the test companies a third to a half of all values. It is the honest remainder, not a list of errors.
- **You** can also look at what is known:

  ```bash
  $KB overlay --state <state folder> --out <folder>
  ```

  This writes one Markdown page for each service and team, linked by their calls. Open `index.md` in any viewer, or open the folder as an Obsidian vault. `overlay.json` holds the same for programs. Run it again after a scan; it replaces its own pages only.

## What it does not tell you

- The pages and answers say what the files say, not what is true.
- A fact that is missing was not read or is not stated. It does not mean "none".
- A page without a note is unverified, not right.
- A fact that a page leaves out, and a sentence without a value, a service or a team, are in none of the four states.
- **Without step 2 it finds little in formats its rules do not know**, and says "not checked" instead ([figures](../results/2026-12-31-what-is-missed.md)).

## Not tried yet

Steps 1 and 3, the reading loop and the overlay were run on a fictional company with six repositories and a wiki, with lines that a model had written earlier. On 2026-12-24 a mid-size model did the loop by itself in a shell for ten files of that company (37 lines accepted, none refused); the text it saw has been rewritten since after its remarks. No agent has yet read a whole knowledge base this way. The installation from `mount` was tried once in an empty folder and removed again.
