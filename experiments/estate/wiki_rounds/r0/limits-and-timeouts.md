---
title: Limits and timeouts
origin: derived
derived_from:
  - repos/platform-docs/limits-and-timeouts.md
  - repos/platform-docs/adr/0007-timeouts-per-environment.md
  - repos/edge-access/services/thrushgate/openapi.yaml
  - repos/edge-access/services/quenby-identity/openapi.json
  - repos/order-core/services/brindle-orders/openapi.yaml
  - repos/order-core/services/varnholt-pricing/openapi.json
  - repos/order-core/services/pellin-catalog/openapi.yaml
  - repos/money-flows/services/casselyn-refunds/openapi.json
  - repos/money-flows/services/marrow-ledger/openapi.yaml
  - repos/fulfilment/services/lindrop-dispatch/openapi.json
  - repos/fulfilment/services/wexel-returns/openapi.yaml
  - repos/fulfilment/services/ospry-notify/openapi.json
  - repos/edge-access/services/thrushgate/deploy/production/deployment.yaml
  - repos/edge-access/services/thrushgate/deploy/staging/deployment.yaml
  - repos/edge-access/services/quenby-identity/deploy/docker-compose.production.yml
  - repos/edge-access/services/quenby-identity/deploy/docker-compose.staging.yml
  - repos/order-core/services/brindle-orders/deploy/production/deployment.yaml
  - repos/order-core/services/brindle-orders/deploy/staging/deployment.yaml
  - repos/order-core/services/varnholt-pricing/deploy/docker-compose.production.yml
  - repos/order-core/services/varnholt-pricing/deploy/docker-compose.staging.yml
  - repos/order-core/services/pellin-catalog/deploy/production/deployment.yaml
  - repos/order-core/services/pellin-catalog/deploy/staging/deployment.yaml
  - repos/money-flows/services/casselyn-refunds/deploy/docker-compose.production.yml
  - repos/money-flows/services/casselyn-refunds/deploy/docker-compose.staging.yml
  - repos/money-flows/services/marrow-ledger/deploy/production/deployment.yaml
  - repos/money-flows/services/marrow-ledger/deploy/staging/deployment.yaml
  - repos/fulfilment/services/lindrop-dispatch/deploy/docker-compose.production.yml
  - repos/fulfilment/services/lindrop-dispatch/deploy/docker-compose.staging.yml
  - repos/fulfilment/services/wexel-returns/deploy/production/deployment.yaml
  - repos/fulfilment/services/wexel-returns/deploy/staging/deployment.yaml
  - repos/fulfilment/services/ospry-notify/deploy/docker-compose.production.yml
  - repos/fulfilment/services/ospry-notify/deploy/docker-compose.staging.yml
  - repos/edge-access/services/thrushgate/docs/runbook.md
  - repos/edge-access/services/quenby-identity/docs/runbook.md
  - repos/order-core/services/brindle-orders/docs/runbook.md
  - repos/order-core/services/varnholt-pricing/docs/runbook.md
  - repos/order-core/services/pellin-catalog/docs/runbook.md
  - repos/money-flows/services/casselyn-refunds/docs/runbook.md
  - repos/money-flows/services/marrow-ledger/docs/runbook.md
  - repos/fulfilment/services/lindrop-dispatch/docs/runbook.md
  - repos/fulfilment/services/wexel-returns/docs/runbook.md
  - repos/fulfilment/services/ospry-notify/docs/runbook.md
  - repos/edge-access/services/quenby-identity/src/calls.py
  - repos/fulfilment/services/wexel-returns/src/calls.py
  - repos/money-flows/services/casselyn-refunds/src/calls.py
  - repos/money-flows/services/marrow-ledger/src/calls.py
  - repos/order-core/services/brindle-orders/src/calls.py
---

# Limits and timeouts

## Request timeouts

Always say which environment you mean when you quote a timeout. ADR 7 requires it, because every service has two values.

| Service | Production | Staging |
|---|---|---|
| [thrushgate](services/thrushgate.md) | 15 s | 40 s |
| [quenby-identity](services/quenby-identity.md) | 4 s | 9 s |
| [brindle-orders](services/brindle-orders.md) | 8 s | 20 s |
| [varnholt-pricing](services/varnholt-pricing.md) | 3 s | 7 s |
| [pellin-catalog](services/pellin-catalog.md) | 900 ms | 2500 ms |
| [casselyn-refunds](services/casselyn-refunds.md) | 12 s | 30 s |
| [marrow-ledger](services/marrow-ledger.md) | 6 s | 18 s |
| [lindrop-dispatch](services/lindrop-dispatch.md) | 25 s | 50 s |
| [wexel-returns](services/wexel-returns.md) | 10 s | 22 s |
| [ospry-notify](services/ospry-notify.md) | 5 s | 14 s |

Staging is longer because its machines are shared, and tests used to fail there for unrelated reasons. As a result, passing in staging does not show that production is fast enough. Load tests run with production values.

Before raising a timeout, find the slow neighbour. A higher value hides the cause and moves the queue to the caller.

## Limits

| Service | Requests per minute | Largest body | Memory per replica | Production replicas | Retries |
|---|---|---|---|---|---|
| [thrushgate](services/thrushgate.md) | 2400 | 6 MiB | 768 MiB | 6 | none |
| [quenby-identity](services/quenby-identity.md) | 1800 | 1 MiB | 384 MiB | 3 | 2 |
| [brindle-orders](services/brindle-orders.md) | 1500 | 2 MiB | 1024 MiB | 5 | 3 |
| [varnholt-pricing](services/varnholt-pricing.md) | 3200 | 3 MiB | 640 MiB | 4 | none |
| [pellin-catalog](services/pellin-catalog.md) | 4000 | 12 MiB | 1536 MiB | 3 | 2 |
| [casselyn-refunds](services/casselyn-refunds.md) | 600 | 4 MiB | 512 MiB | 4 | 3 |
| [marrow-ledger](services/marrow-ledger.md) | 900 | 1 MiB | 2048 MiB | 3 | none |
| [lindrop-dispatch](services/lindrop-dispatch.md) | 450 | 8 MiB | 896 MiB | 2 | 5 |
| [wexel-returns](services/wexel-returns.md) | 350 | 5 MiB | 448 MiB | 2 | 4 |
| [ospry-notify](services/ospry-notify.md) | 5200 | 7 MiB | 320 MiB | 3 | 4 |

A caller over its rate limit gets a 429. The memory limit applies to each replica and is the same in both environments; if replicas are restarted for memory, collect a heap report before raising it.

## Retries

Retries are repeats *after* the first attempt, so "3" can mean four calls. Three services do not retry, each for its own reason:

- [thrushgate](services/thrushgate.md): a repeated write could create a second order.
- [varnholt-pricing](services/varnholt-pricing.md): a late quote is worthless, so the caller asks for a new one.
- [marrow-ledger](services/marrow-ledger.md): only the caller knows whether the first booking counted.

The documents say the retrying services wait a little longer before each repeat. The retry helper in the Python services (`src/calls.py`) shows no wait, so check with the owning team before you rely on one.

## When a caller gives up first

[wexel-returns](services/wexel-returns.md) has 10 s in production, but it calls casselyn-refunds (12 s) and lindrop-dispatch (25 s). It can report a timeout while the neighbour is still working. The same is true in staging.

See also [configuration](configuration.md) for the setting names.
