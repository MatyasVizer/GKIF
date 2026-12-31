---
title: Configuration
origin: derived
derived_from:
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
  - repos/gatehouse/infra/bin/app.ts
  - repos/guestside/pulumi/index.ts
  - repos/guestside/pulumi/web-program.ts
  - repos/snowfield/salt/pillar/top.sls
  - repos/ropeway/flake.nix
---

# Configuration

## Where settings live

| Services | Production and staging values | Fixed settings |
|---|---|---|
| bowline, sheetbend, carrick | `ropeway/nix/environments/{production,staging}.nix` | `ropeway/nix/modules/*.nix` |
| prusik, klemheist, clovehitch | `snowfield/salt/pillar/<env>/<service>.sls` (targets `snow-prod-*`, `snow-stg-*`) | same files |
| munter, bachmann, turkshead | `gatehouse/infra/config/{production,staging}.ts` | `gatehouse/infra/lib/*-stack.ts` |
| zeppelin, constrictor, sheepshank | `guestside/pulumi/Pulumi.<env>.yaml` | same files |

The CDK app picks its environment from the `environment` context value and **defaults to staging**. Every key of a Pulumi service block is passed to the container as an environment variable.

## Keys by service

| Service | Keys |
|---|---|
| bowline | `LISTEN_PORT=6310`, `RESEND_LIMIT=0`, `CARRICK_URL`, `LIFT_STOP_CUTOFF` |
| sheetbend | `LISTEN_PORT=6320`, `BOWLINE_URL`, `WIND_SAMPLE_CUTOFF` |
| carrick | `LISTEN_PORT=6330`, `RESEND_LIMIT=3`, `MAX_MESSAGE_BYTES=7340032`, `BOWLINE_URL`, `MUNTER_URL`, `CABIN_FIX_CUTOFF` |
| prusik | `listenPort`, `instances`, `memoryLimit`, `resendLimit`, `gunStartCutoff`, `logLevel`, `upstreams` |
| klemheist | `listenPort`, `instances`, `memoryLimit`, `hazardEntryCutoff`, `logLevel`, `maxMessageBytes`, `upstreams` |
| clovehitch | `listenPort`, `instances`, `memoryLimit`, `resendLimit`, `groomPlanCutoff`, `logLevel`, `upstreams` |
| munter | `gateScanCutoff`, `RESEND_LIMIT=2`, `BACHMANN_URL` |
| bachmann | `passSaleCutoff`, `RESEND_LIMIT=4`, `SHEEPSHANK_URL` |
| turkshead | `takingsCloseCutoff`, `RESEND_LIMIT=6`, `BACHMANN_URL`, `CONSTRICTOR_URL` |
| zeppelin | `port`, `instances`, `memoryMiB`, `VISIT_PAGE_CUTOFF`, `resendLimit`, `upstreams` |
| constrictor | `port`, `instances`, `memoryMiB`, `rental-booking-cutoff`, `upstreams` |
| sheepshank | `port`, `instances`, `memoryMiB`, `MESSAGE_SEND_CUTOFF` |

The gatehouse tasks use 512 CPU units. The snow pillar logs at `info` in production and `debug` in staging.

## Watch out: staging upstream addresses

Snow and guest services point at `*.staging.stavelund.internal` in staging. The lift-station modules and gatehouse stacks have their upstream URLs written once, as `*.stavelund.internal`, with no staging override in these files. Check how those names resolve before assuming staging stays inside staging.
