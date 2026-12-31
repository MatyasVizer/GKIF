---
title: Credit watch
origin: derived
derived_from:
  - repos/tech-guide/reference/time-limits.md
  - repos/tech-guide/explanation/the-path-of-a-hire.md
  - repos/accounts/credit-watch/README.md
  - repos/accounts/credit-watch/settings/production.ini
  - repos/accounts/credit-watch/credit-watch.nomad.hcl
  - repos/accounts/credit-watch/credit_watch/app.py
  - repos/accounts/credit-watch/service.datadog.yaml
  - repos/api-gateway/kong/kong.yml
  - repos/tech-guide/how-to/alerts/score-fetch-timed-out.md
  - repos/tech-guide/how-to/release.md
---

# Credit watch

`credit-watch` is a background worker. It asks a credit agency about customers with open contracts and warns the depots about risky ones. The warning is advice only: depot managers often know better and decide otherwise.

| | |
|:--|:--|
| Owner | Money Engineering (`money-eng`, money-eng@wraxholme.example) |
| Code | `accounts/credit-watch`, Python |
| Version | 0.16.4 |
| Port | 4830, checked by Nomad over TCP |
| Production size | 2 instances, 256 MiB each |
| Staging | None |

## Calling it

There is nothing to call: it has no API description and no gateway route.

## Limits

- Time limit: 100 s in production (`score_fetch_timeout_sec`), the longest of all services.
- Failed calls are retried up to 2 times.

## Dependencies

It calls [hire-desk](hire-desk.md) and the external credit agency. No service calls it.

## When it is in trouble

**`score_fetch_timed_out`** means a score did not arrive in time.

1. Check hire-desk.
2. If hire-desk is well, leave it until morning. The agency does maintenance at night, and day-old scores do no harm.
3. If it lasts more than about a quarter of the night, the runbook says to wake Money Engineering. Weigh that against step 2.

Do not raise the time limit to silence the alert.

**`score_customer_unknown`** is not a fault. The agency does not know the customer.

As there is no staging, read every change twice before release; see [releases](../releases.md). See also the [on-call cheat sheet](../on-call-cheat-sheet.md).
