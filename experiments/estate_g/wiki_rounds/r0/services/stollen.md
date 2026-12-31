---
title: stollen (ingredient store)
origin: derived
derived_from:
  - repos/bakehouse/README.md
  - repos/bakehouse/stollen/settings.toml
  - repos/bakehouse/stollen/openapi.json
  - repos/bakehouse/stollen/cloudformation.yaml
  - repos/bakehouse/stollen/src/stollen/problems.py
  - repos/groundworks/gateway/krakend.json
  - repos/notebook/src/fits/calls.dot
  - repos/notebook/src/fits/keep-apart.md
  - repos/notebook/src/night/too-slow.md
  - repos/notebook/src/night/turned-away.md
---

# stollen, the ingredient store

stollen counts flour, butter, seeds and everything else on the shelves, and says when to buy more. Flour is counted by weighing the silo, which sways in strong wind, so small jumps in that number are normal.

| | |
|---|---|
| Owner | Teme squad (`sq-teme`), see [ownership](../ownership-and-contacts.md) |
| Repository | `bakehouse`, folder `stollen` (Python, FastAPI) |
| Release | 4.7.2 |
| Address | `stollen.wrenbury.internal:17230` |
| Production | 3 copies, 2048 MiB each |
| Staging | 1 copy, 2048 MiB |

## Calling it

| Request | Purpose | Success |
|---|---|---|
| `POST /v1/goods-in` | Book in a delivery | 201 |
| `GET /v1/goods-in/{delivery_no}` | Read a delivery | 200 |

Both are also available through the [gateway](../api-reference.md). When experimenting, use the flour from the test silo: somebody once ordered eleven tonnes of poppy seed from a laptop.

## Limits and timeouts

| | |
|---|---|
| Time limit | 11 s in production, 29 s in staging (`stock-count-timeout`) |
| Largest body | 5 MiB |
| Gateway rate limit | 760 requests per minute per client |
| Retries on failed calls | 2 |

## Dependencies

- Calls [lavash](lavash.md).
- Called by [focaccia](focaccia.md).
- Must never be called by [ciabatta](ciabatta.md): a forecast that knows the shelves starts to forecast the shelves. It was tried, and the rye ran out.

## When it is in trouble

**`STOCK-504` (out of time).** Check lavash for an earlier `RECIPE-504`, then check whether a stocktake is under way. A stocktake locks one shelf after another, and the storekeeper can pause it from the handheld.

**`STOCK-422` (refused).** The delivery has no lot number for one of its ingredients. The message names the ingredient.

**Restarts.** See the [on-call cheat sheet](../on-call-cheat-sheet.md).
