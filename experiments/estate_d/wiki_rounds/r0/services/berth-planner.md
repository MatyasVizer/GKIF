---
title: Berth planner
origin: derived
derived_from:
  - repos/sailing-platform/berth-planner/README.md
  - repos/sailing-platform/berth-planner/deploy/base/app.yaml
  - repos/sailing-platform/berth-planner/deploy/base/edge.yaml
  - repos/sailing-platform/berth-planner/deploy/overlays/prod/kustomization.yaml
  - repos/sailing-platform/berth-planner/deploy/overlays/stage/kustomization.yaml
  - repos/sailing-platform/berth-planner/src/main/kotlin/Main.kt
  - repos/sailing-platform/docs/on-call.md
  - repos/api-contracts/openapi/berth-planner.yaml
  - repos/handbook/registry/services.toml
  - repos/handbook/registry/squads.toml
  - repos/handbook/reviews/2026-07-02-the-foggy-thursday.md
---
# Berth planner

`berth-planner` assigns ships to moorings, taking into account the tide, the ship's length and whatever is out of order that day.

| | |
|---|---|
| Owner | Wheelhouse, `#wheelhouse` |
| Code | `sailing-platform/berth-planner` (Kotlin) |
| Version | 1.7.4 |
| Port | 10125 |
| Inside the cluster | `http://berth-planner.sailing-platform:10125` |
| Through the proxy | `berth-planner.tolvanes.example` |
| Production | 2 replicas, 1152 MiB each |

## Calling it

| Request | Purpose | Success |
|---|---|---|
| `POST /v1/berth-plans` | Add a berth plan | 201 |
| `GET /v1/berth-plans/{planId}` | Show a berth plan | 200 |

Every plan is computed from scratch. Two plans for the same day can differ with no change in the inputs, and both are valid, so do not treat a difference as a bug.

## Limits and timeouts

- 260 requests per minute per client address (429 beyond that).
- Bodies up to 4 MiB (413 beyond that).
- Time limit: 40 s in production, 100 s in staging, set by `BERTH_PLAN_TIMEOUT_SECONDS`. Expiry gives 503 with `ERR_BERTH_PLAN_TIMEOUT`.

## Dependencies

It calls no other service of ours. [timetable-api](timetable-api.md) and [position-listener](position-listener.md) call it. [booking-site](booking-site.md) is not allowed to.

## When it is in trouble

1. **`ERR_BERTH_PLAN_TIMEOUT`**: with no services behind it, look at the database. Also ask whether something is requesting plans over and over: in July 2026 changing fog forecasts kept both replicas busy with plans nobody was waiting for any more. See [lessons from incidents](../lessons-from-incidents.md).
2. **No plan comes out at all**: a ramp is probably marked broken at both ends of a crossing. Ask the harbour master which mark is out of date.
3. **`ERR_BERTH_TIDE_UNKNOWN`**: there is no tide table for the harbour in the request. This is a refusal, not a fault; leave the program running.
