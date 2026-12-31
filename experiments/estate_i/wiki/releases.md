---
title: Releases
origin: derived
derived_from:
  - repos/fieldguide/how-we-work/releasing.md
  - repos/fieldguide/reference/who-answers-where.md
  - repos/guestside/zeppelin/pubspec.yaml
  - repos/gatehouse/model/munter.smithy
  - repos/gatehouse/model/bachmann.smithy
  - repos/fieldguide/rules/season.md
---

# Releases

## Rules

1. Release nothing on a Saturday or during the school holidays.
2. Raise the build number in the program's own project file **before** making the tag.
3. A [bowline](services/bowline.md) release needs a person standing in a station, because the logbook has to show who watched. Lift logbooks are kept 430 days and the supervisory authority may ask for any page.

## Builds listed as running

| Service | Build | Service | Build |
|---|---|---|---|
| bowline | 12.7.3 | munter | 5.12.4 |
| sheetbend | 1.14.7 | bachmann | 9.4.7 |
| carrick | 4.9.6 | turkshead | 1.6.13 |
| prusik | 7.3.5 | zeppelin | 11.2.8 |
| klemheist | 2.17.1 | constrictor | 3.21.0 |
| clovehitch | 0.8.9 | sheepshank | 2.13.6 |

These are from the reference table (checked 2026-09-07); confirm against the project file before relying on them. The munter and bachmann API models also carry their build numbers, so update those too if they are meant to match.

The sources describe no pipeline or rollback procedure.
