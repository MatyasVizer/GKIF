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
| Address | `http://varnholt-pricing:7422` |
| Write | `POST /v5/quotes` |
| Read | `GET /v5/quotes/{quoteId}` |
| Timeout | 3 s in production, 7 s in staging (`VRN_QUOTE_DEADLINE_MS`) |

Look up its [rate limit, body size, memory and replicas](../limits-and-timeouts.md#limits), its [version](../releases.md#current-versions) and its [error codes](../error-codes.md).

**Quotes never change.** A tariff change produces a new quote, so an old quote number always returns the price shown at the time.

## When it is in trouble

**Prices are wrong.** The cause is nearly always a tariff table loaded for the wrong region. Compare the tariff stamp on the quote with the one on the admin page before reading code.

**`VRN-6120`: a quote was dropped because article data did not arrive in time.** Check pellin-catalog first, then whether the timeout setting still has the value above, then whether anything was deployed in the last hour.

**`VRN-6188`: no tariff for this zone on this date.** This is a refusal, not a fault.

## Dependencies

It calls [pellin-catalog](pellin-catalog.md) for article data and does not retry: a late quote is worthless, so the caller asks for a new one. [brindle-orders](brindle-orders.md) calls it. The [gateway](thrushgate.md) must not.
