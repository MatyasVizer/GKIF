---
title: Timetable API
origin: derived
derived_from:
  - repos/sailing-platform/timetable-api/README.md
  - repos/sailing-platform/timetable-api/deploy/base/app.yaml
  - repos/sailing-platform/timetable-api/deploy/base/edge.yaml
  - repos/sailing-platform/timetable-api/deploy/overlays/prod/kustomization.yaml
  - repos/sailing-platform/timetable-api/deploy/overlays/stage/kustomization.yaml
  - repos/sailing-platform/timetable-api/src/main/kotlin/Main.kt
  - repos/sailing-platform/docs/on-call.md
  - repos/api-contracts/openapi/timetable-api.yaml
  - repos/handbook/registry/services.toml
  - repos/handbook/registry/squads.toml
  - repos/handbook/reviews/2026-07-02-the-foggy-thursday.md
---
# Timetable API

`timetable-api` holds every departure of the season: ship, crossing, hour, and whether it is running late. Five other services call it, more than any other service on the platform, so trouble here spreads quickly.

| | |
|---|---|
| Owner | Wheelhouse, `#wheelhouse` |
| Code | `sailing-platform/timetable-api` (Kotlin) |
| Version | 3.12.0 |
| Port | 10110 |
| Inside the cluster | `http://timetable-api.sailing-platform:10110` |
| Through the proxy | `timetable-api.tolvanes.example` |
| Production | 5 replicas, 768 MiB each |

## Calling it

| Request | Purpose | Success |
|---|---|---|
| `POST /v3/sailings` | Add a sailing | 201 |
| `GET /v3/sailings/{sailingCode}` | Show a sailing | 200 |
| `DELETE /v3/sailings/{sailingCode}` | Give up a sailing | 204 |

## Limits and timeouts

- 4800 requests per minute per client address; beyond that you get 429.
- Bodies up to 2 MiB; larger ones get 413.
- Time limit: 3 s in production, 9 s in staging, set by `SAILING_LOOKUP_TIMEOUT_SECONDS`. When it runs out, callers get 503 with `ERR_SAILING_LOOKUP_TIMEOUT`.

## Dependencies

It calls [berth-planner](berth-planner.md), with up to 2 retries and a growing pause between them. Its callers are [reservation-api](reservation-api.md), [booking-site](booking-site.md), [lane-allocator](lane-allocator.md), [crew-roster](crew-roster.md) and [position-listener](position-listener.md).

The berth planner is allowed 40 s in production, far longer than the 3 s here. That mismatch is how fog took departures off the website in July 2026; see [lessons from incidents](../lessons-from-incidents.md).

## When it is in trouble

1. **`ERR_SAILING_LOOKUP_TIMEOUT`**: check berth-planner first.
2. **Departures an hour off**: this happens when the clocks change. The stored hours are correct and the cached ones are wrong, so reload the season file.
3. **`ERR_SAILING_SEASON_CLOSED`**: the caller asked about a closed season. The service is fine; do not restart it.

## Good to know

The winter and summer timetables overlap for one week in April. A departure may then appear twice, and the summer entry takes precedence.
