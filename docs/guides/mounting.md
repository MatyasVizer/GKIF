---
id: GUIDE-MOUNTING
type: guide
title: "From folders to a governed agent"
status: draft
date: 2026-12-24
owner: maintainer
author_kind: agent
---

# From folders to a governed agent

Three commands. You need Python 3.12 and this repository; nothing else is installed. The layer reads your folders and never writes into them.

In the commands, `$KB` stands for `py -3.12 <this repository>/kblayer/__main__.py`. The output of `mount` prints it in full for your machine.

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

This adds hooks and a server to the project (see [claude-code-setup.md](claude-code-setup.md)). The project folder must not be one of the scanned folders, because `mount` writes nothing there. Start a new session, approve the server, and tell the agent:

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

- **The agent** gets a note when it reads a page with an outdated statement, and can ask `kb_facts` what the source files say about a service, with file and line.
- **You** can look at the same:

  ```bash
  $KB overlay --state <state folder> --out <folder>
  ```

  This writes one Markdown page for each service and team, linked by their calls. Open `index.md` in any viewer, or open the folder as an Obsidian vault. `overlay.json` holds the same for programs. Run it again after a scan; it replaces its own pages only.

## What it does not tell you

- The pages and answers say what the files say, not what is true.
- A fact that is missing was not read or is not stated. It does not mean "none".
- A page without a note is unverified, not right.

## Not tried yet

Steps 1 and 3, the reading loop and the overlay were run on a fictional company with six repositories and a wiki, with lines that a model had written earlier. On 2026-12-24 a mid-size model did the loop by itself in a shell for ten files of that company (37 lines accepted, none refused); the text it saw has been rewritten since after its remarks. No agent has yet read a whole knowledge base this way. The installation from `mount` was tried once in an empty folder and removed again.
