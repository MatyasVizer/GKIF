---
title: injera (round planner)
origin: derived
derived_from:
  - repos/dispatch/injera/README.md
  - repos/dispatch/injera/api/main.tsp
  - repos/dispatch/injera/config/production.toml
  - repos/dispatch/injera/config/staging.toml
  - repos/dispatch/injera/cloudformation.yaml
  - repos/dispatch/injera/src/problem.rs
  - repos/groundworks/gateway/krakend.json
  - repos/notebook/src/fits/calls.dot
  - repos/notebook/src/fits/keep-apart.md
  - repos/notebook/src/settled/vans-do-not-steer-the-ovens.md
  - repos/notebook/src/night/too-slow.md
  - repos/notebook/src/night/turned-away.md
---

# injera, the round planner

injera works out which van visits which shops and in which order, and prints the driver's sheet. If a driver changes a round by hand, the change is kept until that driver goes on holiday.

| | |
|---|---|
| Owner | Avon squad (`sq-avon`), see [ownership](../ownership-and-contacts.md) |
| Repository | `dispatch`, folder `injera` (Rust, axum) |
| Release | 5.5.4 |
| Address | `injera.wrenbury.internal:17410` |
| Production | 2 copies, 2048 MiB each |
| Staging | 1 copy, 2048 MiB |

## Calling it

| Request | Purpose | Success |
|---|---|---|
| `POST /v1/delivery-rounds` | Create a round | 201 |
| `GET /v1/delivery-rounds/{round_no}` | Read a round | 200 |
| `DELETE /v1/delivery-rounds/{round_no}` | Drop a round | 204 |

All three are also available through the [gateway](../api-reference.md).

## Limits and timeouts

| | |
|---|---|
| Time limit | 28 s in production, 75 s in staging (`round-plan-timeout`) |
| Largest body | 4 MiB |
| Gateway rate limit | 240 requests per minute per client, the lowest of all |
| Retries on failed calls | 3 |

## Dependencies

- Calls [bannock](bannock.md) and [farinata](farinata.md).
- Called by [panettone](panettone.md).
- Must never call [focaccia](focaccia.md). Settled on 19 August 2025: the bake plan is made first and the rounds take it as it is, even if some vans leave later than they might.

## When it is in trouble

**`ROUND-504` (out of time).** Check bannock and farinata for an earlier 504. Meanwhile give out yesterday's sheets, which are nearly right.

**`ROUND-409` (refused).** The round has more crates than the van can carry.

**Restarts.** See the [on-call cheat sheet](../on-call-cheat-sheet.md).
