---
title: Service directory
origin: original
updated: 2026-11-30
---

# Service directory

Tarnwick Parcel Exchange runs ten services in four repositories. This page says what each one is called in conversation and what it calls.

| Service | Also called | Version | Calls |
|---|---|---|---|
| thrushgate | edge gateway | 4.2.0 | quenby-identity, brindle-orders, casselyn-refunds and wexel-returns |
| quenby-identity | identity service | 3.2.0 | ospry-notify |
| brindle-orders | order service | 2.7.3 | varnholt-pricing and marrow-ledger |
| varnholt-pricing | pricing service | 5.0.2 | pellin-catalog |
| pellin-catalog | catalogue service | 1.9.4 | none |
| casselyn-refunds | refund service | 2.4.1 | marrow-ledger, brindle-orders and ospry-notify |
| marrow-ledger | ledger service | 6.3.0 | none |
| lindrop-dispatch | dispatch service | 3.8.1 | brindle-orders and ospry-notify |
| wexel-returns | returns service | 1.6.0 | casselyn-refunds |
| ospry-notify | notification service | 2.2.5 | none |

## Calls that are not allowed

- varnholt-pricing must not be called from thrushgate.
- pellin-catalog must not be called from ospry-notify.
- casselyn-refunds must not be called from lindrop-dispatch.
- marrow-ledger must not be called from wexel-returns.
- ospry-notify must not be called from thrushgate.

## Teams

- team-heron: money movement
- team-osier: ordering
- team-marl: edge and access
- team-sable: warehouse and carriers
- team-rook: messaging
