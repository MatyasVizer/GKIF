---
title: Service dependencies
origin: derived
derived_from:
  - repos/studio-manual/docs/picture/from-microphone-to-ear.md
  - repos/studio-manual/docs/picture/calls-we-do-not-make.md
  - repos/studio-manual/docs/minutes/2025-09-11.md
  - repos/studio-manual/docs/minutes/2026-01-22.md
  - repos/studio-manual/docs/on-call/foxtrot.md
  - repos/studio-manual/docs/on-call/kilo.md
  - repos/signal-infra/cluster/calls.tf
  - repos/airchain/deploy/units/chinook.container
  - repos/airchain/deploy/units/khamsin.container
  - repos/commercial/pampero/config/default.json5
  - repos/editorial/ostro/src/ostro/settings/base.py
---

# Service dependencies

## Who calls whom

| Service | Calls | Is called by |
|---|---|---|
| [chinook](services/chinook.md) | sirocco, bora | pampero |
| [bora](services/bora.md) | none | chinook, ostro |
| [khamsin](services/khamsin.md) | sirocco | none |
| [sirocco](services/sirocco.md) | tramontana | chinook, khamsin, ostro, levanter, solano |
| [tramontana](services/tramontana.md) | none | sirocco, pampero |
| [ostro](services/ostro.md) | bora, sirocco | harmattan, solano |
| [harmattan](services/harmattan.md) | ostro | none |
| [levanter](services/levanter.md) | sirocco | none |
| [pampero](services/pampero.md) | chinook, tramontana | none |
| [solano](services/solano.md) | sirocco, ostro, zephyr | none (the app uses it) |
| [zephyr](services/zephyr.md) | none | solano |

## What an outage reaches

Bora, tramontana and zephyr are at the end of every chain, so trouble there spreads furthest up.

| Down | Directly affected | Further up |
|---|---|---|
| tramontana | sirocco, pampero | chinook, khamsin, ostro, levanter, solano, harmattan |
| sirocco | chinook, khamsin, ostro, levanter, solano | harmattan, pampero |
| bora | chinook, ostro | pampero, harmattan, solano |
| zephyr | solano | none |
| ostro | harmattan, solano | none |
| chinook | pampero | none |

"Affected" does not always mean broken. Studios have the day's schedule on disk and carry on without sirocco, and the app plays without accounts when zephyr is down.

When several services log errors, start with the one furthest down the chain.

## Calls we do not make

| Forbidden | Reason |
|---|---|
| khamsin to chinook | A computer does not interrupt a presenter. An editor walks to the studio with urgent news. |
| harmattan to bora | Transcripts come from finished episodes. Using the live stream kept a mount open day and night. |
| solano to tramontana | The music licence does not cover the app. Decided 11 September 2025. |
| levanter to zephyr | Listeners were promised that advertisers never learn who they are. Decided 22 January 2026, with no exceptions. |

To change one of these, bring it to the monthly meeting.

## Adding a call

Inside the cluster a call is dropped unless it is listed in `signal-infra/cluster/calls.tf`. If a new call fails there without a trace in the callee's log, check that file first.

The list does not show everything. Calls from the rack room (chinook and khamsin to sirocco) come in by another way, and calls from the cluster to the rack room (ostro to bora, pampero to chinook) are not listed either.

The addresses of called services are part of the caller's [configuration](configuration.md).
