---
title: Service dependencies
origin: derived
derived_from:
  - repos/fieldguide/map/who-calls-whom.md
  - repos/fieldguide/map/calls.d2
  - repos/hillhosts/consul/allowed-calls.json
  - repos/hillhosts/consul/denied-calls.json
  - repos/ropeway/nix/modules/bowline.nix
  - repos/ropeway/nix/modules/sheetbend.nix
  - repos/ropeway/nix/modules/carrick.nix
  - repos/gatehouse/infra/lib/munter-stack.ts
  - repos/gatehouse/infra/lib/bachmann-stack.ts
  - repos/gatehouse/infra/lib/turkshead-stack.ts
  - repos/guestside/pulumi/Pulumi.production.yaml
  - repos/guestside/pulumi/Pulumi.staging.yaml
  - repos/snowfield/salt/pillar/production/prusik.sls
  - repos/snowfield/salt/pillar/staging/prusik.sls
  - repos/snowfield/salt/pillar/production/klemheist.sls
  - repos/snowfield/salt/pillar/staging/klemheist.sls
  - repos/snowfield/salt/pillar/production/clovehitch.sls
  - repos/snowfield/salt/pillar/staging/clovehitch.sls
  - repos/fieldguide/design-notes/004-stopping-lifts.md
  - repos/fieldguide/design-notes/007-gates-in-doubt.md
---

# Service dependencies

```mermaid
graph LR
  bowline --> carrick
  carrick --> bowline
  carrick --> munter
  sheetbend --> bowline
  munter --> bachmann
  bachmann --> sheepshank
  turkshead --> bachmann
  turkshead --> constrictor
  constrictor --> bachmann
  constrictor --> sheepshank
  zeppelin --> bachmann
  zeppelin --> carrick
  zeppelin --> prusik
  clovehitch --> prusik
  clovehitch --> klemheist
  prusik --> sheepshank
  klemheist --> sheepshank
```

| Service | Calls | Called by |
|---|---|---|
| [bowline](services/bowline.md) | carrick | sheetbend, carrick |
| [sheetbend](services/sheetbend.md) | bowline | - |
| [carrick](services/carrick.md) | bowline, munter | bowline, zeppelin |
| [prusik](services/prusik.md) | sheepshank | clovehitch, zeppelin |
| [klemheist](services/klemheist.md) | sheepshank | clovehitch |
| [clovehitch](services/clovehitch.md) | prusik, klemheist | - |
| [munter](services/munter.md) | bachmann | carrick |
| [bachmann](services/bachmann.md) | sheepshank | munter, turkshead, zeppelin, constrictor |
| [turkshead](services/turkshead.md) | bachmann, constrictor | - |
| [zeppelin](services/zeppelin.md) | bachmann, carrick, prusik | - |
| [constrictor](services/constrictor.md) | bachmann, sheepshank | turkshead |
| [sheepshank](services/sheepshank.md) | - | prusik, klemheist, bachmann, constrictor |

The map, the Consul allow list and the configured upstream URLs agree.

## Forbidden calls

| Caller | Must not call | Reason, where given |
|---|---|---|
| zeppelin | bowline | The visitors' app must never move or stop a lift |
| zeppelin | klemheist | Same rule for the patrol's record |
| bowline | sheepshank | A stop order must not wait on a telephone company |
| munter | prusik | not given |
| sheetbend | bachmann | not given |

Note that zeppelin does call carrick, which calls bowline. The sources do not discuss that indirect path.
