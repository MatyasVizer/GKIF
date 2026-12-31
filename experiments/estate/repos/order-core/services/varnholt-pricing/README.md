---
title: varnholt-pricing
origin: original
updated: 2026-11-30
---

# varnholt-pricing

Varnholt Pricing turns a list of articles and a destination into a price. Tariffs, surcharges and merchant discounts all live here.

## Who looks after it

Team Osier owns this service. Raise questions in the team's channel, not with individual people.

## Talking to it

The service listens on port 7422. The current release is 5.0.2.

- Write: `POST /v5/quotes`
- Read: `GET /v5/quotes/{quoteId}`

Callers may send up to 3,200 requests per minute. A request body may be at most 3 MiB.

## What it needs

At run time it calls pellin-catalog. varnholt-pricing must not be called from thrushgate.

The service retries up to two times when a call fails, waiting a little longer each time.

## Good to know

Quotes are immutable. A changed tariff leads to a new quote, never to an edited one, so an old quote number always returns the price that was shown at the time.
