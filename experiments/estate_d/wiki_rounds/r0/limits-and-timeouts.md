---
title: Limits and timeouts
origin: derived
derived_from:
  - repos/handbook/architecture/limits-at-the-edge.md
  - repos/handbook/architecture/how-the-services-fit.md
  - repos/handbook/operations/environments.md
  - repos/handbook/reviews/2026-07-02-the-foggy-thursday.md
  - repos/quay-systems/nginx/checkin-api.conf
  - repos/quay-systems/nginx/lane-allocator.conf
  - repos/sailing-platform/timetable-api/README.md
  - repos/sailing-platform/berth-planner/README.md
  - repos/sailing-platform/position-listener/README.md
  - repos/booking/reservation-api/README.md
  - repos/booking-site/README.md
  - repos/quay-systems/checkin-api/README.md
  - repos/quay-systems/lane-allocator/README.md
  - repos/quay-systems/weighbridge-reader/README.md
  - repos/shoreside/crew-roster/README.md
  - repos/shoreside/notice-sender/README.md
---
# Limits and timeouts

## Request and body limits

The proxy enforces these, not the program: Traefik ashore, nginx in the terminals. Requests are counted per client address.

| Service | Requests per minute | Largest body |
|---|---|---|
| [timetable-api](services/timetable-api.md) | 4800 | 2 MiB |
| [berth-planner](services/berth-planner.md) | 260 | 4 MiB |
| [reservation-api](services/reservation-api.md) | 1900 | 3 MiB |
| [fare-api](services/fare-api.md) | 5400 | 1 MiB |
| [booking-site](services/booking-site.md) | 3100 | 5 MiB |
| [checkin-api](services/checkin-api.md) | 900 | 2 MiB |
| [lane-allocator](services/lane-allocator.md) | 320 | 6 MiB |
| [crew-roster](services/crew-roster.md) | 180 | 8 MiB |
| [notice-sender](services/notice-sender.md) | 700 | 1 MiB |

`position-listener` and `weighbridge-reader` have no API and no limits here.

**What a refused caller sees.** Behind Traefik, too many requests give 429 and an oversized body gives 413. The two nginx configurations allow a burst of 20 and do not set a status for rejected requests, so nginx's default of 503 applies. At the quay, a 503 without an error code may therefore be the rate limit and not a timeout.

**Before lowering a limit**, remember that many passengers on a mobile network share one address.

## Time limits and retries

When a time limit runs out, the work is dropped and the service logs its timeout code.

| Service | Production | Staging | Retries when it calls others |
|---|---|---|---|
| timetable-api | 3 s | 9 s | 2 |
| berth-planner | 40 s | 100 s | calls nobody |
| position-listener | 90 s | not installed | 4 |
| reservation-api | 12 s | 30 s | 3 |
| fare-api | 800 ms | 2200 ms | calls nobody |
| booking-site | 9 s | 20 s | 1, immediately |
| checkin-api | 6 s | 16 s | 5 |
| lane-allocator | 25 s | 60 s | 2 |
| weighbridge-reader | 35 s | not installed | 6 |
| crew-roster | 20 s | 55 s | none |
| notice-sender | 10 s | 24 s | 4 |

All retries except the website's wait longer after each attempt. The setting names are in [configuration](configuration.md).

## Callers that give up before the service they call

In these pairs the caller's production limit is shorter. A slow answer can be abandoned while the service behind is still working on it.

| Caller | Limit | Called service | Limit |
|---|---|---|---|
| timetable-api | 3 s | berth-planner | 40 s |
| booking-site | 9 s | reservation-api | 12 s |
| checkin-api | 6 s | reservation-api | 12 s |
| checkin-api | 6 s | lane-allocator | 25 s |
| notice-sender | 10 s | reservation-api | 12 s |

The first pair caused the outage of 2 July 2026; see [lessons from incidents](lessons-from-incidents.md). Check this table before you change a time limit.
