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

## Release a service

1. **Load-test with [production timeouts](limits-and-timeouts.md#timeouts).**
2. **Change the version everywhere:** the image tag in both deployment files (these decide what runs), `version` in the API description, the README, and `platform-docs/service-directory.md`.
3. **Announce the release** so that the [person on call](on-call.md) knows. A recent deployment is a prime suspect when timeouts appear.
4. **Watch it for 45 minutes before the next release starts.** This holds for every service, including small ones. After a [quenby-identity](services/quenby-identity.md) deployment, a burst of unknown sessions is normal while the journal is replayed.

The sources describe neither a rollback procedure nor the release tooling. Ask the [owning team](ownership.md).

## Current versions

Production and staging files name the same version. Its first number matches the [API path](api-reference.md): thrushgate 4.2.0 serves `/v4/...`.

| Service | Version |
|---|---|
| thrushgate | 4.2.0 |
| quenby-identity | 3.1.0 |
| brindle-orders | 2.7.3 |
| varnholt-pricing | 5.0.2 |
| pellin-catalog | 1.9.4 |
| casselyn-refunds | 2.4.1 |
| marrow-ledger | 6.3.0 |
| lindrop-dispatch | 3.8.1 |
| wexel-returns | 1.6.0 |
| ospry-notify | 2.2.5 |
