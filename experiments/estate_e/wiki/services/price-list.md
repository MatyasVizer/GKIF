---
title: Price list
origin: derived
derived_from:
  - repos/hire-core/services/price-list/README.md
  - repos/hire-core/services/price-list/openapi.yaml
  - repos/hire-core/services/price-list/config/production.yml
  - repos/hire-core/services/price-list/config/staging.yml
  - repos/hire-core/services/price-list/price-list.nomad.hcl
  - repos/hire-core/services/price-list/lib/app.rb
  - repos/hire-core/services/price-list/service.datadog.yaml
  - repos/api-gateway/kong/kong.yml
  - repos/tech-guide/how-to/alerts/price-lookup-timed-out.md
  - repos/tech-guide/explanation/the-path-of-a-hire.md
---

# Price list

`price-list` holds day, week and month prices for all machines, plus the special terms agreed with large customers.

| | |
|:--|:--|
| Owner | Rental Engineering (`rental-eng`, rental-eng@wraxholme.example) |
| Code | `hire-core/services/price-list`, Ruby |
| Version | 6.0.9 |
| Address | `http://price-list.service.consul:4630` |
| Production size | 3 instances, 512 MiB each |

## Calling it

| Request | Purpose | Success |
|:--|:--|:--|
| `POST /v6/hire-prices` | Create a price | 201 |
| `GET /v6/hire-prices/{priceCode}` | Fetch a price | 200 |

Either can return 504 with problem type `price_lookup_timed_out`.

A week is cheaper than four single days, so a customer who returns a machine early can end up paying more. That is how the prices work, not a calculation error.

## Limits

- Time limit: 650 ms in production, 1900 ms in staging. The setting is `price_lookup_timeout_ms`, in **milliseconds**; the other services configure theirs in seconds.
- Through the gateway: 5600 requests per minute per client, bodies up to 2 MiB.

## Dependencies

It calls no other service. It is called by [hire-desk](hire-desk.md), [invoice-press](invoice-press.md) and [web-counter](web-counter.md).

## When it is in trouble

**`price_lookup_timed_out`** means a price was not worked out in time. The cause is inside price-list itself.

1. Check whether the sales office is importing data. Special terms are re-sorted after every import. Wait for it to finish, or stop it if depots are queueing.
2. If it lasts more than about a quarter of the night, wake Rental Engineering.

Do not raise the time limit to silence the alert.

**`price_terms_expired`** is not a fault. The customer's special terms have ended.

See also the [on-call cheat sheet](../on-call-cheat-sheet.md).
