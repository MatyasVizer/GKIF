---
title: Limits, timeouts and settings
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

# Limits, timeouts and settings

## Timeouts

Always say which environment you mean when you quote a timeout (ADR 7).

| Service | Production | Staging | Setting (in milliseconds) |
|---|---|---|---|
| [thrushgate](services/thrushgate.md) | 15 s | 40 s | `THG_UPSTREAM_DEADLINE_MS` |
| [quenby-identity](services/quenby-identity.md) | 4 s | 9 s | `QBY_LOOKUP_DEADLINE_MS` |
| [brindle-orders](services/brindle-orders.md) | 8 s | 20 s | `BRD_REQUEST_DEADLINE_MS` |
| [varnholt-pricing](services/varnholt-pricing.md) | 3 s | 7 s | `VRN_QUOTE_DEADLINE_MS` |
| [pellin-catalog](services/pellin-catalog.md) | 900 ms | 2500 ms | `PLN_READ_DEADLINE_MS` |
| [casselyn-refunds](services/casselyn-refunds.md) | 12 s | 30 s | `CSR_SETTLEMENT_DEADLINE_MS` |
| [marrow-ledger](services/marrow-ledger.md) | 6 s | 18 s | `MRW_BOOKING_DEADLINE_MS` |
| [lindrop-dispatch](services/lindrop-dispatch.md) | 25 s | 50 s | `LDP_CARRIER_DEADLINE_MS` |
| [wexel-returns](services/wexel-returns.md) | 10 s | 22 s | `WXL_INTAKE_DEADLINE_MS` |
| [ospry-notify](services/ospry-notify.md) | 5 s | 14 s | `OSP_DELIVERY_DEADLINE_MS` |

**Before you raise a timeout, find the slow neighbour.** A higher value hides the cause and moves the queue to the caller.

**A pass in staging does not show that production is fast enough.** Staging allows more time because its machines are shared, and tests used to fail there for unrelated reasons. Run load tests with production values.

**wexel-returns can give up before its neighbours do.** It has 10 s in production, but it calls casselyn-refunds (12 s) and lindrop-dispatch (25 s). It can report a timeout while the neighbour is still working. The same is true in staging.

## Limits

| Service | Requests per minute | Largest body | Memory per replica | Production replicas | Retries |
|---|---|---|---|---|---|
| thrushgate | 2400 | 6 MiB | 768 MiB | 6 | none |
| quenby-identity | 1800 | 1 MiB | 384 MiB | 3 | 2 |
| brindle-orders | 1500 | 2 MiB | 1024 MiB | 5 | 3 |
| varnholt-pricing | 3200 | 3 MiB | 640 MiB | 4 | none |
| pellin-catalog | 4000 | 12 MiB | 1536 MiB | 3 | 2 |
| casselyn-refunds | 600 | 4 MiB | 512 MiB | 4 | 3 |
| marrow-ledger | 900 | 1 MiB | 2048 MiB | 3 | none |
| lindrop-dispatch | 450 | 8 MiB | 896 MiB | 2 | 5 |
| wexel-returns | 350 | 5 MiB | 448 MiB | 2 | 4 |
| ospry-notify | 5200 | 7 MiB | 320 MiB | 3 | 4 |

A caller over its rate limit gets a 429. If replicas are restarted for memory, collect a heap report before raising the limit.

## Retries

Retries come *after* the first attempt, so "3" can mean four calls. Three services do not retry:

- **thrushgate:** a repeated write could create a second order.
- **varnholt-pricing:** a late quote is worthless, so the caller asks for a new one.
- **marrow-ledger:** only the caller knows whether the first booking counted.

The documents say the retrying services wait a little longer before each repeat. The retry helper in the Python services (`src/calls.py`) shows no wait, so check with the owning team before you rely on one.

## Settings

Services read environment variables from their deployment files. To change a value, edit the file for the right environment and follow the [release rules](releases.md).

| Services | Production file | Staging file |
|---|---|---|
| thrushgate, brindle-orders, pellin-catalog, marrow-ledger, wexel-returns | Kubernetes manifest in `deploy/production/` | Kubernetes manifest in `deploy/staging/` |
| quenby-identity, varnholt-pricing, casselyn-refunds, lindrop-dispatch, ospry-notify | `deploy/docker-compose.production.yml` | `deploy/docker-compose.staging.yml` |

- **Retries and log level:** `<PREFIX>_MAX_RETRIES` (0 means none) and `<PREFIX>_LOG_LEVEL`, with the prefix from the timeout setting, such as `THG`.
- **Neighbour addresses:** the service name in capitals, with an underscore for the hyphen, followed by `_URL`. For example, `MARROW_LEDGER_URL` is `http://marrow-ledger:7443`. A file lists only the services that are [actually called](dependencies.md).

Staging differs from production in four ways: longer timeouts, one replica, log level `debug` instead of `info`, and the Kubernetes namespace `staging` instead of `production`. Image version, port, retries, memory limit and neighbour addresses are the same.
