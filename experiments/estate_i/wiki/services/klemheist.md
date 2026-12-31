---
title: klemheist, the slope safety log
origin: derived
derived_from:
  - repos/snowfield/klemheist/README.md
  - repos/snowfield/klemheist/night-notes.md
  - repos/snowfield/klemheist/klemheist.wadl
  - repos/snowfield/salt/pillar/production/klemheist.sls
  - repos/snowfield/salt/pillar/staging/klemheist.sls
  - repos/hillhosts/envoy/edge.yaml
  - repos/hillhosts/consul/allowed-calls.json
  - repos/hillhosts/consul/denied-calls.json
  - repos/fieldguide/duty/cygnus.md
  - repos/fieldguide/design-notes/004-stopping-lifts.md
  - repos/whoswho/components/klemheist/opslevel.yml
  - repos/whoswho/seed/duty_owners.sql
  - repos/fieldguide/map/who-calls-whom.md
---

# klemheist, the slope safety log

Keeps the patrol's record of rockfall, avalanche control shots, closed runs and injuries on the hill.

| | |
|---|---|
| Also called | slope safety log |
| Owner | grp-cygnus ([contacts](../ownership-and-contacts.md)) |
| Repository | stavelund/snowfield |
| Build | 2.17.1 |
| Port | 6420 |

## How to call it

Inside the network: `klemheist.stavelund.internal:6420`.

It has no route on the edge proxy.

| Call | Purpose |
|---|---|
| `POST /v1/hazard-notes` | add a hazard note |
| `GET /v1/hazard-notes/{note_id}` | read it |

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Cut-off | 23 s | 55 s |
| Instances | 2 | 1 |

- Memory ceiling per instance: 1408 MiB.
- Cut-off setting: `hazardEntryCutoff`, in the Salt pillar.
- Largest message: 30 MiB (`maxMessageBytes: 31457280`).
- Edge rate limit: none configured (not on the edge).
- Retries of a failed call: none configured and none documented.

## Dependencies

- Calls: [sheepshank](sheepshank.md)
- Called by: [clovehitch](clovehitch.md)
- **Must not** be called by: [zeppelin](zeppelin.md)

## When it is in trouble

`kl:note-not-stored` means the work was abandoned at the cut-off.

The patrol write on their paper pads and copy the notes in later, with the time at which they were written.

`kl:shot-without-clearance` is a different matter: the program saying no on purpose. It is usually right.

## Worth knowing

- Entries are never changed. A wrong one gets a second entry saying it was wrong.

See also: [on-call cheat sheet](../on-call.md), [limits and timeouts](../limits-and-timeouts.md), [dependencies](../service-dependencies.md).
