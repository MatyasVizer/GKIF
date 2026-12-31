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

Varnholt Pricing turns a list of articles and a destination into a price. It holds all tariffs, surcharges and merchant discounts.

**Quotes never change.** A tariff change produces a new quote, so an old quote number always returns the price shown at the time.

| Item | Value |
|---|---|
| Owner | [team-osier](../ownership.md) |
| Calls | [pellin-catalog](pellin-catalog.md), for article data |
| Called by | [brindle-orders](brindle-orders.md) |
| Must not be called by | [thrushgate](thrushgate.md) ([ADR 14](../dependencies.md#calls-that-are-not-allowed)) |

Look up: [address and calls](../api-reference.md), [timeout, limits and retries](../limits-and-timeouts.md), [version](../releases.md#current-versions), [error codes](../on-call.md#error-codes).

## When it is in trouble

**Prices are wrong.** The cause is nearly always a tariff table loaded for the wrong region. Compare the tariff stamp on the quote with the one on the admin page before you read code.

**`VRN-6120`: a quote was dropped because article data did not arrive in time.** Check pellin-catalog first. Pricing does not retry; the caller asks for a new quote.
