---
title: Haulage planner
origin: derived
derived_from:
  - repos/depot-ops/apps/haulage_planner/README.md
  - repos/depot-ops/apps/haulage_planner/openapi.yaml
  - repos/depot-ops/apps/haulage_planner/haulage-planner.nomad.hcl
  - repos/depot-ops/apps/haulage_planner/lib/haulage_planner.ex
  - repos/depot-ops/apps/haulage_planner/service.datadog.yaml
  - repos/depot-ops/config/production.exs
  - repos/depot-ops/config/staging.exs
  - repos/api-gateway/kong/kong.yml
  - repos/tech-guide/how-to/alerts/trip-plan-timed-out.md
  - repos/tech-guide/choices/2025-06-the-public-pages-do-not-see-the-fleet.md
  - repos/tech-guide/explanation/the-path-of-a-hire.md
---

# Haulage planner

`haulage-planner` decides which low-loader carries which machine to which building site, and in what order.

| | |
|:--|:--|
| Owner | Depot Engineering (`depot-eng`, depot-eng@wraxholme.example) |
| Code | `depot-ops/apps/haulage_planner`, Elixir |
| Version | 4.5.0 |
| Address | `http://haulage-planner.service.consul:4730` |
| Production size | 2 instances, 1664 MiB each |

## Calling it

JSON only. No login is needed inside the depot network.

| Request | Purpose | Success |
|:--|:--|:--|
| `POST /v2/haulage-trips` | Create a trip | 201 |
| `GET /v2/haulage-trips/{tripId}` | Fetch a trip | 200 |

Either can return 504 with problem type `trip_plan_timed_out`.

Low bridges are entered by hand by drivers who have come across them. A route can therefore miss a bridge nobody has reported.

## Limits

- Time limit: 55 s in production, 130 s in staging (`trip_plan_timeout`).
- Through the gateway: 210 requests per minute per client, the tightest rate limit we have, and bodies up to 3 MiB.
- Failed calls to other services are retried up to 3 times.

## Dependencies

It calls [hire-desk](hire-desk.md) and [yard-board](yard-board.md). No service calls it.

[web-counter](web-counter.md) in particular must never do so, because trips contain other customers' addresses.

## When it is in trouble

**`trip_plan_timed_out`** means no route was found in time.

1. Check hire-desk and yard-board.
2. Remove the widest machine from the plan and run it again. A load that fits no lorry keeps the planner searching until its time is up.
3. If it lasts more than about a quarter of the night, wake Depot Engineering.

Do not raise the time limit to silence the alert.

**`trip_load_too_wide`** is not a fault. The load needs an escort on one of the roads.

See also the [on-call cheat sheet](../on-call-cheat-sheet.md).
