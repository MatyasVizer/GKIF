---
title: Test billing
origin: derived
derived_from:
  - repos/back-office/packages/test-billing/README.md
  - repos/back-office/packages/test-billing/catalog-info.yaml
  - repos/back-office/packages/test-billing/openapi.yaml
  - repos/back-office/packages/test-billing/src/main.ts
  - repos/back-office/infra/production/test-billing.tf
  - repos/back-office/infra/staging/test-billing.tf
  - repos/engineering-docs/runbooks/test-billing.md
  - repos/engineering-docs/docs/service-map.md
  - repos/engineering-docs/docs/timeouts-and-quotas.md
  - repos/delivery/apps/sample-registration/values-production.yaml
---

# Test billing

`test-billing` charges each test to the practice's account and sends out the monthly statement.

| | |
|---|---|
| Owner | Finance Systems (`finance-systems`) |
| Code | `back-office`, folder `packages/test-billing` (TypeScript) |
| Port | 7710 |
| Version | 2026.11.1 |
| Runs on | Amazon ECS, 2 tasks in production, 1 in staging |

## Calling it

| Call | Effect |
|---|---|
| `POST /v2/account-lines` | Add a line (201) |
| `GET /v2/account-lines/{lineId}` | Read a line (200) |

A call that runs out of time returns 504 with the code `ACCOUNT_POSTING_TIMED_OUT`. The address is `http://test-billing.ecs.quillhaven.internal:7710`.

**Be careful with repeats.** A line posted twice is charged twice, and it tends to go unnoticed until the end of the month. After a timeout, find out whether the line exists before you post it again.

## Limits

| Limit | Value |
|---|---|
| Request timeout | 22 s in production, 45 s in staging (`ACCOUNT_POSTING_TIMEOUT_MS`) |
| Rate limit | none |
| Request body | 3 MiB |
| Memory per task | 544 MiB |
| Retries on outgoing calls | none |

## Dependencies

It calls [report-composer](report-composer.md). It is called by [sample-registration](sample-registration.md) and [reagent-stock](reagent-stock.md). [tube-tracker](tube-tracker.md) must not call it.

## When it is in trouble

- **`ACCOUNT_POSTING_TIMED_OUT`**: the line was not posted in time; the log line gives the line and the practice. Check report-composer first, and do not raise the limit during the incident.
- **`ACCOUNT_MONTH_CLOSED`**: the line belongs to a month that is already closed. A restart does not help.
- **A statement looks too high**: almost always a panel ordered as single tests. Reopen the month and have the lines grouped again.

If that does not help, call Finance Systems.

## Good to know

A panel costs less than its tests one by one. Its line appears only once the last test of the panel has been ordered; the single lines disappear at that moment.
