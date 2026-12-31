---
title: wendle (payment matching)
origin: derived
derived_from:
  - repos/billing/wendle/README.md
  - repos/billing/docs/ops/wendle.md
  - repos/billing/README.md
  - repos/billing/wendle/src/errors.py
  - repos/billing/deploy/prod/wendle-settings.yaml
  - repos/billing/deploy/prod/wendle.yaml
  - repos/platform/handbook/who-calls-whom.md
  - repos/platform/handbook/who-does-what.md
---

# wendle: payment matching

Each morning the bank delivers a file of payments. wendle finds the invoice each payment belongs to and leaves doubtful ones for a person.

| | |
|---|---|
| Owner | crew-bramble |
| Port | 8255 |
| Release | 1.1.7 |
| Time limit (`MATCH_BATCH_DEADLINE`) | 90s per batch in production |
| Retries | none; the next batch picks up what was left |
| Body and rate limits | none configured |
| Copies | 2 in production |
| Memory limit | 704Mi per copy |
| Staging | not run there: the bank has no test files |

## Calling it

No API is documented and no other service calls wendle. Its input is the bank's file.

## Dependencies

- Calls: [corvane](corvane.md).
- Called by: nobody.

## When it is in trouble

A few dozen open payments a day are normal. wendle prefers no match to a wrong one, and the office works through the rest after lunch.

| Sign | Meaning | Action |
|---|---|---|
| WEN-E73 | A batch was closed at the limit; the line says how many payments were left | The next batch takes the rest. If it recurs, look for what was slow |
| WEN-E79 | One payment fits two invoices | Data problem; pass it to the office |
| All of a day's payments open | The bank has changed its file format | Do not match by hand. First ask the bank for the old format |
| A copy disappears | It went over 704Mi and the cluster stopped it | Check memory |

See also: [on-call cheat sheet](../on-call-cheat-sheet.md), [limits and timeouts](../limits-and-timeouts.md).
