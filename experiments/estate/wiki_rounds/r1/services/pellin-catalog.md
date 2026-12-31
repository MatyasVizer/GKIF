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
| Address | `http://pellin-catalog:7429` |
| Write | `PUT /v1/articles` |
| Read | `GET /v1/articles/{articleId}` |
| Timeout | 900 ms in production, 2500 ms in staging (`PLN_READ_DEADLINE_MS`) |

Look up its [rate limit, body size, memory and replicas](../limits-and-timeouts.md#limits), its [version](../releases.md#current-versions) and its [error codes](../error-codes.md).

**An import replaces the merchant's entire article list.** Partial imports do not exist, and one bad row causes the whole file to be refused. The write is a `PUT`, unlike in the other nine services.

## When it is in trouble

**Reads are slow.** A large import is probably rebuilding the index. Follow it on the import page and let it finish. A restart makes the rebuild begin again.

**`PLN-1033`: an article was not read in time.** The line gives the article and the index generation.

**`PLN-1077`: an import was refused because a row has no handling class.** The line gives the import and the row. Correct the file; the service does not need a restart.

**Replicas restarted for memory.** Collect a heap report before anyone raises the memory limit.

## Dependencies

It calls none of our services, though it is configured for up to two retries of a failed call. [brindle-orders](brindle-orders.md) and [varnholt-pricing](varnholt-pricing.md) call it; [ospry-notify](ospry-notify.md) must not.
