---
id: GUIDE-ALERTS-CI
type: guide
title: "Alerts in a pipeline"
status: draft
date: 2026-12-23
owner: maintainer
author_kind: agent
---

# Alerts in a pipeline

Scan the documents, show what is not right on the pull request, and fail when a change adds a new problem.

**What was tried.** The shell version below was run in Git Bash on Windows against a temporary knowledge base on 2026-12-23. The SARIF output was checked against the published 2.1.0 schema with a small checker, not a full validator. **The GitHub workflow itself has not been run.**

## What the exit code means

`alerts --fail-on any|new|none` ends with:

| Code | Meaning |
|---|---|
| 0 | No alert that you asked to fail on |
| 3 | At least one such alert |
| 1 | The check could not be made: no scan, an unknown scan number, or the comparison step did not finish |
| 2 | The command line is wrong |

An empty list is not an approval. Every output says how many entries were captured and that files without an alert are unverified, not approved.

## Shell version

`KB` is how you start the tool. The state folder must be outside the scanned folder, and so must every output file; the tool refuses to write into a folder it scans.

```bash
KB="python /path/to/tool/kblayer/__main__.py"
STATE=/tmp/kb-state

git checkout --quiet "$BASE_COMMIT"
$KB scan . --state "$STATE"            # scan 1: the state before the change
git checkout --quiet "$HEAD_COMMIT"
$KB scan . --state "$STATE"            # scan 2: with the change

$KB alerts --state "$STATE" --since-scan 1 --format md --out "$STATE/alerts.md"
$KB alerts --state "$STATE" --since-scan 1 --fail-on new
```

Start with an empty state folder, so that the scan before the change is number 1. `scan` prints its number as `scan_id`. Each scan run from the command line records its alerts, which is what "new" is compared with. If a scan was made another way, "new" falls back to "one of the two passages was not in the earlier scan", and the output says so.

For a page to read or keep as a build artifact:

```bash
$KB report --state "$STATE" --out "$STATE/report.html"
```

## GitHub Actions

Set `KBLAYER_REPOSITORY` to where the tool is kept; it has no published package. Action versions and permissions follow [GitHub's page on uploading SARIF](https://docs.github.com/en/code-security/code-scanning/integrating-with-code-scanning/uploading-a-sarif-file-to-github), read on 2026-12-23. Private repositories need GitHub Code Security for the upload; without it, remove that step and keep the summary and the gate.

```yaml
name: Knowledge base alerts
on: pull_request

permissions:
  contents: read
  security-events: write   # to upload the SARIF file
  actions: read            # needed for private repositories only

jobs:
  alerts:
    runs-on: ubuntu-latest
    env:
      KBLAYER_REPOSITORY: https://github.com/OWNER/REPOSITORY
      BASE: ${{ github.event.pull_request.base.sha }}
    steps:
      - uses: actions/checkout@v6
        with:
          fetch-depth: 0
      - uses: actions/setup-python@v6
        with:
          python-version: "3.12"
      - name: Scan before and after the change
        run: |
          git clone --depth 1 "$KBLAYER_REPOSITORY" "$RUNNER_TEMP/tool"
          KB="python $RUNNER_TEMP/tool/kblayer/__main__.py"
          STATE="$RUNNER_TEMP/kb-state"
          HEAD_COMMIT="$(git rev-parse HEAD)"
          git checkout --quiet "$BASE"
          $KB scan . --state "$STATE"
          git checkout --quiet "$HEAD_COMMIT"
          $KB scan . --state "$STATE"
          $KB alerts --state "$STATE" --since-scan 1 --format sarif --out "$RUNNER_TEMP/kblayer.sarif"
          $KB alerts --state "$STATE" --since-scan 1 --format md >> "$GITHUB_STEP_SUMMARY"
      - name: Show the alerts on the files
        uses: github/codeql-action/upload-sarif@v4
        with:
          sarif_file: ${{ runner.temp }}/kblayer.sarif
          category: kblayer
      - name: Fail on new alerts
        run: |
          python "$RUNNER_TEMP/tool/kblayer/__main__.py" alerts \
            --state "$RUNNER_TEMP/kb-state" --since-scan 1 --fail-on new
```

UNCONFIRMED: `actions/setup-python@v6` as the current version, and an absolute path in `sarif_file`.

- **Scan the top folder of the repository.** Paths in the SARIF file are relative to the scanned folder, and GitHub reads them from the top of the repository.
- **Pull requests from forks** get a read-only token, so the upload step fails there.
- **Text from the documents** appears in the summary only inside code spans and code blocks, so it cannot mention people or add links.

## Severity

| Finding | Declared link | Inferred link |
|---|---|---|
| Superseded, or matches an older version | high | medium, "probable" |
| Value differs from the source | high | medium, "probable" |
| Two passages disagree | medium | low, "probable" |
| Declared derived, no source captured | low | low |

A page that names its source in `derived_from` can still give a "probable" alert: the declaration links the two files, but which passage belongs to which is inferred.

A repository that keeps old versions of its documents on purpose gets a high alert for every passage that changed since. Use `--fail-on new` there, not `--fail-on any`.
