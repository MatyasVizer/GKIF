---
title: Service dependencies
origin: derived
derived_from:
  - repos/platform-docs/service-directory.md
  - repos/platform-docs/adr/0011-who-may-write-to-the-ledger.md
  - repos/platform-docs/adr/0014-what-the-gateway-may-call.md
  - repos/edge-access/services/thrushgate/deploy/production/deployment.yaml
  - repos/edge-access/services/quenby-identity/deploy/docker-compose.production.yml
  - repos/order-core/services/brindle-orders/deploy/production/deployment.yaml
  - repos/order-core/services/varnholt-pricing/deploy/docker-compose.production.yml
  - repos/order-core/services/pellin-catalog/deploy/production/deployment.yaml
  - repos/money-flows/services/casselyn-refunds/deploy/docker-compose.production.yml
  - repos/money-flows/services/marrow-ledger/deploy/production/deployment.yaml
  - repos/fulfilment/services/lindrop-dispatch/deploy/docker-compose.production.yml
  - repos/fulfilment/services/wexel-returns/deploy/production/deployment.yaml
  - repos/fulfilment/services/ospry-notify/deploy/docker-compose.production.yml
  - repos/edge-access/services/thrushgate/README.md
  - repos/edge-access/services/quenby-identity/README.md
  - repos/order-core/services/brindle-orders/README.md
  - repos/order-core/services/varnholt-pricing/README.md
  - repos/order-core/services/pellin-catalog/README.md
  - repos/money-flows/services/casselyn-refunds/README.md
  - repos/money-flows/services/marrow-ledger/README.md
  - repos/fulfilment/services/lindrop-dispatch/README.md
  - repos/fulfilment/services/wexel-returns/README.md
  - repos/fulfilment/services/ospry-notify/README.md
---

# Service dependencies

## Who calls whom

| Service | Calls | Called by |
|---|---|---|
| [thrushgate](services/thrushgate.md) | quenby-identity, brindle-orders, casselyn-refunds, wexel-returns | merchants |
| [quenby-identity](services/quenby-identity.md) | ospry-notify | thrushgate |
| [brindle-orders](services/brindle-orders.md) | varnholt-pricing, pellin-catalog, marrow-ledger | thrushgate, casselyn-refunds, lindrop-dispatch |
| [varnholt-pricing](services/varnholt-pricing.md) | pellin-catalog | brindle-orders |
| [pellin-catalog](services/pellin-catalog.md) | none | brindle-orders, varnholt-pricing |
| [casselyn-refunds](services/casselyn-refunds.md) | marrow-ledger, brindle-orders, ospry-notify | thrushgate, wexel-returns |
| [marrow-ledger](services/marrow-ledger.md) | none | brindle-orders, casselyn-refunds |
| [lindrop-dispatch](services/lindrop-dispatch.md) | brindle-orders, ospry-notify | wexel-returns |
| [wexel-returns](services/wexel-returns.md) | casselyn-refunds, lindrop-dispatch | thrushgate |
| [ospry-notify](services/ospry-notify.md) | none | quenby-identity, casselyn-refunds, lindrop-dispatch |

marrow-ledger, pellin-catalog and ospry-notify call none of our services, but others lean on them heavily. lindrop-dispatch also depends on outside carriers, and ospry-notify on outside relays.

## Calls that are not allowed

| Caller | Must not call | Reason or alternative |
|---|---|---|
| thrushgate | varnholt-pricing | Prices reach merchants through the order service (ADR 14) |
| thrushgate | ospry-notify | The service that knows why a message is sent sends it (ADR 14) |
| wexel-returns | marrow-ledger | Open a claim with casselyn-refunds; direct booking caused double bookings (ADR 11) |
| lindrop-dispatch | casselyn-refunds | No reason is recorded |
| ospry-notify | pellin-catalog | No reason is recorded |

## How far a failure spreads

Following the calls backwards shows who may notice a fault:

- **pellin-catalog slow:** pricing drops quotes, and orders are affected both directly and through pricing.
- **marrow-ledger down:** orders stop being confirmed and refunds are not released. Drafts and reserved claims are safe.
- **brindle-orders slow:** the gateway, refunds and dispatch wait for it.
- **casselyn-refunds slow:** the gateway waits, and returns cannot open claims.
- **ospry-notify down:** identity, refunds and dispatch cannot send messages.

A slow service often shows up first in its caller's log. See [error codes](error-codes.md) and [limits and timeouts](limits-and-timeouts.md).
