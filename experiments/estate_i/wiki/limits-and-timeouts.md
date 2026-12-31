---
title: Limits and timeouts
origin: derived
derived_from:
  - repos/fieldguide/reference/ceilings.md
  - repos/fieldguide/reference/cutoffs.md
  - repos/fieldguide/reference/who-answers-where.md
  - repos/ropeway/nix/environments/production.nix
  - repos/ropeway/nix/environments/staging.nix
  - repos/gatehouse/infra/config/production.ts
  - repos/gatehouse/infra/config/staging.ts
  - repos/guestside/pulumi/Pulumi.production.yaml
  - repos/guestside/pulumi/Pulumi.staging.yaml
  - repos/snowfield/salt/pillar/production/prusik.sls
  - repos/snowfield/salt/pillar/staging/prusik.sls
  - repos/snowfield/salt/pillar/production/klemheist.sls
  - repos/snowfield/salt/pillar/staging/klemheist.sls
  - repos/snowfield/salt/pillar/production/clovehitch.sls
  - repos/snowfield/salt/pillar/staging/clovehitch.sls
  - repos/ropeway/nix/modules/bowline.nix
  - repos/ropeway/nix/modules/sheetbend.nix
  - repos/ropeway/nix/modules/carrick.nix
  - repos/gatehouse/infra/lib/munter-stack.ts
  - repos/gatehouse/infra/lib/bachmann-stack.ts
  - repos/gatehouse/infra/lib/turkshead-stack.ts
  - repos/hillhosts/envoy/edge.yaml
  - repos/fieldguide/design-notes/001-two-cutoffs.md
---

# Limits and timeouts

Where documents and deployment files disagree, the deployment files win. The values below were compared with them.

Each service has **two** cut-offs. Say which one you mean.

## Cut-offs

| Service | Production | Staging | Setting |
|---|---|---|---|
| [bowline](services/bowline.md) | 800 ms | 2500 ms | `LIFT_STOP_CUTOFF` |
| [sheetbend](services/sheetbend.md) | 4 s | 9 s | `WIND_SAMPLE_CUTOFF` |
| [carrick](services/carrick.md) | 6 s | 16 s | `CABIN_FIX_CUTOFF` |
| [prusik](services/prusik.md) | 45 s | 110 s | `gunStartCutoff` |
| [klemheist](services/klemheist.md) | 23 s | 55 s | `hazardEntryCutoff` |
| [clovehitch](services/clovehitch.md) | 420 s | 780 s | `groomPlanCutoff` |
| [munter](services/munter.md) | 350 ms | 900 ms | `gateScanCutoff` |
| [bachmann](services/bachmann.md) | 12 s | 29 s | `passSaleCutoff` |
| [turkshead](services/turkshead.md) | 2400 s | not deployed | `takingsCloseCutoff` |
| [zeppelin](services/zeppelin.md) | 9 s | 27 s | `VISIT_PAGE_CUTOFF` |
| [constrictor](services/constrictor.md) | 18 s | 41 s | `rental-booking-cutoff` |
| [sheepshank](services/sheepshank.md) | 32 s | 65 s | `MESSAGE_SEND_CUTOFF` |

## Sizing and traffic (production)

| Service | Memory per instance | Instances | Largest message | Edge requests/min per key | Retries |
|---|---|---|---|---|---|
| bowline | 704 MiB | 2 | 6 MiB | 90 | 0 |
| sheetbend | 320 MiB | 3 | - | - | - |
| carrick | 960 MiB | 4 | 7 MiB | - | 3 |
| prusik | 1152 MiB | 2 | 9 MiB | 360 | 7 |
| klemheist | 1408 MiB | 2 | 30 MiB | - | - |
| clovehitch | 3584 MiB | 1 | - | - | 2 |
| munter | 448 MiB | 8 | 11 MiB | 5,400 | 2 |
| bachmann | 1664 MiB | 5 | 12 MiB | 840 | 4 |
| turkshead | 6144 MiB | 1 | - | - | 6 |
| zeppelin | 1216 MiB | 6 | 14 MiB | 4,800 | 5 |
| constrictor | 2304 MiB | 3 | 16 MiB | 270 | - |
| sheepshank | 576 MiB | 2 | 24 MiB | 1,950 | - |

A dash means no value was found. The gatehouse READMEs write "MB" for message sizes; the edge limits are in MiB (bytes of 1024 × 1024).

The edge also sets `per_connection_buffer_limit_bytes: 65536` on its listener. Staging runs one instance of each service it deploys.
