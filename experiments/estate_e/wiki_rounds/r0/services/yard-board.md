---
title: Yard board
origin: derived
derived_from:
  - repos/depot-ops/apps/yard_board/README.md
  - repos/depot-ops/apps/yard_board/openapi.yaml
  - repos/depot-ops/apps/yard_board/yard-board.nomad.hcl
  - repos/depot-ops/apps/yard_board/lib/yard_board.ex
  - repos/depot-ops/apps/yard_board/service.datadog.yaml
  - repos/depot-ops/config/production.exs
  - repos/depot-ops/config/staging.exs
  - repos/api-gateway/kong/kong.yml
  - repos/tech-guide/how-to/alerts/slot-update-timed-out.md
  - repos/tech-guide/how-to/set-up-a-depot-tablet.md
  - repos/tech-guide/explanation/the-path-of-a-hire.md
  - repos/tech-guide/explanation/closed-doors.md
---

# Yard board

`yard-board` shows which machine stands on which spot in each yard, on the big screen and on the depot tablets.

| | |
|:--|:--|
| Owner | Depot Engineering (`depot-eng`, depot-eng@wraxholme.example) |
| Code | `depot-ops/apps/yard_board`, Elixir |
| Version | 2.13.1 |
| Address | `http://yard-board.service.consul:4710` |
| Production size | 3 instances, 448 MiB each |

## Calling it

JSON only. No login is needed inside the depot network.

| Request | Purpose | Success |
|:--|:--|:--|
| `POST /v3/yard-slots` | Create a yard slot | 201 |
| `GET /v3/yard-slots/{slotId}` | Fetch a slot | 200 |
| `DELETE /v3/yard-slots/{slotId}` | End a slot | 202 |

Any of these can return 504 with problem type `slot_update_timed_out`.

The data is only as fresh as the drivers make it. They park first and update the board later, so early in the morning it can still show the day before.

## Limits

- Time limit: 8 s in production, 22 s in staging (`slot_update_timeout`).
- Through the gateway: 2600 requests per minute per client, bodies up to 1 MiB, the smallest allowance of any service.
- Failed calls to other services are retried up to 2 times.
- A tablet session lasts 10 hours, after which someone must sign in again with the depot's account.

## Dependencies

It calls [machine-register](machine-register.md). It is called by [workshop-queue](workshop-queue.md), [haulage-planner](haulage-planner.md) and [web-counter](web-counter.md). It must never call [invoice-press](invoice-press.md).

## When it is in trouble

**`slot_update_timed_out`** means a slot was not updated in time.

1. Check machine-register first; a slow register looks the same from here.
2. Trust what the yard foreman sees. If screen and yard disagree in a single depot, that depot's line is down, and the entries catch up on their own.
3. If it lasts more than about a quarter of the night, wake Depot Engineering.

Do not raise the time limit to silence the alert.

**`slot_already_taken`** is not a fault. Another machine occupies that slot.

See also the [on-call cheat sheet](../on-call-cheat-sheet.md).
