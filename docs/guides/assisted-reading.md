---
id: GUIDE-ASSISTED-READING
type: guide
title: "Letting a reader propose what files say"
status: draft
date: 2026-12-23
owner: maintainer
author_kind: agent
---

# Letting a reader propose what files say

The scan reads files whose form it knows. In files it has not met it misses facts. A reader (a language model, a coding agent or a person) can read them once and write down what they say. The layer then checks every line against the file and keeps only those whose quoted text is there. The layer itself calls no model.

There are two groups of files. **Sources** (configuration, manifests, code, interface descriptions) say what is the case. **Pages** (documentation) claim it, and are checked against the sources. A reader can read either group. Readings of sources let the layer know more facts; readings of pages let it recognise claims in wordings that its own rules do not know.

**What was tried.** On 2026-12-23 and 2026-12-24 two models read the sources and pages of seven fictional estates and three public repositories this way; the commands below are the ones that were used. On the two estates the layer had never met, the mid model's readings led to 68 of 80 outdated wiki statements being flagged and the small model's to 61; fixed rules alone flagged 35. Results: [../results/2026-12-24-assisted-reader.md](../results/2026-12-24-assisted-reader.md). Nobody has yet tried it with a person as the reader or on a real knowledge base.

**Which reader.** Use the strongest model you may send these files to. A smaller one works and finds less. A reader receives the stored text of your files with secret-looking values withheld; in a regulated company it is a service like any other and needs the same approval. Reading twice gives slightly different results: a statement or two either way.

**Shorter.** `kblayer mount` does the steps below in one command, and an agent can read the files itself: see [mounting.md](mounting.md).

## The steps

1. **Scan** the repositories and the documents.

   ```powershell
   py -3.12 -m kblayer scan <repository> <repository> <wiki> --state <state folder>
   ```

2. **Export** the files that still have to be read. The folder must lie outside every scanned folder.

   ```powershell
   py -3.12 -m kblayer read-list --state <state folder> --out <reading folder>
   ```

   It holds `INSTRUCTIONS.md` (the task for the reader), `worklist.json` (what to read, and what was left out and why), one text file per source in `packets` and one per page in `pages`.

3. **Give a reader one group and nothing else:** `INSTRUCTIONS.md`, `worklist.json` and either `packets` or `pages`. A reader who has seen the pages may repeat them as facts, and one who has seen the sources may correct a page instead of reporting what it says. The task is in `INSTRUCTIONS.md`. The reader writes one or more files with one JSON object per line. Large worklists can be split between readers, each with its own output file.

4. **Import** what the reader wrote. Say who or what read; the name appears in every finding that rests on it.

   ```powershell
   py -3.12 -m kblayer read-import --state <state folder> --reader "<who read>" <file> <file>
   ```

5. **Scan again** with the same command as in step 1. Only now do the readings count.

After a change to a source file its reading no longer applies. The next `read-list` lists that file again, and only such files.

## What to look at after an import

- `rejected_by_reason` and `rejected_lines`: proposals that were not taken. Many of one reason mean that the reader misunderstood the format. Correct the lines and import the file again; what was accepted before is not counted twice.
- `files_without_reading` and `pages_without_reading`: files for which no closing line came. The reader may have stopped early.
- `units_stated_by_reader`: numbers whose unit is not in the file. Every finding that rests on one says so.

`status`, the alert report and the coverage receipt say how many files have a current reading, and by whom.

## What the packets contain

The text of your files as the layer stores it: values that look like secrets are replaced by `<redacted>`. The search for secrets can miss an unusual one. If the reader is a service outside your organisation, the packets leave your organisation, so decide that first.

Not in the packets: pages that a later version replaced, files that are not text, files that hold keys or credentials by their name, lock files, bundles, generated files, logs and data dumps, and files of more than 200,000 characters. `worklist.json` lists them with the reason.

## What the check shows and what it does not

It shows that the value, the key, the service and the environment are written where the reader says. It does not show that the reader understood the file. A timeout of the database reported as the service's own timeout passes the check. Findings that rest on a reading therefore name a *probable* source, quote its line and say who read it. Look at the line before you change a document.

For a page it shows that the claim's words are there, not that the page means them as you read them. A finding that rests on such a claim says "the page was read by" and names the reader. Calls that a reader found on a page are taken for a complete list only when the reader marked them so, and the finding then says it.

When a reading and one of the layer's own readers give different values, the difference is recorded and not shown. If you know which file counts, declare it: [declaring-sources.md](declaring-sources.md).
