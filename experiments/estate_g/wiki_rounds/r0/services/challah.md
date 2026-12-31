---
title: challah (label printer)
origin: derived
derived_from:
  - repos/bakehouse/README.md
  - repos/bakehouse/challah/settings.toml
  - repos/bakehouse/challah/openapi.json
  - repos/bakehouse/challah/cloudformation.yaml
  - repos/bakehouse/challah/src/challah/problems.py
  - repos/groundworks/gateway/krakend.json
  - repos/notebook/src/fits/calls.dot
  - repos/notebook/src/night/too-slow.md
  - repos/notebook/src/night/turned-away.md
---

# challah, the label printer

challah prints the label on each bag, with ingredients, allergens and the best-before day. Allergens are in bold because the law requires it. Never restyle a label without the food safety officer.

| | |
|---|---|
| Owner | Teme squad (`sq-teme`), see [ownership](../ownership-and-contacts.md) |
| Repository | `bakehouse`, folder `challah` (Python, FastAPI) |
| Release | 2.13.4 |
| Address | `challah.wrenbury.internal:17240` |
| Production | 3 copies, 512 MiB each |
| Staging | 1 copy, 512 MiB |

## Calling it

| Request | Purpose | Success |
|---|---|---|
| `POST /v2/labels` | Create a label | 201 |
| `GET /v2/labels/{label_no}` | Read a label | 200 |

Both are also available through the [gateway](../api-reference.md).

## Limits and timeouts

| | |
|---|---|
| Time limit | 6 s in production, 15 s in staging (`label-print-timeout`) |
| Largest body | 1 MiB, the smallest of all services |
| Gateway rate limit | 1350 requests per minute per client |
| Retries on failed calls | 4 |

## Dependencies

- Calls [lavash](lavash.md).
- Called by [chapati](chapati.md).

## When it is in trouble

**`LABEL-504` (out of time).** Check lavash for an earlier `RECIPE-504`. Otherwise walk to the printers and look for the red lamp; it is usually paper. Bags without a label may not leave the building.

**`LABEL-422` (refused).** The label lacks the allergens of its recipe. The message names the recipe.

**Restarts.** See the [on-call cheat sheet](../on-call-cheat-sheet.md).
