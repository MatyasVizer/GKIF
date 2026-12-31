---
title: Pricing service (varnholt-pricing)
origin: derived
derived_from:
  - repos/order-core/services/varnholt-pricing/README.md
  - repos/order-core/services/varnholt-pricing/docs/runbook.md
  - repos/order-core/services/varnholt-pricing/openapi.json
  - repos/order-core/services/varnholt-pricing/deploy/docker-compose.production.yml
  - repos/order-core/services/varnholt-pricing/deploy/docker-compose.staging.yml
  - repos/order-core/CODEOWNERS
  - repos/order-core/services/varnholt-pricing/src/handler.ts
  - repos/platform-docs/service-directory.md
---

# Pricing service (varnholt-pricing)

Varnholt Pricing turns a list of articles and a destination into a price. Tariffs, surcharges and merchant discounts all live here.

| Item | Value |
|---|---|
| Owner | [team-osier](../ownership.md) |
| Version | 5.0.2 |
| Port | 7422 |
| Request timeout | 3 s in production, 7 s in staging |
| Rate limit | 3200 requests per minute |
| Largest request body | 3 MiB |
| Retries | none |
| Replicas | 4 in production, 1 in staging |
| Memory limit | 640 MiB per replica |

## Calling it

Base address: `http://varnholt-pricing:7422`

- `POST /v5/quotes` creates or replaces a record
- `GET /v5/quotes/{quoteId}` reads one record

Over the rate limit you get a 429; if the service runs out of time you get a 504 (`VRN-6120`). See the [API reference](../api-reference.md).

Quotes are immutable. A tariff change produces a new quote, so an old quote number always returns the price shown at the time.

## Dependencies

It calls [pellin-catalog](pellin-catalog.md) for article data and is called by [brindle-orders](brindle-orders.md). The gateway must not call it.

It does not retry. A late quote is worthless, so the caller asks for a new one.

## When it is in trouble

**`VRN-6120`: a quote was dropped because article data did not arrive in time.** Check pellin-catalog first, then whether `VRN_QUOTE_DEADLINE_MS` still has the value above, then whether anything was deployed in the last hour.

**Prices are wrong.** The cause is nearly always a tariff table loaded for the wrong region. Compare the tariff stamp on the quote with the one on the admin page before reading code.

**`VRN-6188`: no tariff for this zone on this date.** This is a refusal, not a fault.

More: [on-call cheat sheet](../on-call.md), [error codes](../error-codes.md), [configuration](../configuration.md), [limits and timeouts](../limits-and-timeouts.md).
