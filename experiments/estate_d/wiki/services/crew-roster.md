---
title: Crew roster
origin: derived
derived_from:
  - repos/shoreside/crew-roster/README.md
  - repos/shoreside/crew-roster/deploy/base/app.yaml
  - repos/shoreside/crew-roster/deploy/base/edge.yaml
  - repos/shoreside/crew-roster/deploy/overlays/prod/kustomization.yaml
  - repos/shoreside/crew-roster/deploy/overlays/stage/kustomization.yaml
  - repos/shoreside/crew-roster/src/main/kotlin/Main.kt
  - repos/shoreside/docs/on-call.md
  - repos/api-contracts/openapi/crew-roster.yaml
  - repos/handbook/design-notes/12-rosters-are-private.md
  - repos/handbook/registry/services.toml
  - repos/handbook/registry/squads.toml
---
# Crew roster

`crew-roster` plans who works on which ship and checks the plan against the rest rules. It holds names, telephone numbers and sick leave, so treat its data as private.

| | |
|---|---|
| Owner | Bosun, `#bosun` |
| Code | `shoreside/crew-roster` (Kotlin) |
| Version | 6.4.2 |
| Port | 10370 |
| Inside the cluster | `http://crew-roster.shoreside:10370` |
| Through the proxy | `crew-roster.tolvanes.example` |
| Production | 2 replicas, 448 MiB each |

## Calling it

| Request | Purpose | Success |
|---|---|---|
| `POST /v1/duty-rosters` | Add a duty roster | 201 |
| `GET /v1/duty-rosters/{rosterWeek}` | Show the roster for a week | 200 |

## Limits and timeouts

- 180 requests per minute per client address, the lowest allowance on the platform.
- Bodies up to 8 MiB, the largest on the platform, because the office uploads a whole season at once.
- Time limit: 20 s in production, 55 s in staging, set by `ROSTER_CHECK_TIMEOUT_SECONDS`. Expiry gives 503 with `ERR_ROSTER_CHECK_TIMEOUT`.

## Dependencies

It calls [timetable-api](timetable-api.md) and does **not** retry: the planner is at the screen and can press the button again. No service calls it, and [checkin-api](checkin-api.md) is explicitly forbidden to.

## When it is in trouble

1. **`ERR_ROSTER_CHECK_TIMEOUT`**: check timetable-api first.
2. **A roster is refused for no visible reason**: usually someone on it has an expired sea certificate. The office ashore keeps the list.
3. **`ERR_ROSTER_REST_TOO_SHORT`**: a sailor would have too little rest before a sailing. The check is doing its job, so no restart.

## Good to know

Colleagues can swap duties until the evening before. After that the captain decides, on paper.
