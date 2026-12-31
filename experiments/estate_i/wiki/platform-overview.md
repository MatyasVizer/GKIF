---
title: Platform overview
origin: derived
derived_from:
  - repos/fieldguide/design-notes/001-two-cutoffs.md
  - repos/gatehouse/README.md
  - repos/ropeway/README.md
  - repos/snowfield/README.md
  - repos/guestside/README.md
  - repos/hillhosts/README.md
  - repos/whoswho/README.md
  - repos/fieldguide/README.md
  - repos/fieldguide/reference/who-answers-where.md
  - repos/ropeway/flake.nix
  - repos/gatehouse/infra/bin/app.ts
  - repos/guestside/pulumi/Pulumi.yaml
  - repos/guestside/pulumi/index.ts
  - repos/guestside/pulumi/web-program.ts
  - repos/guestside/pulumi/Pulumi.production.yaml
  - repos/snowfield/salt/pillar/top.sls
  - repos/hillhosts/envoy/edge.yaml
  - repos/fieldguide/how-we-work/new-people.md
---

# Platform overview

Stavelund Mountain Lifts runs twelve services.

| Area (repository) | Services | Owner | Deployed with |
|---|---|---|---|
| Lift stations (`ropeway`) | [bowline](services/bowline.md), [sheetbend](services/sheetbend.md), [carrick](services/carrick.md) | grp-lyra | NixOS (nixos-24.11, x86_64), systemd on station hosts |
| Snow and slopes (`snowfield`) | [prusik](services/prusik.md), [klemheist](services/klemheist.md), [clovehitch](services/clovehitch.md) | grp-cygnus | Salt pillar |
| Passes, gates, takings (`gatehouse`) | [munter](services/munter.md), [bachmann](services/bachmann.md), [turkshead](services/turkshead.md) | grp-perseus | AWS CDK, Fargate |
| App, hire, messages (`guestside`) | [zeppelin](services/zeppelin.md), [constrictor](services/constrictor.md), [sheepshank](services/sheepshank.md) | grp-draco | Pulumi, Fargate (eu-central-1) |

Three more repositories hold shared material: `hillhosts` (edge proxy and allowed-call lists), `whoswho` (service catalogue and paging seed) and `fieldguide` (shared documents).

## Network

- Internal names are `<service>.stavelund.internal:<port>`. Ports run 63xx (lifts), 64xx (snow), 65xx (gates), 66xx (guests).
- The Envoy edge listens on 8443 as `<service>.stavelund.example`, for seven services only: bowline, prusik, munter, bachmann, zeppelin, constrictor, sheepshank.

## Environments

Production and staging. Staging is a copy with no lift attached, on small machines, with longer cut-offs.

## Where to look next

[On-call](on-call.md) · [FAQ](faq.md) · [Limits and timeouts](limits-and-timeouts.md) · [API reference](api-reference.md) · [Configuration](configuration.md) · [Ownership](ownership-and-contacts.md) · [Dependencies](service-dependencies.md) · [Releases](releases.md) · [Incidents](lessons-from-incidents.md)
