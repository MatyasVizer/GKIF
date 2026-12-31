---
title: clovehitch, the groomer planner
origin: derived
derived_from:
  - repos/snowfield/clovehitch/README.md
  - repos/snowfield/clovehitch/night-notes.md
  - repos/snowfield/salt/pillar/production/clovehitch.sls
  - repos/snowfield/salt/pillar/staging/clovehitch.sls
  - repos/hillhosts/envoy/edge.yaml
  - repos/hillhosts/consul/allowed-calls.json
  - repos/hillhosts/consul/denied-calls.json
  - repos/fieldguide/duty/cygnus.md
  - repos/whoswho/components/clovehitch/opslevel.yml
  - repos/whoswho/seed/duty_owners.sql
  - repos/fieldguide/map/who-calls-whom.md
---

# clovehitch, the groomer planner

Works out each afternoon which piste basher grooms which slope during the night.

| | |
|---|---|
| Also called | groomer planner |
| Owner | grp-cygnus ([contacts](../ownership-and-contacts.md)) |
| Repository | stavelund/snowfield |
| Build | 0.8.9 |
| Port | 6430 |

## How to call it

Inside the network: `clovehitch.stavelund.internal:6430`.

It has no route on the edge proxy.

The sources describe no API of its own.

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Cut-off | 420 s | 780 s |
| Instances | 1 | 1 |

- Memory ceiling per instance: 3584 MiB.
- Cut-off setting: `groomPlanCutoff`, in the Salt pillar.
- Largest message: not stated.
- Edge rate limit: none configured (not on the edge).
- Retries of a failed call: up to 2.

## Dependencies

- Calls: [prusik](prusik.md), [klemheist](klemheist.md)
- Called by: nothing

## When it is in trouble

`cl:plan-unfinished` means the work was abandoned at the cut-off.

Give the drivers yesterday's sheet. It is pinned in the workshop and is nearly always good enough.

`cl:slope-closed` is a different matter: the program saying no on purpose. It is usually right.

## Worth knowing

- Drivers often swap slopes among themselves. The plan is advice, the radio is the truth.

See also: [on-call cheat sheet](../on-call.md), [limits and timeouts](../limits-and-timeouts.md), [dependencies](../service-dependencies.md).
