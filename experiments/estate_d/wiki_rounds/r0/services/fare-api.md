---
title: Fare API
origin: derived
derived_from:
  - repos/booking/fare-api/README.md
  - repos/booking/fare-api/deploy/base/app.yaml
  - repos/booking/fare-api/deploy/base/edge.yaml
  - repos/booking/fare-api/deploy/overlays/prod/kustomization.yaml
  - repos/booking/fare-api/deploy/overlays/stage/kustomization.yaml
  - repos/booking/fare-api/src/main/kotlin/Main.kt
  - repos/booking/docs/on-call.md
  - repos/api-contracts/openapi/fare-api.yaml
  - repos/handbook/design-notes/03-one-place-asks-for-prices.md
  - repos/handbook/registry/services.toml
  - repos/handbook/registry/squads.toml
---
# Fare API

`fare-api` calculates the price of a crossing, including island discounts, season cards and the surcharge for tall vehicles.

| | |
|---|---|
| Owner | Purser, `#purser` |
| Code | `booking/fare-api` (Kotlin) |
| Version | 5.1.3 |
| Port | 10255 |
| Inside the cluster | `http://fare-api.booking:10255` |
| Through the proxy | `fare-api.tolvanes.example` |
| Production | 4 replicas, 576 MiB each |

## Calling it

| Request | Purpose | Success |
|---|---|---|
| `POST /v2/fare-quotes` | Add a fare quote | 201 |
| `GET /v2/fare-quotes/{quoteRef}` | Show a fare quote | 200 |

## Limits and timeouts

- 5400 requests per minute per client address, the highest allowance on the platform.
- Bodies up to 1 MiB.
- Time limit: 800 ms in production, 2200 ms in staging. The setting is `FARE_QUOTE_TIMEOUT_MS`, the only time limit we configure in **milliseconds**. Expiry gives 503 with `ERR_FARE_QUOTE_TIMEOUT`.

## Dependencies

It calls no other service of ours. [reservation-api](reservation-api.md) and [booking-site](booking-site.md) call it.

[checkin-api](checkin-api.md) may not. The gate once charged a lorry the current price instead of the lower one it had reserved at. The gate now reads the price from the reservation.

## When it is in trouble

1. **`ERR_FARE_QUOTE_TIMEOUT`**: look at the database, as there is no service behind this one.
2. **Prices of zero**: the council's spreadsheet arrived with an empty column. Restore last month's file and telephone the council.
3. **`ERR_FARE_CARD_EXPIRED`**: the season card has run out. A valid answer, so no restart.

## Good to know

Islander prices are set by the council and loaded from its spreadsheet. Do not round them.
