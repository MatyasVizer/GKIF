---
title: API reference
origin: derived
derived_from:
  - repos/api-contracts/README.md
  - repos/api-contracts/openapi/berth-planner.yaml
  - repos/api-contracts/openapi/booking-site.yaml
  - repos/api-contracts/openapi/crew-roster.yaml
  - repos/api-contracts/openapi/fare-api.yaml
  - repos/api-contracts/openapi/notice-sender.yaml
  - repos/api-contracts/openapi/reservation-api.yaml
  - repos/api-contracts/openapi/timetable-api.yaml
  - repos/quay-systems/checkin-api/swagger.json
  - repos/quay-systems/lane-allocator/swagger.json
  - repos/sailing-platform/position-listener/README.md
  - repos/quay-systems/weighbridge-reader/src/main.rs
---
# API reference

## Endpoints

| Service | Request | Purpose | Success |
|---|---|---|---|
| [timetable-api](services/timetable-api.md) | `POST /v3/sailings` | Add a sailing | 201 |
| | `GET /v3/sailings/{sailingCode}` | Show a sailing | 200 |
| | `DELETE /v3/sailings/{sailingCode}` | Give up a sailing | 204 |
| [berth-planner](services/berth-planner.md) | `POST /v1/berth-plans` | Add a berth plan | 201 |
| | `GET /v1/berth-plans/{planId}` | Show a berth plan | 200 |
| [reservation-api](services/reservation-api.md) | `POST /v4/reservations` | Add a reservation | 201 |
| | `GET /v4/reservations/{bookingRef}` | Show a reservation | 200 |
| | `POST /v4/reservations/{bookingRef}/cancellation` | Give up a reservation | 204 |
| [fare-api](services/fare-api.md) | `POST /v2/fare-quotes` | Add a fare quote | 201 |
| | `GET /v2/fare-quotes/{quoteRef}` | Show a fare quote | 200 |
| [booking-site](services/booking-site.md) | `POST /v1/trip-baskets` | Add a trip basket | 201 |
| | `GET /v1/trip-baskets/{basketId}` | Show a trip basket | 200 |
| | `DELETE /v1/trip-baskets/{basketId}` | Give up a trip basket | 204 |
| [checkin-api](services/checkin-api.md) | `POST /v5/boarding-passes` | Add a boarding pass | 201 |
| | `GET /v5/boarding-passes/{passNo}` | Show a boarding pass | 200 |
| [lane-allocator](services/lane-allocator.md) | `POST /v2/lane-assignments` | Add a lane assignment | 201 |
| | `GET /v2/lane-assignments/{vehicleId}` | Show a lane assignment | 200 |
| [crew-roster](services/crew-roster.md) | `POST /v1/duty-rosters` | Add a duty roster | 201 |
| | `GET /v1/duty-rosters/{rosterWeek}` | Show a week's roster | 200 |
| [notice-sender](services/notice-sender.md) | `POST /v2/passenger-notices` | Add a passenger notice | 201 |
| | `GET /v2/passenger-notices/{noticeId}` | Show a passenger notice | 200 |

[position-listener](services/position-listener.md) and [weighbridge-reader](services/weighbridge-reader.md) offer only `GET /healthz`.

## Base addresses

| Service | Address in the contract |
|---|---|
| timetable-api | `http://timetable-api.sailing-platform:10110` |
| berth-planner | `http://berth-planner.sailing-platform:10125` |
| reservation-api | `http://reservation-api.booking:10240` |
| fare-api | `http://fare-api.booking:10255` |
| booking-site | `http://booking-site.booking-site:3420` |
| crew-roster | `http://crew-roster.shoreside:10370` |
| notice-sender | `http://notice-sender.shoreside:10385` |
| checkin-api | `http://checkin-api.quay.tolvanes.example:15410` |
| lane-allocator | `http://lane-allocator.quay.tolvanes.example:15425` |

The first seven are cluster addresses and only resolve inside the cluster.

## Conventions

- **Bodies** ashore are JSON. In the contracts, each resource has `id`, `remark` and `changedAt` (a date and time). The quay descriptions do not specify a body.
- **Running out of time** gives 503. Ashore, the service's timeout code is in the field `code`. All the codes are in the [on-call cheat sheet](on-call-cheat-sheet.md).
- **Versions in the path** belong to each service. They differ between services and are not the release version.

## Where the contracts live

Services ashore have an OpenAPI 3.1 file in `api-contracts/openapi/`. Change the contract first, then the program. The quay programs predate that repository; each keeps a Swagger 2.0 `swagger.json` next to its code, copied from what the program itself prints.

Check [who may call whom](service-dependencies.md) before adding a call, and [limits and timeouts](limits-and-timeouts.md) before adding load.
