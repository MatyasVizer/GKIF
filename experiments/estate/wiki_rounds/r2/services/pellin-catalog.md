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

**An import replaces the merchant's entire article list.** Partial imports do not exist, and one bad row causes the whole file to be refused. The write is a `PUT`, unlike in the other nine services.

| Item | Value |
|---|---|
| Owner | [team-osier](../ownership.md) |
| Calls | none of our services |
| Called by | [brindle-orders](brindle-orders.md), [varnholt-pricing](varnholt-pricing.md) |
| Must not be called by | [ospry-notify](ospry-notify.md) |

Look up: [address and calls](../api-reference.md), [timeout, limits and retries](../limits-and-timeouts.md), [version](../releases.md#current-versions), [error codes](../on-call.md#error-codes).

## When it is in trouble

**Reads are slow.** A large import is probably rebuilding the index. Follow it on the import page and let it finish. A restart makes the rebuild begin again.

**`PLN-1077`: an import was refused because a row has no handling class.** The line gives the import and the row. Correct the file; the service does not need a restart.
