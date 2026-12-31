---
title: pretzel (oven watcher)
origin: derived
derived_from:
  - repos/night-jobs/pretzel/README.md
  - repos/night-jobs/pretzel/settings.toml
  - repos/night-jobs/pretzel/cloudformation.yaml
  - repos/night-jobs/pretzel/src/pretzel/job.py
  - repos/night-jobs/pretzel/src/pretzel/problems.py
  - repos/notebook/src/fits/calls.dot
  - repos/notebook/src/night/too-slow.md
  - repos/notebook/src/night/turned-away.md
---

# pretzel, the oven watcher

pretzel goes round all ovens, reads their temperatures and compares them with the bake plan. The oldest oven reports in Fahrenheit. pretzel knows this, but the display on the oven door does not say so.

| | |
|---|---|
| Owner | Wye squad (`sq-wye`), see [ownership](../ownership-and-contacts.md) |
| Repository | `night-jobs`, folder `pretzel` (Python) |
| Release | 0.33.5 |
| Address | `pretzel.wrenbury.internal:17310` (liveness check only) |
| Production | 2 copies, 1024 MiB each |
| Staging | 1 copy, 1024 MiB |

## How it runs

pretzel is a job, not an API, so there is nothing to call. It starts with its container, does a round, pauses for 60 seconds and starts again. The platform uses port 17310 to check that it is alive.

## Limits and timeouts

| | |
|---|---|
| Time limit for one round | 130 s in production, 210 s in staging (`oven-round-timeout`) |
| Retries on failed calls | 5 |
| Body and rate limits | not applicable |

## Dependencies

- Calls [focaccia](focaccia.md).
- No service calls it.

## When it is in trouble

**`OVEN-504` (out of time).** The message names the oven that kept silent. Send somebody with a thermometer, and take that oven out of the round until its gateway has been restarted. Check focaccia for a `PLAN-504` as well.

**`OVEN-416` (refused).** An oven reports a temperature that no oven reaches.

**Restarts.** See the [on-call cheat sheet](../on-call-cheat-sheet.md).
