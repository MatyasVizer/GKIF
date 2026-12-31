---
title: Configuration
origin: derived
derived_from:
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
---

# Configuration

Services are configured with environment variables in their deployment files. Five use Kubernetes manifests (`deploy/production/` and `deploy/staging/`), and five use Compose files (`deploy/docker-compose.production.yml` and `.staging.yml`).

## Settings per service

Each service has a prefix. `<PREFIX>_MAX_RETRIES` and `<PREFIX>_LOG_LEVEL` follow the same pattern everywhere, but the timeout key has its own name in each service.

| Service | Files | Timeout key | Production | Staging | `_MAX_RETRIES` |
|---|---|---|---|---|---|
| [thrushgate](services/thrushgate.md) | Kubernetes | `THG_UPSTREAM_DEADLINE_MS` | 15000 | 40000 | 0 |
| [quenby-identity](services/quenby-identity.md) | Compose | `QBY_LOOKUP_DEADLINE_MS` | 4000 | 9000 | 2 |
| [brindle-orders](services/brindle-orders.md) | Kubernetes | `BRD_REQUEST_DEADLINE_MS` | 8000 | 20000 | 3 |
| [varnholt-pricing](services/varnholt-pricing.md) | Compose | `VRN_QUOTE_DEADLINE_MS` | 3000 | 7000 | 0 |
| [pellin-catalog](services/pellin-catalog.md) | Kubernetes | `PLN_READ_DEADLINE_MS` | 900 | 2500 | 2 |
| [casselyn-refunds](services/casselyn-refunds.md) | Compose | `CSR_SETTLEMENT_DEADLINE_MS` | 12000 | 30000 | 3 |
| [marrow-ledger](services/marrow-ledger.md) | Kubernetes | `MRW_BOOKING_DEADLINE_MS` | 6000 | 18000 | 0 |
| [lindrop-dispatch](services/lindrop-dispatch.md) | Compose | `LDP_CARRIER_DEADLINE_MS` | 25000 | 50000 | 5 |
| [wexel-returns](services/wexel-returns.md) | Kubernetes | `WXL_INTAKE_DEADLINE_MS` | 10000 | 22000 | 4 |
| [ospry-notify](services/ospry-notify.md) | Compose | `OSP_DELIVERY_DEADLINE_MS` | 5000 | 14000 | 4 |

Timeout values are in milliseconds.

## What differs between environments

| Item | Production | Staging |
|---|---|---|
| Timeout | Shorter | Longer |
| Replicas | 2 to 6 | 1 |
| Log level | `info` | `debug` |
| Kubernetes namespace | `production` | `staging` |

Image version, port, retries, memory limit and neighbour addresses are the same in both.

## Addresses of neighbours

A service finds each neighbour through a variable named after it, such as `MARROW_LEDGER_URL` with the value `http://marrow-ledger:7443`. The pattern is the service name in capitals, with an underscore for the hyphen, followed by `_URL`. Only the services that are actually called appear; see [service dependencies](dependencies.md).

To change a value, edit the file for the right environment and follow the [release rules](releases.md). Read [limits and timeouts](limits-and-timeouts.md) before touching a timeout.
