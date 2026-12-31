---
title: Platform overview
origin: derived
derived_from:
  - repos/studio-manual/docs/intro.md
  - repos/studio-manual/docs/lists/programs.md
  - repos/studio-manual/docs/picture/from-microphone-to-ear.md
  - repos/airchain/README.md
  - repos/airchain/deploy/machines.toml
  - repos/signal-infra/README.md
  - repos/signal-infra/cluster/production.tfvars
  - repos/signal-infra/edge/haproxy.cfg
  - repos/signal-infra/rota/services.tf
  - repos/commercial/README.md
---

# Platform overview

Calderwick Regional Radio has five stations and three studios. Eleven services, all named after winds, plan what goes on air, play it, stream it, turn it into podcasts and get it paid for.

## The services

| Service | Role | Team | Port | Where | Production copies |
|---|---|---|---|---|---|
| [chinook](services/chinook.md) | playout desk | Foxtrot | 21110 | rack room | 4 |
| [bora](services/bora.md) | stream origin | Foxtrot | 21120 | rack room | 6 |
| [khamsin](services/khamsin.md) | wire reader | Romeo | 21130 | rack room | 2 |
| [sirocco](services/sirocco.md) | programme schedule | Foxtrot | 22210 | cluster | 3 |
| [tramontana](services/tramontana.md) | music library | Tango | 22220 | cluster | 5 |
| [ostro](services/ostro.md) | podcast press | Romeo | 22230 | cluster | 2 |
| [harmattan](services/harmattan.md) | transcriber | Romeo | 22240 | cluster | 3 |
| [levanter](services/levanter.md) | airtime sales | Sierra | 23310 | cluster | 2 |
| [pampero](services/pampero.md) | royalty clerk | Tango | 23320 | cluster | 2 |
| [solano](services/solano.md) | app backend | Kilo | 24410 | cluster | 7 |
| [zephyr](services/zephyr.md) | listener accounts | Kilo | 24420 | cluster | 4 |

Staging has one copy of each, except pampero, which runs in production only.

## Where things run

**Rack room.** Chinook, bora and khamsin run as containers under systemd on machines a few metres from the studios. A broken cable to the data centre must not take us off the air.

**Cluster.** The other eight run on Kubernetes in the data centre. Calls between them must be on an allow list; see [service dependencies](service-dependencies.md).

**Edge.** The app, the studios and partners come in through HAProxy, each with its own key in `X-Radio-Key`. Seven services are reachable that way. Zephyr is closed to the outside, and khamsin, harmattan and pampero take no requests at all.

Inside the network every service is at `<name>.calderwick.lan:<port>`.

## How a programme travels

1. An hour is planned in sirocco, which looks up music in tramontana.
2. When it is due, chinook starts each item, using sirocco and bora. Khamsin supplies the news.
3. Bora streams it to listeners, many of whom use the app served by solano.
4. Afterwards ostro cuts the broadcast into podcast episodes and harmattan transcribes them.
5. Levanter sells the advertising breaks, and pampero reports the songs played so that composers are paid.

## Repositories

| Repository | Contents |
|---|---|
| `airchain` | chinook, bora, khamsin (Go) and their deployment |
| `editorial` | sirocco, tramontana, ostro, harmattan (Python) |
| `commercial` | levanter, pampero (TypeScript) |
| `listeners` | solano, zephyr (Kotlin) |
| `signal-infra` | cluster, edge and PagerDuty rota |
| `studio-manual` | runbooks, lists, minutes and incident reports |

## Find your way

- Something is broken: [on-call cheat sheet](on-call-cheat-sheet.md)
- A number: [limits and timeouts](limits-and-timeouts.md)
- An endpoint: [API reference](api-reference.md)
- A setting: [configuration](configuration.md)
- A person: [ownership and contacts](ownership-and-contacts.md)
- Shipping a change: [releases](releases.md)
- Why a rule exists: [lessons from incidents](lessons-from-incidents.md)
- Anything else: [FAQ](faq.md)

New here? Read this page, then ask to sit in on a live show.
