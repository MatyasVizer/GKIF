---
title: ciabatta (demand forecaster)
origin: derived
derived_from:
  - repos/night-jobs/ciabatta/README.md
  - repos/night-jobs/ciabatta/settings.toml
  - repos/night-jobs/ciabatta/cloudformation.yaml
  - repos/night-jobs/ciabatta/src/ciabatta/job.py
  - repos/night-jobs/ciabatta/src/ciabatta/problems.py
  - repos/notebook/src/doing/release.md
  - repos/notebook/src/fits/calls.dot
  - repos/notebook/src/fits/keep-apart.md
  - repos/notebook/src/night/too-slow.md
  - repos/notebook/src/night/turned-away.md
---

# ciabatta, the demand forecaster

Every afternoon ciabatta estimates how much the shops will order over the coming fortnight, so that the buyers know how much flour to get. It takes school holidays and football into account but not the weather, so hot weekends surprise it.

| | |
|---|---|
| Owner | Wye squad (`sq-wye`), see [ownership](../ownership-and-contacts.md) |
| Repository | `night-jobs`, folder `ciabatta` (Python) |
| Release | 1.22.7 |
| Address | `ciabatta.wrenbury.internal:17320` (liveness check only) |
| Production | 2 copies, 6144 MiB each |
| Staging | **does not exist** |

## How it runs

ciabatta is a job, not an API, so there is nothing to call. It starts with its container, does one run, pauses for 24 hours and starts again. The platform uses port 17320 to check that it is alive.

Because there is no staging copy, a new [release](../releases.md) is checked by comparing its forecast with the old one by hand.

## Limits and timeouts

| | |
|---|---|
| Time limit for one run | 420 s in production (`forecast-run-timeout`) |
| Retries on failed calls | no setting, and none documented |
| Body and rate limits | not applicable |

## Dependencies

- Calls [bannock](bannock.md) and [farinata](farinata.md).
- No service calls it.
- Must never call [stollen](stollen.md): a forecast that knows the shelves starts to forecast the shelves.

## When it is in trouble

**`FORECAST-504` (out of time).** Leave it until morning. The forecast of the day before is used instead, and the buyers hardly see the difference.

**`FORECAST-422` (refused).** There are too few past orders for a shop. The message names the shop.

**Restarts.** See the [on-call cheat sheet](../on-call-cheat-sheet.md).
