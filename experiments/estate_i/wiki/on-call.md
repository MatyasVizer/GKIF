---
title: On-call cheat sheet
origin: derived
derived_from:
  - repos/gatehouse/services/munter/RUNBOOK.md
  - repos/gatehouse/services/bachmann/RUNBOOK.md
  - repos/gatehouse/services/turkshead/RUNBOOK.md
  - repos/ropeway/docs/bowline-at-the-station.md
  - repos/ropeway/docs/sheetbend-at-the-station.md
  - repos/ropeway/docs/carrick-at-the-station.md
  - repos/snowfield/prusik/night-notes.md
  - repos/snowfield/klemheist/night-notes.md
  - repos/snowfield/clovehitch/night-notes.md
  - repos/guestside/zeppelin/on-call.md
  - repos/guestside/constrictor/on-call.md
  - repos/guestside/sheepshank/on-call.md
  - repos/whoswho/seed/duty_owners.sql
  - repos/fieldguide/rules/season.md
---

# On-call cheat sheet

## Rules that come first

- Answer a radio call from a station within **40 seconds**.
- Lift stopped with people on it: begin evacuation **no later than 25 minutes**, unless the drive will clearly start again.
- After a wind stop the lift stays still until **17 minutes** of calm.

## Cut-off lines: what to do first

| Log line | Service | Owner | First step |
|---|---|---|---|
| `bw:stop-unconfirmed` | [bowline](services/bowline.md) | lyra | Ring the station on the fixed line; the operator decides |
| `sb:mast-mute` | [sheetbend](services/sheetbend.md) | lyra | Operator checks flags and chairs; get ice off the mast |
| `ca:fix-overdue` | [carrick](services/carrick.md) | lyra | Count cabins by eye at the lower station |
| `pr:valve-not-open` | [prusik](services/prusik.md) | cygnus | Shut the water at the hydrant first |
| `kl:note-not-stored` | [klemheist](services/klemheist.md) | cygnus | Patrol use paper pads, copy in later with the time written |
| `cl:plan-unfinished` | [clovehitch](services/clovehitch.md) | cygnus | Give drivers yesterday's sheet (workshop) |
| `mu:turnstile-undecided` | [munter](services/munter.md) | perseus | Switch the slow gate to free passage |
| `ba:sale-unsettled` | [bachmann](services/bachmann.md) | perseus | Check card printer; sell paper vouchers |
| `tu:books-open` | [turkshead](services/turkshead.md) | perseus | Wait for morning; run one till at a time |
| `ze:page-incomplete` | [zeppelin](services/zeppelin.md) | draco | Switch app to the plain board |
| `co:fitting-not-saved` | [constrictor](services/constrictor.md) | draco | Paper fitting cards; never guess a binding setting |
| `sh:carrier-slow` | [sheepshank](services/sheepshank.md) | draco | Warnings on the valley boards and radio; receipts wait |

## Lines that are refusals, not timeouts

| Log line | Service |
|---|---|
| `bw:station-silent` | bowline |
| `sb:gust-implausible` | sheetbend |
| `ca:tag-unknown` | carrick |
| `pr:pond-low` | prusik |
| `kl:shot-without-clearance` | klemheist |
| `cl:slope-closed` | clovehitch |
| `mu:card-twice` | munter |
| `ba:card-spoiled` | bachmann |
| `tu:till-differs` | turkshead |
| `ze:plan-past` | zeppelin |
| `co:stock-gone` | constrictor |
| `sh:number-refused` | sheepshank |

Read the rest of the line: it says what was refused or why.

Snow services: write in the Cygnus channel rather than ringing one person at night.
