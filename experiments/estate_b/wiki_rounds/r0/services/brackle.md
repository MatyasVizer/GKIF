---
title: brackle (tariff service)
origin: derived
derived_from:
  - repos/billing/brackle/README.md
  - repos/billing/docs/ops/brackle.md
  - repos/billing/brackle/openapi.json
  - repos/billing/brackle/src/errors.py
  - repos/billing/deploy/prod/brackle-settings.yaml
  - repos/billing/deploy/prod/brackle.yaml
  - repos/billing/deploy/staging/brackle-settings.yaml
  - repos/billing/deploy/staging/brackle.yaml
  - repos/platform/handbook/who-calls-whom.md
  - repos/platform/handbook/who-does-what.md
---

# brackle: tariff service

brackle knows the price of a cubic metre, for which household class and from which day. The board sets the prices; brackle only applies them.

| | |
|---|---|
| Owner | crew-bramble |
| Port | 8230 |
| Release | 2.0.8 |
| Time limit (`TARIFF_LOOKUP_TIMEOUT`) | 750ms production, 2000ms staging |
| Retries | up to 2 |
| Largest body | 1 MiB |
| Rate limit | 2700 requests a minute |
| Copies | 2 production, 1 staging |
| Memory limit | 384Mi per copy |

## Calling it

| Method and path | Purpose | Success |
|---|---|---|
| `POST /api/v2/tariff-tables` | Create a table | 201 |
| `GET /api/v2/tariff-tables/{table_id}` | Fetch one | 200 |

A 503 means the time limit was exceeded (BRK-E44).

**Watch the first day.** A tariff table has a start date but no end date: it applies until the next one begins. Entering a table with too early a date changes prices without any warning.

## Dependencies

- Calls: nobody.
- Called by: [corvane](corvane.md).

## When it is in trouble

| Sign | Meaning | Action |
|---|---|---|
| BRK-E44 | No tariff found for a household class within the limit | Look for what was slow |
| BRK-E52 | Two tables begin on the same day | Data problem; pass it to the office |
| Price wrong for everybody | A table with the wrong first day | Check the table's first day |
| Price wrong for one member | Almost always a wrong household class | Check the member's class |
| A copy disappears | It went over 384Mi and the cluster stopped it | Check memory before suspecting a crash |

See also: [on-call cheat sheet](../on-call-cheat-sheet.md), [limits and timeouts](../limits-and-timeouts.md).
