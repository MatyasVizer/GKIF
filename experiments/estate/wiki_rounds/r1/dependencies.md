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
| [lindrop-dispatch](services/lindrop-dispatch.md) | brindle-orders, ospry-notify, outside carriers | wexel-returns |
| [wexel-returns](services/wexel-returns.md) | casselyn-refunds, lindrop-dispatch | thrushgate |
| [ospry-notify](services/ospry-notify.md) | outside relays | quenby-identity, casselyn-refunds, lindrop-dispatch |

## Calls that are not allowed

| Caller | Must not call | Reason |
|---|---|---|
| thrushgate | varnholt-pricing, ospry-notify | ADR 14, below |
| wexel-returns | marrow-ledger | ADR 11, below |
| lindrop-dispatch | casselyn-refunds | None recorded |
| ospry-notify | pellin-catalog | None recorded |

**ADR 14: the gateway calls only merchant-facing services.** Direct calls to internal helpers made the public entrance depend on services that merchants never see. Prices reach merchants through the order service, and the service that knows why a message is sent sends it. A new public function therefore starts in a merchant-facing service.

**ADR 11: for claims, only casselyn-refunds asks the ledger to book money.** The returns service and the refund service once each booked a payment for the same parcel. The returns service now opens a claim instead.

## How far a failure spreads

| Fault | Who notices |
|---|---|
| pellin-catalog slow | Pricing drops quotes; orders suffer directly and through pricing |
| marrow-ledger down | Orders are not confirmed and refunds are not released; drafts and reserved claims are safe |
| brindle-orders slow | The gateway, refunds and dispatch wait |
| casselyn-refunds slow | The gateway waits; returns cannot open claims |
| ospry-notify down | Identity, refunds and dispatch cannot send messages |

A slow service often shows up first in its caller's log. See [error codes](error-codes.md).
