---
title: Reservation API
origin: derived
derived_from:
  - repos/booking/reservation-api/README.md
  - repos/booking/reservation-api/deploy/base/app.yaml
  - repos/booking/reservation-api/deploy/base/edge.yaml
  - repos/booking/reservation-api/deploy/overlays/prod/kustomization.yaml
  - repos/booking/reservation-api/deploy/overlays/stage/kustomization.yaml
  - repos/booking/reservation-api/src/main/kotlin/Main.kt
  - repos/booking/docs/on-call.md
  - repos/api-contracts/openapi/reservation-api.yaml
  - repos/handbook/design-notes/03-one-place-asks-for-prices.md
  - repos/handbook/design-notes/07-weights-stay-on-the-quay.md
  - repos/handbook/registry/services.toml
  - repos/handbook/registry/squads.toml
---
# Reservation API

`reservation-api` tracks the places for passengers and vehicles on each departure and prevents a deck from being sold twice. It also fixes the price: whatever was quoted when the reservation was made is what the passenger pays.

| | |
|---|---|
| Owner | Purser, `#purser` |
| Code | `booking/reservation-api` (Kotlin) |
| Version | 8.2.1 |
| Port | 10240 |
| Inside the cluster | `http://reservation-api.booking:10240` |
| Through the proxy | `reservation-api.tolvanes.example` |
| Production | 6 replicas, 1536 MiB each |

## Calling it

| Request | Purpose | Success |
|---|---|---|
| `POST /v4/reservations` | Add a reservation | 201 |
| `GET /v4/reservations/{bookingRef}` | Show a reservation | 200 |
| `POST /v4/reservations/{bookingRef}/cancellation` | Give up a reservation | 204 |

Cancelling is a `POST` to a sub-path; there is no `DELETE`.

## Limits and timeouts

- 1900 requests per minute per client address.
- Bodies up to 3 MiB.
- Time limit: 12 s in production, 30 s in staging, set by `RESERVATION_HOLD_TIMEOUT_SECONDS`. On expiry the hold is released and the caller gets 503 with `ERR_RESERVATION_HOLD_TIMEOUT`.

## Dependencies

It calls [fare-api](fare-api.md) and [timetable-api](timetable-api.md), with up to 3 retries and a growing pause. It is called by [booking-site](booking-site.md), [checkin-api](checkin-api.md) and [notice-sender](notice-sender.md).

[weighbridge-reader](weighbridge-reader.md) may not call it. A weight holds only for the moment it was measured, and storing it with a reservation would make it look dependable for the next crossing.

## When it is in trouble

1. **`ERR_RESERVATION_HOLD_TIMEOUT`**: look at fare-api and timetable-api first.
2. **Holds piling up**: usually a coach party being imported. The import takes places one at a time and releases them all at the end. Let it finish, unless it is a Friday.
3. **`ERR_RESERVATION_DECK_FULL`**: the deck has no room for that vehicle. A valid answer, so no restart.

## Good to know

Islanders have their own quota, which is opened to everyone the evening before departure. A ship that is full at noon may therefore have places at night.
