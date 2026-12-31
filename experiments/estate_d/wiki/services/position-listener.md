---
title: Position listener
origin: derived
derived_from:
  - repos/sailing-platform/position-listener/README.md
  - repos/sailing-platform/position-listener/deploy/base/app.yaml
  - repos/sailing-platform/position-listener/deploy/overlays/prod/kustomization.yaml
  - repos/sailing-platform/position-listener/src/main/kotlin/Main.kt
  - repos/sailing-platform/docs/on-call.md
  - repos/handbook/operations/environments.md
  - repos/handbook/registry/services.toml
  - repos/handbook/registry/squads.toml
---
# Position listener

`position-listener` picks up the ships' radio beacons and estimates when each ship will arrive. It is a background worker, not an API.

| | |
|---|---|
| Owner | Wheelhouse, `#wheelhouse` |
| Code | `sailing-platform/position-listener` (Kotlin) |
| Version | 0.31.2 |
| Port | 10138, health check only (`GET /healthz`) |
| Production | 2 replicas, 416 MiB each |
| Staging | Not installed |

## Calling it

You cannot: there is no interface, and therefore no request or body limit at the proxy.

## Timeouts

The limit is 90 s in production, set by `POSITION_FEED_TIMEOUT_SECONDS`. When a ship has not been heard for that long, the log says `ERR_POSITION_FEED_SILENT`, with the ship and where it was last seen.

## Dependencies

It calls [berth-planner](berth-planner.md) and [timetable-api](timetable-api.md), with up to 4 retries and a growing pause. No service calls it.

## When it is in trouble

| What you see | What it means | What to do |
|---|---|---|
| Ship vanishes between the two northern islands | No reception there | Nothing; it comes back |
| One ship silent elsewhere | Its beacon is switched off | Nothing to fix in the software |
| Whole fleet silent | The aerial on the headland has lost power | Contact the lighthouse caretaker, who has the key |
| `ERR_POSITION_ON_LAND` | A ship reported a position on land; the report was refused | Leave the program running |

If none of these fits, check the two services it calls before the listener itself.

## Good to know

- Without a staging installation, new versions go straight to the canary step; see [releases](../releases.md).
- Ship positions are deleted after 90 days.
