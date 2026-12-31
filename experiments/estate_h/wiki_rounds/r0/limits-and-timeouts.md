---
title: Limits and timeouts
origin: derived
derived_from:
  - repos/studio-manual/docs/lists/waiting.md
  - repos/studio-manual/docs/lists/edge.md
  - repos/studio-manual/docs/lists/sizes.md
  - repos/signal-infra/edge/haproxy.cfg
  - repos/signal-infra/cluster/production.tfvars
  - repos/airchain/deploy/machines.toml
  - repos/airchain/deploy/units/chinook.container
  - repos/airchain/deploy/units/bora.container
  - repos/airchain/deploy/units/khamsin.container
  - repos/airchain/docs/chinook.md
  - repos/editorial/sirocco/src/sirocco/settings/base.py
  - repos/editorial/ostro/src/ostro/settings/base.py
  - repos/editorial/harmattan/src/harmattan/settings/base.py
  - repos/commercial/levanter/config/default.json5
  - repos/listeners/solano/src/main/resources/application.yaml
  - repos/listeners/zephyr/src/main/resources/application.yaml
  - repos/studio-manual/docs/on-call/first-ten-minutes.md
  - repos/studio-manual/docs/habits/releasing.md
  - repos/studio-manual/docs/habits/recordings.md
---

# Limits and timeouts

## Max wait and retries

Each service has one max wait. When it is over, the service gives up that piece of work and logs its code. Staging runs on old hardware and gets more time.

| Service | Production | Staging | Retries after a failed call | Code |
|---|---|---|---|---|
| [chinook](services/chinook.md) | 450 ms | 1300 ms | 0 | `CUE1108` |
| [bora](services/bora.md) | 5 s | 13 s | makes no calls | `MNT1207` |
| [khamsin](services/khamsin.md) | 70 s | 160 s | 6 | `WIR1304` |
| [sirocco](services/sirocco.md) | 14 s | 37 s | 2 | `PRG2106` |
| [tramontana](services/tramontana.md) | 7 s | 21 s | makes no calls | `REC2203` |
| [ostro](services/ostro.md) | 240 s | 600 s | 3 | `EPI2309` |
| [harmattan](services/harmattan.md) | 900 s | 1500 s | 1 | `TXT2402` |
| [levanter](services/levanter.md) | 19 s | 50 s | 4 | `AIR3105` |
| [pampero](services/pampero.md) | 1800 s | not run | not documented | `ROY3208` |
| [zephyr](services/zephyr.md) | 1100 ms | 3200 ms | makes no calls | `LSN4101` |
| [solano](services/solano.md) | 8 s | 25 s | 3 | `APP4207` |

Chinook has no retries on purpose: an item that starts late is worse than one that does not start.

A caller can give up before the service it calls does. Solano waits 8 s in production while ostro may work for 240 s, so a slow dependency can show up first as the caller's code.

The setting names are under [configuration](configuration.md).

## Request limits

Rates are per key and per minute, counted at the edge. The edge also checks body size.

| Service | Requests per minute | Largest body |
|---|---|---|
| chinook | 640 | 1 MiB |
| bora | 9,000 | 2 MiB |
| sirocco | 2,200 | 3 MiB |
| tramontana | 1,700 | 80 MiB |
| ostro | 480 | 250 MiB |
| levanter | 150 | 8 MiB |
| solano | 7,500 | 5 MiB |
| zephyr | not reachable from outside | 4 MiB, checked by zephyr itself |

Khamsin, harmattan and pampero take no requests.

| Edge answer | Meaning |
|---|---|
| 401 | no `X-Radio-Key` header |
| 413 | body too large |
| 429 | too many requests for this key |

None of these reach the service, so its log shows nothing.

HAProxy's own timeouts are 4 s to connect, 1 minute on the client side and 15 minutes on the server side. It accepts at most 40,000 connections.

## Memory and copies

| Service | Memory per copy | Copies in production |
|---|---|---|
| chinook | 768 MiB | 4 |
| bora | 3072 MiB | 6 |
| khamsin | 384 MiB | 2 |
| sirocco | 1024 MiB | 3 |
| tramontana | 2560 MiB | 5 |
| ostro | 1536 MiB | 2 |
| harmattan | 8192 MiB | 3 |
| levanter | 896 MiB | 2 |
| pampero | 5120 MiB | 2 |
| zephyr | 640 MiB | 4 |
| solano | 1280 MiB | 7 |

A service that exceeds its memory is ended and restarted. Twice in one day means its team should know.

## Other numbers worth knowing

- Silence alarm and emergency reel: after 20 seconds, see the [on-call cheat sheet](on-call-cheat-sheet.md).
- Change freeze before an outside broadcast: 30 hours, see [releases](releases.md).
- Broadcast recordings: kept 98 days, see the [FAQ](faq.md).
