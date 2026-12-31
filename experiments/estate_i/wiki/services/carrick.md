---
title: carrick, the cabin tracker
origin: derived
derived_from:
  - repos/ropeway/src/carrick/README.md
  - repos/ropeway/docs/carrick-at-the-station.md
  - repos/ropeway/http/carrick.http
  - repos/ropeway/nix/modules/carrick.nix
  - repos/ropeway/nix/environments/production.nix
  - repos/ropeway/nix/environments/staging.nix
  - repos/hillhosts/envoy/edge.yaml
  - repos/hillhosts/consul/allowed-calls.json
  - repos/hillhosts/consul/denied-calls.json
  - repos/fieldguide/duty/lyra.md
  - repos/whoswho/components/carrick/opslevel.yml
  - repos/whoswho/seed/duty_owners.sql
  - repos/fieldguide/map/who-calls-whom.md
---

# carrick, the cabin tracker

Knows where each cabin and numbered chair is on its loop, from the readers on the towers.

| | |
|---|---|
| Also called | cabin tracker |
| Owner | grp-lyra ([contacts](../ownership-and-contacts.md)) |
| Repository | stavelund/ropeway |
| Build | 4.9.6 |
| Port | 6330 |

## How to call it

Inside the network: `carrick.stavelund.internal:6330`.

It has no route on the edge proxy.

| Call | Purpose |
|---|---|
| `POST /v2/cabin-fixes` | add a cabin fix |
| `GET /v2/cabins/{cabin_id}` | look up a cabin |

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Cut-off | 6 s | 16 s |
| Instances | 4 | 1 |

- Memory ceiling per instance: 960 MiB.
- Cut-off setting: `CABIN_FIX_CUTOFF`, in `ropeway/nix/environments/`.
- Largest message: 7 MiB (`MAX_MESSAGE_BYTES=7340032`).
- Edge rate limit: none configured (not on the edge).
- Retries of a failed call: up to 3.

## Dependencies

- Calls: [bowline](bowline.md), [munter](munter.md)
- Called by: [bowline](bowline.md), [zeppelin](zeppelin.md)

## When it is in trouble

`ca:fix-overdue` means the work was abandoned at the cut-off.

Count cabins by eye at the lower station. A reader that has lost power leaves a gap that moves with nothing.

`ca:tag-unknown` is a different matter: the program refusing or warning on purpose, not a crash. Read the rest of the line.

## Worth knowing

- There is no cabin 13. The fleet goes from 12 to 14 and the program has a special rule for it.
- carrick and [bowline](bowline.md) call each other.

See also: [on-call cheat sheet](../on-call.md), [limits and timeouts](../limits-and-timeouts.md), [dependencies](../service-dependencies.md).
