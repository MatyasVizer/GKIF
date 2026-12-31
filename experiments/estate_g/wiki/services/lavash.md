---
title: lavash (recipe book)
origin: derived
derived_from:
  - repos/bakehouse/README.md
  - repos/bakehouse/lavash/settings.toml
  - repos/bakehouse/lavash/openapi.json
  - repos/bakehouse/lavash/cloudformation.yaml
  - repos/bakehouse/lavash/src/lavash/problems.py
  - repos/groundworks/gateway/krakend.json
  - repos/notebook/src/fits/calls.dot
  - repos/notebook/src/fits/keep-apart.md
  - repos/notebook/src/settled/recipes-stay-in-the-house.md
  - repos/notebook/src/night/too-slow.md
  - repos/notebook/src/night/turned-away.md
  - repos/notebook/src/bad-nights/2026-09-17-the-recipe-book.md
---

# lavash, the recipe book

lavash keeps every recipe with its weights, steps and allergens, plus all earlier versions. Weights assume flour at 14 percent moisture. When the mill delivers a damp lot, the bakers correct by hand and nothing changes in lavash.

| | |
|---|---|
| Owner | Teme squad (`sq-teme`), see [ownership](../ownership-and-contacts.md) |
| Repository | `bakehouse`, folder `lavash` (Python, FastAPI) |
| Release | 12.1.6 |
| Address | `lavash.wrenbury.internal:17220` |
| Production | 4 copies, 1024 MiB each |
| Staging | 1 copy, 1024 MiB |

## Calling it

| Request | Purpose | Success |
|---|---|---|
| `POST /v6/recipes` | Create a recipe | 201 |
| `GET /v6/recipes/{recipe_no}` | Read a recipe | 200 |

Both are also available through the [gateway](../api-reference.md).

## Limits and timeouts

| | |
|---|---|
| Time limit | 3 s in production, 8 s in staging (`recipe-read-timeout`) |
| Largest body | 12 MiB |
| Gateway rate limit | 2900 requests per minute per client |
| Retries on failed calls | not applicable, it calls nobody |

## Dependencies

- Calls no other service.
- Called by [bannock](bannock.md), [focaccia](focaccia.md), [stollen](stollen.md) and [challah](challah.md). Trouble here therefore spreads widely.
- Must never be called by [chapati](chapati.md): no page reachable from the internet gets near the recipes. This was settled on 4 February 2025. Shops find what they need on the bag, and allergen questions come by telephone.

## When it is in trouble

**`RECIPE-504` (out of time).** Somebody is probably exporting the whole book. The export screen shows who, and the export can be stopped there without harm. This caused the [night of 17 September 2026](../lessons-from-incidents.md); since then an export reads at night only when somebody has allowed it. As a last resort, every bakery has the main recipes on paper in a drawer.

**`RECIPE-423` (refused).** The recipe is being tasted and is locked. The message names who holds the lock.

**Restarts.** See the [on-call cheat sheet](../on-call-cheat-sheet.md).
