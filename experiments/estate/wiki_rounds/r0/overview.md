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

Tarnwick Parcel Exchange runs ten services. Merchants enter through one gateway, place orders, have parcels collected by carriers, and return goods for a refund. This wiki gathers what is otherwise spread over five repositories: four with code and `platform-docs`.

## The services

| Service | Also called | Owner | What it is for |
|---|---|---|---|
| [thrushgate](services/thrushgate.md) | edge gateway | team-marl | Public entrance; checks passes and forwards requests |
| [quenby-identity](services/quenby-identity.md) | identity service | team-marl | Merchants, permissions, sessions and passes |
| [brindle-orders](services/brindle-orders.md) | order service | team-osier | Orders from draft to confirmation |
| [varnholt-pricing](services/varnholt-pricing.md) | pricing service | team-osier | Prices, tariffs, surcharges and discounts |
| [pellin-catalog](services/pellin-catalog.md) | catalogue service | team-osier | Article data and pictures |
| [casselyn-refunds](services/casselyn-refunds.md) | refund service | team-heron | Decides on refunds and has them paid once |
| [marrow-ledger](services/marrow-ledger.md) | ledger service | team-heron | Book of record for money |
| [lindrop-dispatch](services/lindrop-dispatch.md) | dispatch service | team-sable | Carriers, pickup slots and labels |
| [wexel-returns](services/wexel-returns.md) | returns service | team-sable | Return slips and condition of goods |
| [ospry-notify](services/ospry-notify.md) | notification service | team-rook | Mail and text messages |

## How the work flows

**Placing an order.** [thrushgate](services/thrushgate.md) checks the merchant's pass, which [quenby-identity](services/quenby-identity.md) issued, and hands the request to [brindle-orders](services/brindle-orders.md). The order service gets prices from [varnholt-pricing](services/varnholt-pricing.md) and articles from [pellin-catalog](services/pellin-catalog.md), and books through [marrow-ledger](services/marrow-ledger.md).

**Shipping.** [lindrop-dispatch](services/lindrop-dispatch.md) books a carrier's pickup slot, prints the label and follows the parcel until the carrier has it.

**Returning.** [wexel-returns](services/wexel-returns.md) issues a slip. After a person has graded the goods, it opens a claim with [casselyn-refunds](services/casselyn-refunds.md) if a refund is due. Only the refund service asks the ledger to book money for a claim.

**Telling people.** [ospry-notify](services/ospry-notify.md) sends mail and text messages for other services.

## Repositories

| Repository | Contents |
|---|---|
| `edge-access` | thrushgate, quenby-identity |
| `order-core` | brindle-orders, varnholt-pricing, pellin-catalog |
| `money-flows` | casselyn-refunds, marrow-ledger |
| `fulfilment` | lindrop-dispatch, wexel-returns, ospry-notify |
| `platform-docs` | decisions (ADRs), incident reviews, on-call guide, shared tables |

Each service folder holds a README, a runbook in `docs/`, an API description, deployment files and the source.

## Where to look next

- Paged? [On-call cheat sheet](on-call.md) and [error codes](error-codes.md)
- Calling a service: [API reference](api-reference.md), [limits and timeouts](limits-and-timeouts.md)
- Changing one: [configuration](configuration.md), [releases](releases.md), [service dependencies](dependencies.md)
- Finding people: [ownership and contacts](ownership.md)
- Background: [lessons from incidents](incident-lessons.md), [frequently asked questions](faq.md)

The wiki is a derived copy. When a value matters, confirm it in the source files listed at the top of the page; the deployment files and API descriptions are what the machines use.
