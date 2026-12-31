---
title: prusik, the snow gun controller
origin: derived
derived_from:
  - repos/snowfield/prusik/README.md
  - repos/snowfield/prusik/night-notes.md
  - repos/snowfield/prusik/prusik.wadl
  - repos/snowfield/salt/pillar/production/prusik.sls
  - repos/snowfield/salt/pillar/staging/prusik.sls
  - repos/hillhosts/envoy/edge.yaml
  - repos/hillhosts/consul/allowed-calls.json
  - repos/hillhosts/consul/denied-calls.json
  - repos/fieldguide/duty/cygnus.md
  - repos/fieldguide/postmortems/empty-pond.md
  - repos/whoswho/components/prusik/opslevel.yml
  - repos/whoswho/seed/duty_owners.sql
  - repos/fieldguide/map/who-calls-whom.md
---

# prusik, the snow gun controller

Opens and closes the snow guns and lances according to wet-bulb temperature and the water in the pond.

| | |
|---|---|
| Also called | snow gun controller |
| Owner | grp-cygnus ([contacts](../ownership-and-contacts.md)) |
| Repository | stavelund/snowfield |
| Build | 7.3.5 |
| Port | 6410 |

## How to call it

Inside the network: `prusik.stavelund.internal:6410`.

Through the edge proxy: `prusik.stavelund.example`, port 8443.

| Call | Purpose |
|---|---|
| `POST /v3/gun-runs` | add a gun run |
| `GET /v3/gun-runs/{run_id}` | read it |

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Cut-off | 45 s | 110 s |
| Instances | 2 | 1 |

- Memory ceiling per instance: 1152 MiB.
- Cut-off setting: `gunStartCutoff`, in the Salt pillar.
- Largest message: 9 MiB.
- Edge rate limit: 360 requests per minute for each API key.
- Retries of a failed call: up to 7.

## Dependencies

- Calls: [sheepshank](sheepshank.md)
- Called by: [clovehitch](clovehitch.md), [zeppelin](zeppelin.md)
- **Must not** be called by: [munter](munter.md)

## When it is in trouble

`pr:valve-not-open` means the work was abandoned at the cut-off.

**Shut the water at the hydrant first.** A lance spraying water instead of snow makes ice, and ice stays till May.

`pr:pond-low` is a different matter: the program saying no on purpose. It is usually right. In the [9 January case](../lessons-from-incidents.md) the sensor was right: a valve to the village supply had been left open.

## Worth knowing

- A gun that has stood all summer often needs two starts ("waking up").
- The night crew look at the pond before the first run.

See also: [on-call cheat sheet](../on-call.md), [limits and timeouts](../limits-and-timeouts.md), [dependencies](../service-dependencies.md).
