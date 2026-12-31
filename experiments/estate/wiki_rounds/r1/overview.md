---
title: Platform overview
origin: derived
derived_from:
  - repos/platform-docs/service-directory.md
  - repos/platform-docs/adr/0014-what-the-gateway-may-call.md
  - repos/platform-docs/adr/0011-who-may-write-to-the-ledger.md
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

# Platform overview

Tarnwick Parcel Exchange runs ten services. Merchants enter through one gateway, place orders, have parcels collected by carriers, and return goods for a refund.

## Where to look

| You want to | Read |
|---|---|
| Deal with a page | [On-call cheat sheet](on-call.md), [error codes](error-codes.md) |
| Call a service | [API reference](api-reference.md), [service dependencies](dependencies.md) |
| Check a limit, or change a timeout or setting | [Limits, timeouts and settings](limits-and-timeouts.md) |
| Release a service | [Releases](releases.md) |
| Find a team or a repository | [Ownership and contacts](ownership.md) |
| Learn why a rule exists | [Lessons from incidents](incident-lessons.md) |
| Get a quick answer | [Frequently asked questions](faq.md) |

## The services

| Service | Also called | What it is for |
|---|---|---|
| [thrushgate](services/thrushgate.md) | edge gateway | Public entrance; checks passes and forwards requests |
| [quenby-identity](services/quenby-identity.md) | identity service | Merchants, permissions, sessions and passes |
| [brindle-orders](services/brindle-orders.md) | order service | Orders from draft to confirmation |
| [varnholt-pricing](services/varnholt-pricing.md) | pricing service | Prices, tariffs, surcharges and discounts |
| [pellin-catalog](services/pellin-catalog.md) | catalogue service | Article data and pictures |
| [casselyn-refunds](services/casselyn-refunds.md) | refund service | Decides on refunds and has them paid once |
| [marrow-ledger](services/marrow-ledger.md) | ledger service | Book of record for money |
| [lindrop-dispatch](services/lindrop-dispatch.md) | dispatch service | Carriers, pickup slots and labels |
| [wexel-returns](services/wexel-returns.md) | returns service | Return slips and condition of goods |
| [ospry-notify](services/ospry-notify.md) | notification service | Mail and text messages |

## How the work flows

1. **Order.** The gateway checks the merchant's pass, which the identity service issued, and forwards the request to the order service. The order service gets prices from the pricing service and articles from the catalogue, and books through the ledger.
2. **Ship.** The dispatch service books a carrier's pickup slot, prints the label and follows the parcel until the carrier has it.
3. **Return.** The returns service issues a slip. After a person has graded the goods, it opens a claim with the refund service if a refund is due. The refund service asks the ledger to book the money.

The notification service sends mail and text messages for other services along the way.

## How far to trust this wiki

The wiki is a derived copy of five repositories. When a value matters, confirm it in the source files listed at the top of the page. The machines use the deployment files and API descriptions.
