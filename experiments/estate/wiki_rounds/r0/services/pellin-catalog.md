---
title: Catalogue service (pellin-catalog)
origin: derived
derived_from:
  - repos/order-core/services/pellin-catalog/README.md
  - repos/order-core/services/pellin-catalog/docs/runbook.md
  - repos/order-core/services/pellin-catalog/openapi.yaml
  - repos/order-core/services/pellin-catalog/deploy/production/deployment.yaml
  - repos/order-core/services/pellin-catalog/deploy/staging/deployment.yaml
  - repos/order-core/CODEOWNERS
  - repos/order-core/services/pellin-catalog/src/handler.ts
  - repos/platform-docs/service-directory.md
---

# Catalogue service (pellin-catalog)

Pellin Catalog holds article data: size, weight, handling class and the picture merchants see. Nearly all its traffic is reads.

| Item | Value |
|---|---|
| Owner | [team-osier](../ownership.md) |
| Version | 1.9.4 |
| Port | 7429 |
| Request timeout | 900 ms in production, 2500 ms in staging |
| Rate limit | 4000 requests per minute |
| Largest request body | 12 MiB |
| Retries | 2 |
| Replicas | 3 in production, 1 in staging |
| Memory limit | 1536 MiB per replica |

## Calling it

Base address: `http://pellin-catalog:7429`

- `PUT /v1/articles` creates or replaces a record
- `GET /v1/articles/{articleId}` reads one record

Over the rate limit you get a 429; if the service runs out of time you get a 504 (`PLN-1033`). See the [API reference](../api-reference.md).

The write is a `PUT`, unlike in the other nine services. An import replaces the merchant's **entire** article list. Partial imports do not exist, and one bad row causes the whole file to be refused.

## Dependencies

It calls none of our services. [brindle-orders](brindle-orders.md) and [varnholt-pricing](varnholt-pricing.md) call it; [ospry-notify](ospry-notify.md) must not. It is configured for up to two retries of a failed call.

## When it is in trouble

**Reads are slow.** A large import is probably rebuilding the index. Follow it on the import page and let it finish. A restart makes the rebuild begin again.

**`PLN-1033`: an article was not read in time.** The line gives the article and the index generation. The limit is `PLN_READ_DEADLINE_MS`, which is under one second in production.

**`PLN-1077`: an import was refused because a row has no handling class.** The line gives the import and the row. The file needs correcting; the service does not need a restart.

**Replicas restarted for memory.** Collect a heap report before anyone raises the memory limit.

More: [on-call cheat sheet](../on-call.md), [error codes](../error-codes.md), [configuration](../configuration.md), [limits and timeouts](../limits-and-timeouts.md).
