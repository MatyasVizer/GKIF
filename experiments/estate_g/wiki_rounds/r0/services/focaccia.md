---
title: focaccia (bake planner)
origin: derived
derived_from:
  - repos/bakehouse/README.md
  - repos/bakehouse/focaccia/settings.toml
  - repos/bakehouse/focaccia/openapi.json
  - repos/bakehouse/focaccia/cloudformation.yaml
  - repos/bakehouse/focaccia/src/focaccia/problems.py
  - repos/groundworks/gateway/krakend.json
  - repos/notebook/src/fits/calls.dot
  - repos/notebook/src/fits/keep-apart.md
  - repos/notebook/src/night/too-slow.md
  - repos/notebook/src/night/turned-away.md
  - repos/notebook/src/bad-nights/2026-09-17-the-recipe-book.md
---

# focaccia, the bake planner

focaccia decides which dough goes into which oven, and at what hour of the night. Its plan is a proposal: the head baker may overrule it with a grease pencil, and the plan on the wall is the one that counts.

| | |
|---|---|
| Owner | Wye squad (`sq-wye`), see [ownership](../ownership-and-contacts.md) |
| Repository | `bakehouse`, folder `focaccia` (Python, FastAPI) |
| Release | 3.6.3 |
| Address | `focaccia.wrenbury.internal:17210` |
| Production | 2 copies, 4096 MiB each |
| Staging | 1 copy, 4096 MiB |

It shares a repository with three Teme services but belongs to Wye.

## Calling it

| Request | Purpose | Success |
|---|---|---|
| `POST /v3/bake-plans` | Create a plan | 201 |
| `GET /v3/bake-plans/{plan_no}` | Read a plan | 200 |

Both are also available through the [gateway](../api-reference.md).

## Limits and timeouts

| | |
|---|---|
| Time limit | 55 s in production, 140 s in staging (`bake-plan-timeout`) |
| Largest body | 10 MiB |
| Gateway rate limit | 310 requests per minute per client |
| Retries on failed calls | no setting, and none documented |

## Dependencies

- Calls [bannock](bannock.md), [lavash](lavash.md) and [stollen](stollen.md).
- Called by [pretzel](pretzel.md).
- Must never be called by [injera](injera.md): the plan is made first and the rounds follow it. See [service dependencies](../service-dependencies.md).

## When it is in trouble

**`PLAN-504` (out of time).** focaccia has three services behind it and tends to complain loudest, so check them for an earlier 504 first. Restarting it did not help on the [night of 17 September 2026](../lessons-from-incidents.md). If the fault really is here, plan each bakery separately. If that fails too, last week's plan for the same weekday hangs in the bakehouse office.

**`PLAN-409` (refused).** The plan needs an oven that is out of use.

**Restarts.** See the [on-call cheat sheet](../on-call-cheat-sheet.md).
