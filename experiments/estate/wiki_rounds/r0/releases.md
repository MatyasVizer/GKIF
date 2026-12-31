---
title: Releases
origin: derived
derived_from:
  - repos/platform-docs/on-call-guide.md
  - repos/platform-docs/adr/0007-timeouts-per-environment.md
  - repos/platform-docs/service-directory.md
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
  - repos/edge-access/services/thrushgate/docs/runbook.md
  - repos/edge-access/services/quenby-identity/docs/runbook.md
  - repos/order-core/services/varnholt-pricing/docs/runbook.md
  - repos/money-flows/services/marrow-ledger/docs/runbook.md
  - repos/fulfilment/services/ospry-notify/docs/runbook.md
---

# Releases

## Rules

- **Watch a new release for 45 minutes before the next one starts.** This holds for every service, including small ones.
- **Load-test with production timeouts.** Staging allows more time, so a pass there says nothing about production speed.
- **Expect some noise.** After a quenby-identity deployment, a burst of unknown sessions is normal while the journal is replayed.

## Current versions

| Service | Version | API path |
|---|---|---|
| [thrushgate](services/thrushgate.md) | 4.2.0 | `/v4/passes` |
| [quenby-identity](services/quenby-identity.md) | 3.1.0 | `/v3/merchant-sessions` |
| [brindle-orders](services/brindle-orders.md) | 2.7.3 | `/v2/order-drafts` |
| [varnholt-pricing](services/varnholt-pricing.md) | 5.0.2 | `/v5/quotes` |
| [pellin-catalog](services/pellin-catalog.md) | 1.9.4 | `/v1/articles` |
| [casselyn-refunds](services/casselyn-refunds.md) | 2.4.1 | `/v2/refund-claims` |
| [marrow-ledger](services/marrow-ledger.md) | 6.3.0 | `/v6/bookings` |
| [lindrop-dispatch](services/lindrop-dispatch.md) | 3.8.1 | `/v3/pickup-slots` |
| [wexel-returns](services/wexel-returns.md) | 1.6.0 | `/v1/return-slips` |
| [ospry-notify](services/ospry-notify.md) | 2.2.5 | `/v2/notices` |

Production and staging files name the same version. In every service the first number of the version matches the number in the API path: version 4.2.0 of thrushgate serves `/v4/...`.

## Where a version appears

A release touches the image tag in both deployment files, `version` in the API description, and the version in the README. `platform-docs/service-directory.md` repeats it. The deployment files decide what runs.

## Afterwards

A recent deployment is a prime suspect when timeouts appear, and several runbooks ask whether one took place in the last hour. Announce yours so that the [person on call](on-call.md) knows.

The sources describe neither a rollback procedure nor the release tooling. Ask the [owning team](ownership.md).
