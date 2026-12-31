---
title: Platform overview
origin: derived
derived_from:
  - repos/handbook/README.md
  - repos/handbook/architecture/how-the-services-fit.md
  - repos/handbook/architecture/limits-at-the-edge.md
  - repos/handbook/operations/environments.md
  - repos/handbook/people/squads.md
  - repos/handbook/registry/services.toml
  - repos/api-contracts/README.md
  - repos/booking/README.md
  - repos/booking-site/README.md
  - repos/quay-systems/README.md
  - repos/sailing-platform/README.md
  - repos/shoreside/README.md
---
# Platform overview

Tolvanes Island Ferries runs eleven services. They follow the life of a crossing: a departure goes into the timetable, someone reserves a place on it, and at the terminal a car is sent to a lane. Calls run the opposite way, with later steps asking earlier ones.

## The services

| Service | What it does | Squad | Repository |
|---|---|---|---|
| [timetable-api](services/timetable-api.md) | Departures and delays | Wheelhouse | `sailing-platform` |
| [berth-planner](services/berth-planner.md) | Which ship moors where | Wheelhouse | `sailing-platform` |
| [position-listener](services/position-listener.md) | Ship beacons and arrival times | Wheelhouse | `sailing-platform` |
| [reservation-api](services/reservation-api.md) | Places on each departure | Purser | `booking` |
| [fare-api](services/fare-api.md) | Prices | Purser | `booking` |
| [booking-site](services/booking-site.md) | Public website | Promenade | `booking-site` |
| [notice-sender](services/notice-sender.md) | Texts and mails to passengers | Promenade | `shoreside` |
| [checkin-api](services/checkin-api.md) | Gates and boarding passes | Quayside | `quay-systems` |
| [lane-allocator](services/lane-allocator.md) | Lanes for vehicles | Quayside | `quay-systems` |
| [weighbridge-reader](services/weighbridge-reader.md) | Lorry scales | Quayside | `quay-systems` |
| [crew-roster](services/crew-roster.md) | Crew planning and rest rules | Bosun | `shoreside` |

Nine are APIs. `position-listener` and `weighbridge-reader` are workers that expose only a health check.

## Two places to run

**Ashore**, eight services run in Kubernetes. Seven are written in Kotlin and the website in PHP. Traefik stands in front.

**At the quay**, three Rust programs run as systemd units on computers in the terminal cabins. Ansible installs them, and nginx stands in front of the two that have an API.

In both places the proxy enforces request and body limits; the programs do not count requests. See [limits and timeouts](limits-and-timeouts.md).

## Environments

**Production** serves passengers. Access is requested in chat and expires after 4 hours; nobody has it permanently.

**Staging** is a small cluster plus one test cabin without a gate. Passengers there are invented, ships are real. It is slow and has longer time limits, so passing there proves nothing about speed. The two workers are not installed there.

## The seven repositories

| Repository | Contents |
|---|---|
| `handbook` | People, architecture, operations, incident reviews and the machine-read registry |
| `api-contracts` | OpenAPI contracts for the services ashore |
| `sailing-platform` | Timetable, berths, positions |
| `booking` | Reservations and fares |
| `booking-site` | The website |
| `quay-systems` | Everything in the cabins, including its own API descriptions |
| `shoreside` | Crew roster and passenger notices |

## Where to go next

- Something is broken: [on-call cheat sheet](on-call-cheat-sheet.md)
- Calling a service: [API reference](api-reference.md) and [service dependencies](service-dependencies.md)
- Changing a setting: [configuration](configuration.md)
- Shipping a version: [releases](releases.md)
- Finding a person: [ownership and contacts](ownership-and-contacts.md)
- Background: [lessons from incidents](lessons-from-incidents.md) and the [FAQ](faq.md)
