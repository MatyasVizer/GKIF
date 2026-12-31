---
title: Khamsin
origin: derived
derived_from:
  - repos/airchain/docs/khamsin.md
  - repos/airchain/cmd/khamsin/main.go
  - repos/airchain/internal/khamsin/faults.go
  - repos/airchain/deploy/machines.toml
  - repos/airchain/deploy/units/khamsin.container
  - repos/airchain/deploy/units/khamsin.container.d/production.conf
  - repos/airchain/deploy/units/khamsin.container.d/staging.conf
  - repos/studio-manual/docs/on-call/romeo.md
  - repos/studio-manual/docs/picture/calls-we-do-not-make.md
---

# Khamsin, the wire reader

Khamsin fetches reports from the news agencies and sorts them for the bulletins. It works in a loop, pausing a minute between rounds.

| | |
|---|---|
| Owner | Romeo |
| Release | 0.19.4 |
| Repository | `airchain` (Go) |
| Runs in | rack room, 2 machines in production, 1 in staging |
| Port | 21130 (liveness only) |
| Memory limit | 384 MiB per unit |

Khamsin is the one rack-room service that does not belong to Foxtrot.

## Calling it

You cannot. It has no interface; the port only lets systemd see that the program is alive, and every path answers 404.

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Max wait (`WIRE_FETCH_MAX_WAIT`) | 70 s | 160 s |

After a failed call it makes up to 6 retries (`MAX_RETRIES`), the most of any service. The max wait applies to each attempt separately.

## Dependencies

- Calls [sirocco](sirocco.md), and fetches from the agencies outside.
- No other service calls it.
- It must not call [chinook](chinook.md). If news is urgent, an editor walks to the studio.

## When it is in trouble

**`WIR1304`: an agency sent nothing within the max wait.** Check the agencies' status pages first, since the cause is nearly always on their side. The newsroom has a login for each agency's website and can work from there meanwhile.

**`WIR1319`: a report has no time stamp.** This is a refusal. Pass it to whoever sent the report.

**An old headline appears twice.** One agency sends corrections as new reports under the original headline. The newsroom knows and goes by the time stamp.
