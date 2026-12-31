---
title: sheetbend, the wind watcher
origin: derived
derived_from:
  - repos/ropeway/src/sheetbend/README.md
  - repos/ropeway/docs/sheetbend-at-the-station.md
  - repos/ropeway/nix/modules/sheetbend.nix
  - repos/ropeway/nix/environments/production.nix
  - repos/ropeway/nix/environments/staging.nix
  - repos/hillhosts/envoy/edge.yaml
  - repos/hillhosts/consul/allowed-calls.json
  - repos/hillhosts/consul/denied-calls.json
  - repos/fieldguide/duty/lyra.md
  - repos/fieldguide/postmortems/fog-at-the-col.md
  - repos/fieldguide/rules/season.md
  - repos/whoswho/components/sheetbend/opslevel.yml
  - repos/whoswho/seed/duty_owners.sql
  - repos/fieldguide/map/who-calls-whom.md
---

# sheetbend, the wind watcher

Reads the anemometers on the towers and asks for a lift to be slowed when gusts get strong.

| | |
|---|---|
| Also called | wind watcher |
| Owner | grp-lyra ([contacts](../ownership-and-contacts.md)) |
| Repository | stavelund/ropeway |
| Build | 1.14.7 |
| Port | 6320 |

## How to call it

Inside the network: `sheetbend.stavelund.internal:6320`.

It has no route on the edge proxy.

The sources describe no API of its own.

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Cut-off | 4 s | 9 s |
| Instances | 3 | 1 |

- Memory ceiling per instance: 320 MiB.
- Cut-off setting: `WIND_SAMPLE_CUTOFF`, in `ropeway/nix/environments/`.
- Largest message: not stated.
- Edge rate limit: none configured (not on the edge).
- Retries of a failed call: none configured and none documented.

## Dependencies

- Calls: [bowline](bowline.md)
- Called by: nothing

## When it is in trouble

`sb:mast-mute` means the work was abandoned at the cut-off.

Ask the nearest operator to look at the flags and the chairs, and send somebody to knock the ice off the mast.

`sb:gust-implausible` is a different matter: the program refusing or warning on purpose, not a crash. Read the rest of the line.

## Worth knowing

- **A calm reading may be false.** The mast at the col ices over in fog and reports a perfect calm. Since the [2 February incident](../lessons-from-incidents.md) a reading that does not change for ten minutes is treated as suspect.
- After a stop for wind a lift stays still until there has been a calm period of 17 minutes.
- It must not call [bachmann](bachmann.md).

See also: [on-call cheat sheet](../on-call.md), [limits and timeouts](../limits-and-timeouts.md), [dependencies](../service-dependencies.md).
