---
title: Ownership and contacts
origin: derived
derived_from:
  - repos/whoswho/seed/duty_groups.sql
  - repos/whoswho/seed/duty_owners.sql
  - repos/whoswho/components/bowline/opslevel.yml
  - repos/whoswho/components/sheetbend/opslevel.yml
  - repos/whoswho/components/carrick/opslevel.yml
  - repos/whoswho/components/prusik/opslevel.yml
  - repos/whoswho/components/klemheist/opslevel.yml
  - repos/whoswho/components/clovehitch/opslevel.yml
  - repos/whoswho/components/munter/opslevel.yml
  - repos/whoswho/components/bachmann/opslevel.yml
  - repos/whoswho/components/turkshead/opslevel.yml
  - repos/whoswho/components/zeppelin/opslevel.yml
  - repos/whoswho/components/constrictor/opslevel.yml
  - repos/whoswho/components/sheepshank/opslevel.yml
  - repos/fieldguide/how-we-work/new-people.md
  - repos/fieldguide/rules/season.md
  - repos/snowfield/prusik/README.md
  - repos/snowfield/klemheist/README.md
  - repos/snowfield/clovehitch/README.md
  - repos/fieldguide/duty/auriga.md
---

# Ownership and contacts

| Group | Remit | Services | Repository |
|---|---|---|---|
| grp-lyra | Lifts, cabins and everything on a rope | [bowline](services/bowline.md), [sheetbend](services/sheetbend.md), [carrick](services/carrick.md) | stavelund/ropeway |
| grp-cygnus | Snow, grooming, slope state | [prusik](services/prusik.md), [klemheist](services/klemheist.md), [clovehitch](services/clovehitch.md) | stavelund/snowfield |
| grp-perseus | Passes, gates and their money | [munter](services/munter.md), [bachmann](services/bachmann.md), [turkshead](services/turkshead.md) | stavelund/gatehouse |
| grp-draco | Visitors' phones and the hire counter | [zeppelin](services/zeppelin.md), [constrictor](services/constrictor.md), [sheepshank](services/sheepshank.md) | stavelund/guestside |
| grp-auriga | Control room, radio and messages | none | - |

Note that sheepshank, the guest messenger, is Draco's, although Auriga's remit mentions messages.

## Reaching people

- The paging tool is loaded from `whoswho/seed/duty_owners.sql`, so a page for a service finds its group.
- Cygnus asks you to write in their channel rather than ring one person at night.
- Questions about gates: Perseus. About the app: Draco.
- Radio calls from stations: answer within 40 seconds.

The sources give no names, phone numbers or channel names.
