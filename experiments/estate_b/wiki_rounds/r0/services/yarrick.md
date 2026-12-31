---
title: yarrick (visit planner)
origin: derived
derived_from:
  - repos/field-work/services/yarrick/README.md
  - repos/field-work/services/yarrick/doc/when-it-breaks.md
  - repos/field-work/services/yarrick/doc/api.yaml
  - repos/field-work/services/yarrick/cmd/yarrick/main.go
  - repos/field-work/services/yarrick/manifests/production.yaml
  - repos/field-work/services/yarrick/manifests/staging.yaml
  - repos/platform/handbook/who-calls-whom.md
  - repos/platform/handbook/who-does-what.md
---

# yarrick: visit planner

yarrick decides which fitter goes to which address, and in what order. It plans the next day during the evening and makes small repairs while the day is under way.

| | |
|---|---|
| Owner | crew-thimble |
| Port | 9310 |
| Release | 2.9.3 |
| Time limit (`VISIT_PLAN_DEADLINE`) | 18s production, 55s staging |
| Retries | up to 3 |
| Largest body | 5 MiB |
| Rate limit | 480 requests a minute |
| Copies | 2 production, 1 staging |
| Memory limit | 1152Mi per copy |

## Calling it

| Method and path | Purpose | Success |
|---|---|---|
| `POST /api/v2/field-visits` | Request a visit | 201 |
| `GET /api/v2/field-visits/{visit_id}` | Look one up | 200 |
| `DELETE /api/v2/field-visits/{visit_id}` | Call one off | 204 |

A 503 means the time limit was exceeded (YAR-E81).

## Dependencies

- Calls: [fenwright](fenwright.md).
- Called by: [dunmere](dunmere.md).
- **Must never call [corvane](corvane.md).** See [forbidden calls](../service-dependencies.md#forbidden-calls).

## When it is in trouble

| Sign | Meaning | Action |
|---|---|---|
| YAR-E81 | A day's plan was not finished in time; the line says how many visits are open | Look for what was slow, including fenwright |
| YAR-E88 | Someone tried to move a visit already announced to the member | Only a person may move it; the planner never does |
| Plan with long drives | Map data is missing, so straight lines are used, and they cross the river | Restore the map data |
| Plan looks foolish | Often announced visits that are fixed in place | Not a fault |
| Fewer than 2 copies, or a restart | Probably the 1152Mi memory limit, which looks like a crash | Count the copies and check memory |

If you are stuck, wake crew-thimble.

See also: [on-call cheat sheet](../on-call-cheat-sheet.md), [limits and timeouts](../limits-and-timeouts.md).
