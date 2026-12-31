---
title: Configuration
origin: derived
derived_from:
  - repos/airchain/README.md
  - repos/airchain/deploy/install.sh
  - repos/airchain/deploy/machines.toml
  - repos/airchain/deploy/units/chinook.container
  - repos/airchain/deploy/units/chinook.container.d/production.conf
  - repos/airchain/deploy/units/chinook.container.d/staging.conf
  - repos/airchain/deploy/units/bora.container
  - repos/airchain/deploy/units/bora.container.d/production.conf
  - repos/airchain/deploy/units/bora.container.d/staging.conf
  - repos/airchain/deploy/units/khamsin.container
  - repos/airchain/deploy/units/khamsin.container.d/production.conf
  - repos/airchain/deploy/units/khamsin.container.d/staging.conf
  - repos/editorial/sirocco/README.md
  - repos/editorial/sirocco/src/sirocco/settings/base.py
  - repos/editorial/tramontana/README.md
  - repos/editorial/ostro/README.md
  - repos/editorial/ostro/src/ostro/settings/base.py
  - repos/editorial/harmattan/README.md
  - repos/editorial/harmattan/src/harmattan/settings/base.py
  - repos/commercial/README.md
  - repos/commercial/levanter/config/default.json5
  - repos/commercial/levanter/config/production.json5
  - repos/commercial/levanter/config/staging.json5
  - repos/commercial/pampero/config/default.json5
  - repos/commercial/pampero/config/production.json5
  - repos/listeners/solano/README.md
  - repos/listeners/solano/src/main/resources/application.yaml
  - repos/listeners/solano/src/main/resources/application-production.yaml
  - repos/listeners/solano/src/main/resources/application-staging.yaml
  - repos/listeners/zephyr/README.md
  - repos/listeners/zephyr/src/main/resources/application.yaml
  - repos/listeners/zephyr/src/main/resources/application-production.yaml
  - repos/listeners/zephyr/src/main/resources/application-staging.yaml
  - repos/signal-infra/README.md
  - repos/signal-infra/cluster/main.tf
---

# Configuration

Every service follows the same idea: one file with what all stages share, and one small file per stage. The max wait is always in the stage file.

## Where to look

| Services | Shared | Per stage | Stage chosen by |
|---|---|---|---|
| chinook, bora, khamsin | `airchain/deploy/units/<service>.container` | `<service>.container.d/production.conf`, `staging.conf` | `make install STAGE=...` |
| sirocco, tramontana, ostro, harmattan | `settings/base.py` | `settings/production.py`, `staging.py` | `STAGE` environment variable |
| levanter, pampero | `config/default.json5` | `config/production.json5`, `staging.json5` | `NODE_ENV` when run with `npm start` |
| solano, zephyr | `application.yaml` | `application-production.yaml`, `application-staging.yaml` | `./gradlew run` uses staging |

Pampero has no staging file, because it runs in production only. In the cluster, Terraform sets `STAGE` for every container.

## Max wait settings

| Service | Setting | Production | Staging |
|---|---|---|---|
| [chinook](services/chinook.md) | `CUE_START_MAX_WAIT` | `450ms` | `1300ms` |
| [bora](services/bora.md) | `MOUNT_OPEN_MAX_WAIT` | `5s` | `13s` |
| [khamsin](services/khamsin.md) | `WIRE_FETCH_MAX_WAIT` | `70s` | `160s` |
| [sirocco](services/sirocco.md) | `PROGRAMME_SAVE_MAX_WAIT` | 14 s | 37 s |
| [tramontana](services/tramontana.md) | `RECORDING_LOAD_MAX_WAIT` | 7 s | 21 s |
| [ostro](services/ostro.md) | `EPISODE_PUBLISH_MAX_WAIT` | 240 s | 600 s |
| [harmattan](services/harmattan.md) | `TRANSCRIPT_RUN_MAX_WAIT` | 900 s | 1500 s |
| [levanter](services/levanter.md) | `bookingConfirmMaxWait` | `19000` | `50000` |
| [pampero](services/pampero.md) | `royaltyRunMaxWait` | `1800000` | none |
| [zephyr](services/zephyr.md) | `signInMaxWait` | `1100ms` | `3200ms` |
| [solano](services/solano.md) | `screenLoadMaxWait` | `8s` | `25s` |

Mind the units. Levanter and pampero take plain milliseconds; the Python services use `timedelta(seconds=...)`; the Go and Kotlin services take a number with its unit.

## Other settings

| Setting | Where | Value |
|---|---|---|
| `MAX_RETRIES` | chinook, khamsin (unit file) | 0, 6 |
| `MAX_RETRIES` | sirocco, ostro, harmattan (`base.py`) | 2, 3, 1 |
| `maxRetries` | levanter, solano | 4, 3 |
| `maxBodyBytes` | zephyr | 4194304 |
| `SIROCCO_ADDRESS`, `BORA_ADDRESS` | chinook; khamsin has only the first | addresses of called services |
| `PROGRAMS` or `programs` | Python, TypeScript and Kotlin services that call others | addresses of called services |
| `LOG_LEVEL`, `logLevel` | rack-room services, levanter, pampero | `info` in production, `debug` in staging |

## Memory, copies and releases

These are not in the service's own settings, except in the rack room:

- **Cluster:** `signal-infra/cluster/production.tfvars` and `staging.tfvars` hold release, port, memory and copies.
- **Rack room:** the unit file holds release and memory (`MemoryMax`), and `airchain/deploy/machines.toml` holds the number of machines.
- **Rate limits and outside body sizes:** `signal-infra/edge/haproxy.cfg`.

To roll out a changed setting, see [releases](releases.md). The meaning of the numbers is under [limits and timeouts](limits-and-timeouts.md).
