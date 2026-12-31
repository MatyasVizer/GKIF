---
title: Ownership and contacts
origin: derived
derived_from:
  - repos/handbook/people/squads.md
  - repos/handbook/registry/squads.toml
  - repos/handbook/registry/services.toml
  - repos/handbook/README.md
  - repos/handbook/operations/severe-outages.md
  - repos/handbook/architecture/how-the-services-fit.md
  - repos/booking-site/README.md
  - repos/booking/docs/on-call.md
  - repos/quay-systems/docs/on-call.md
  - repos/sailing-platform/docs/on-call.md
  - repos/shoreside/docs/on-call.md
---
# Ownership and contacts

## Squads

Each squad has five to eight people.

| Squad | Looks after | Services | Chat | Mail |
|---|---|---|---|---|
| Wheelhouse | Ships, sailings and moorings | [timetable-api](services/timetable-api.md), [berth-planner](services/berth-planner.md), [position-listener](services/position-listener.md) | `#wheelhouse` | wheelhouse@tolvanes.example |
| Purser | Reservations and prices | [reservation-api](services/reservation-api.md), [fare-api](services/fare-api.md) | `#purser` | purser@tolvanes.example |
| Promenade | What passengers see and read | [booking-site](services/booking-site.md), [notice-sender](services/notice-sender.md) | `#promenade` | promenade@tolvanes.example |
| Quayside | Gates, lanes and scales | [checkin-api](services/checkin-api.md), [lane-allocator](services/lane-allocator.md), [weighbridge-reader](services/weighbridge-reader.md) | `#quayside` | quayside@tolvanes.example |
| Bosun | Crews and working hours | [crew-roster](services/crew-roster.md) | `#bosun` | bosun@tolvanes.example |

A repository does not always have one owner. `shoreside` is shared: `crew-roster` is Bosun's and `notice-sender` is Promenade's.

## People outside the squads

| Who | When you need them |
|---|---|
| Harbour office | Every severe outage. Telephone them; they have no chat |
| Harbour master | No berth plan comes out because of a leftover "broken ramp" mark |
| Lighthouse caretaker | The whole fleet is silent; has the key to the aerial |
| Terminal caretaker | Weights never settle; clears gravel from under the scale |
| The council | Islander prices are zero or wrong |
| Office ashore | Expired sea certificates, and texts on the website |

The sources give no telephone numbers for these contacts or for the squads. Find out where your squad keeps them before your first shift.

## Decisions across squads

To propose a call that is currently forbidden, bring it to the Tuesday round. The list is in [service dependencies](service-dependencies.md).

## Where ownership is recorded

The handbook holds it twice: `people/squads.md` for people, and `registry/` for programs. The chat robot and the alarm system read `registry/services.toml`, so when a service changes hands, update both and keep the TOML valid.
