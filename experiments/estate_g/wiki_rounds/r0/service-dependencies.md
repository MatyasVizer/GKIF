---
title: Service dependencies
origin: derived
derived_from:
  - repos/notebook/src/fits/calls.dot
  - repos/notebook/src/fits/flour-to-van.md
  - repos/notebook/src/fits/keep-apart.md
  - repos/notebook/src/settled/recipes-stay-in-the-house.md
  - repos/notebook/src/settled/vans-do-not-steer-the-ovens.md
  - repos/notebook/src/lookup/time-limits.md
  - repos/notebook/src/night/too-slow.md
---

# Service dependencies

## Who calls whom

| Service | Calls | Is called by |
|---|---|---|
| [bannock](services/bannock.md) | lavash | panettone, focaccia, ciabatta, injera, chapati |
| [panettone](services/panettone.md) | bannock, injera | chapati |
| [focaccia](services/focaccia.md) | bannock, lavash, stollen | pretzel |
| [lavash](services/lavash.md) | nobody | bannock, focaccia, stollen, challah |
| [stollen](services/stollen.md) | lavash | focaccia |
| [challah](services/challah.md) | lavash | chapati |
| [pretzel](services/pretzel.md) | focaccia | nobody |
| [ciabatta](services/ciabatta.md) | bannock, farinata | nobody |
| [injera](services/injera.md) | bannock, farinata | panettone |
| [farinata](services/farinata.md) | nobody | injera, ciabatta |
| [chapati](services/chapati.md) | bannock, challah, panettone | nobody |

lavash and farinata are the ends of every chain. Every other service depends on lavash, directly or through others, so a slow recipe book can show up almost anywhere. farinata is the only one it cannot touch. The `notebook` repository has the same graph as a drawing in `src/fits/calls.dot`; render it with `dot -Tsvg calls.dot`.

## Calls we do not make

These four would work technically and are forbidden. If you think you need one, talk about it first.

| Caller | Must never call | Reason |
|---|---|---|
| chapati | lavash | Recipes are what Wrenbury has and others do not. Nothing reachable from the internet gets near them. |
| injera | focaccia | Vans wait for bread. Bread that waits for vans is stale. |
| ciabatta | stollen | A forecast that knows the shelves starts to forecast the shelves. It was tried, and the rye ran out. |
| bannock | farinata | An order must not fail because a crate is missing. |

The first two were asked for and formally turned down, on 4 February 2025 and 19 August 2025. Both decisions still stand.

## Following a failure

Trace a 504 downwards: look at the services that the failing one calls, then at the ones those call. The deepest 504 is where the trouble started.

Some callers have a shorter time limit than the service they call. In production bannock gives up after 1600 ms while lavash allows itself 3 s, and chapati gives up after 12 s while panettone allows itself 17 s. Comparing the limits suggests that the caller's 504 can then be logged before the one below it, so look slightly later in the log too. (This is a conclusion from the numbers, not something the runbooks say.)

All limits are in [limits and timeouts](limits-and-timeouts.md), and first steps for each code are in the [on-call cheat sheet](on-call-cheat-sheet.md).
