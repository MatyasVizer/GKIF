---
title: bowline, the lift supervisor
origin: derived
derived_from:
  - repos/ropeway/src/bowline/README.md
  - repos/ropeway/docs/bowline-at-the-station.md
  - repos/ropeway/http/bowline.http
  - repos/ropeway/nix/modules/bowline.nix
  - repos/ropeway/nix/environments/production.nix
  - repos/ropeway/nix/environments/staging.nix
  - repos/hillhosts/envoy/edge.yaml
  - repos/hillhosts/consul/allowed-calls.json
  - repos/hillhosts/consul/denied-calls.json
  - repos/fieldguide/duty/lyra.md
  - repos/fieldguide/design-notes/004-stopping-lifts.md
  - repos/fieldguide/design-notes/007-gates-in-doubt.md
  - repos/fieldguide/how-we-work/releasing.md
  - repos/whoswho/components/bowline/opslevel.yml
  - repos/whoswho/seed/duty_owners.sql
  - repos/fieldguide/map/who-calls-whom.md
---

# bowline, the lift supervisor

Watches the drive of every lift and passes stop and start orders from the control room to the stations.

| | |
|---|---|
| Also called | lift supervisor |
| Owner | grp-lyra ([contacts](../ownership-and-contacts.md)) |
| Repository | stavelund/ropeway |
| Build | 12.7.3 |
| Port | 6310 |

## How to call it

Inside the network: `bowline.stavelund.internal:6310`.

Through the edge proxy: `bowline.stavelund.example`, port 8443.

| Call | Purpose |
|---|---|
| `POST /v1/stop-orders` | add a stop order |
| `GET /v1/stop-orders/{order_id}` | read it |
| `DELETE /v1/stop-orders/{order_id}` | withdraw it |

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Cut-off | 800 ms | 2500 ms |
| Instances | 2 | 1 |

- Memory ceiling per instance: 704 MiB.
- Cut-off setting: `LIFT_STOP_CUTOFF`, in `ropeway/nix/environments/`.
- Largest message: 6 MiB.
- Edge rate limit: 90 requests per minute for each API key.
- Retries of a failed call: **none**. A stop order arriving twice could release a brake that was applied by hand in between.

## Dependencies

- Calls: [carrick](carrick.md)
- Called by: [sheetbend](sheetbend.md), [carrick](carrick.md)
- **Must not** be called by: [zeppelin](zeppelin.md)

## When it is in trouble

`bw:stop-unconfirmed` means the work was abandoned at the cut-off.

**Ring the station on the fixed line** and ask what the operator sees. The operator decides, not the screen.

`bw:station-silent` is a different matter: the program refusing or warning on purpose, not a crash. Read the rest of the line.

## Worth knowing

- The red mushroom button in a station works without this program, which only learns of the stop afterwards.
- It must not call [sheepshank](sheepshank.md): a stop order must not wait on a telephone company.
- A release needs a person standing in a station, see [releases](../releases.md).

See also: [on-call cheat sheet](../on-call.md), [limits and timeouts](../limits-and-timeouts.md), [dependencies](../service-dependencies.md).
