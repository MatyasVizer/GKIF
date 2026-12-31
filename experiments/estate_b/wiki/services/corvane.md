---
title: corvane (invoice service)
origin: derived
derived_from:
  - repos/billing/corvane/README.md
  - repos/billing/docs/ops/corvane.md
  - repos/billing/corvane/openapi.json
  - repos/billing/corvane/src/errors.py
  - repos/billing/deploy/prod/corvane-settings.yaml
  - repos/billing/deploy/prod/corvane.yaml
  - repos/billing/deploy/staging/corvane-settings.yaml
  - repos/billing/deploy/staging/corvane.yaml
  - repos/platform/handbook/who-calls-whom.md
  - repos/platform/handbook/who-does-what.md
  - repos/platform/handbook/releases.md
---

# corvane: invoice service

corvane turns readings and tariffs into invoices four times a year. Between runs it handles members who move, complain or pay in instalments.

| | |
|---|---|
| Owner | crew-bramble |
| Port | 8242 |
| Release | 4.11.0 |
| Time limit (`INVOICE_RUN_DEADLINE`) | 25s production, 75s staging |
| Retries | up to 5 |
| Largest body | 4 MiB |
| Rate limit | none configured |
| Copies | 3 production, 1 staging |
| Memory limit | 1408Mi per copy |

## Calling it

| Method and path | Purpose | Success |
|---|---|---|
| `POST /api/v4/invoices` | Create an invoice | 201 |
| `GET /api/v4/invoices/{invoice_no}` | Fetch one | 200 |
| `DELETE /api/v4/invoices/{invoice_no}/draft` | Discard it, only while it is a draft | 204 |

A 503 means the time limit was exceeded (CRV-E60).

Invoice numbers have no gaps, because the auditors require it. A run that stops halfway keeps the numbers it has used and continues from there.

## Dependencies

- Calls: [brackle](brackle.md), [ostwick](ostwick.md), [fenwright](fenwright.md).
- Called by: [wendle](wendle.md), [dunmere](dunmere.md).
- **[yarrick](yarrick.md) must never call it.**

[Releases](../releases.md) of every program are frozen for 5 days before an invoice run.

## When it is in trouble

| Sign | Meaning | Action |
|---|---|---|
| CRV-E60 | A run is stuck; the line names the run, the household, the silent upstream and the elapsed time | Look at the upstream it names |
| CRV-E67 | A household has no class on a given day | Data problem; pass it to the office |
| Run stands still | One household without a class is enough to stop a run | Find the last invoice number in the log and check the household it belongs to |
| A copy disappears | It went over 1408Mi and the cluster stopped it | Check memory |

See also: [on-call cheat sheet](../on-call-cheat-sheet.md), [limits and timeouts](../limits-and-timeouts.md).
