---
title: Ownership and contacts
origin: derived
derived_from:
  - repos/signal-infra/rota/services.tf
  - repos/signal-infra/README.md
  - repos/studio-manual/docs/on-call/first-ten-minutes.md
  - repos/studio-manual/docs/on-call/foxtrot.md
  - repos/studio-manual/docs/on-call/tango.md
  - repos/studio-manual/docs/on-call/romeo.md
  - repos/studio-manual/docs/on-call/sierra.md
  - repos/studio-manual/docs/on-call/kilo.md
  - repos/studio-manual/docs/picture/calls-we-do-not-make.md
  - repos/studio-manual/docs/lists/programs.md
---

# Ownership and contacts

## Teams

| Team | In PagerDuty | Looks after | Services |
|---|---|---|---|
| Foxtrot | `foxtrot` | studio to transmitter, and the schedule | [chinook](services/chinook.md), [bora](services/bora.md), [sirocco](services/sirocco.md) |
| Tango | `tango` | music and royalties | [tramontana](services/tramontana.md), [pampero](services/pampero.md) |
| Romeo | `romeo` | news, podcasts and transcripts | [khamsin](services/khamsin.md), [ostro](services/ostro.md), [harmattan](services/harmattan.md) |
| Sierra | `sierra` | airtime for sale | [levanter](services/levanter.md) |
| Kilo | `kilo` | listeners, accounts and the app | [zephyr](services/zephyr.md), [solano](services/solano.md) |

Repositories do not follow team lines. Three catch people out:

- khamsin is in `airchain` but belongs to Romeo;
- sirocco and tramontana are in `editorial` but belong to Foxtrot and Tango;
- pampero is in `commercial` but belongs to Tango.

## Reaching someone

- **On call:** each team has a rota from Monday noon to Monday noon. PagerDuty has one service per program and calls the owning team. The assignment is in `signal-infra/rota/services.tf`.
- **During an incident:** post in the studio channel.
- **When you are stuck, whichever team you are in:** the duty engineer of the transmitter company.
- **To change one of the forbidden calls:** bring it to the monthly meeting. See [service dependencies](service-dependencies.md).

The sources contain no phone numbers, email addresses or names, and they do not say which team owns `signal-infra` or `studio-manual`.

What to do for each error code is on the [on-call cheat sheet](on-call-cheat-sheet.md).
