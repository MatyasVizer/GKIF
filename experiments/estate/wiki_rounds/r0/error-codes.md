---
title: Error codes
origin: derived
derived_from:
  - repos/edge-access/services/thrushgate/src/handler.ts
  - repos/edge-access/services/quenby-identity/src/handler.py
  - repos/order-core/services/brindle-orders/src/handler.py
  - repos/order-core/services/varnholt-pricing/src/handler.ts
  - repos/order-core/services/pellin-catalog/src/handler.ts
  - repos/money-flows/services/casselyn-refunds/src/handler.py
  - repos/money-flows/services/marrow-ledger/src/handler.py
  - repos/fulfilment/services/lindrop-dispatch/src/handler.ts
  - repos/fulfilment/services/wexel-returns/src/handler.py
  - repos/fulfilment/services/ospry-notify/src/handler.ts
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
  - repos/platform-docs/on-call-guide.md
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
  - repos/edge-access/services/quenby-identity/src/calls.py
  - repos/fulfilment/services/wexel-returns/src/calls.py
  - repos/money-flows/services/casselyn-refunds/src/calls.py
  - repos/money-flows/services/marrow-ledger/src/calls.py
  - repos/order-core/services/brindle-orders/src/calls.py
---

# Error codes

Every service has two codes: one for running out of time and one for refusing a request. The prefix identifies the service that wrote the line, not necessarily the one at fault.

## Out of time

API callers see these as a 504.

| Code | Service | What the message says |
|---|---|---|
| `THG-5043` | [thrushgate](services/thrushgate.md) | Which upstream gave no reply, and for which pass |
| `QBY-3012` | [quenby-identity](services/quenby-identity.md) | Session lookup abandoned for a merchant |
| `BRD-2071` | [brindle-orders](services/brindle-orders.md) | Draft not confirmed, and which upstream was silent |
| `VRN-6120` | [varnholt-pricing](services/varnholt-pricing.md) | Quote dropped, article data missing |
| `PLN-1033` | [pellin-catalog](services/pellin-catalog.md) | Article not read; gives the index generation |
| `CSR-4107` | [casselyn-refunds](services/casselyn-refunds.md) | Settlement of a claim not acknowledged |
| `MRW-8015` | [marrow-ledger](services/marrow-ledger.md) | Booking left open, journal write too slow |
| `LDP-7204` | [lindrop-dispatch](services/lindrop-dispatch.md) | Which carrier did not confirm which slot |
| `WXL-9018` | [wexel-returns](services/wexel-returns.md) | Slip graded but claim not opened |
| `OSP-1502` | [ospry-notify](services/ospry-notify.md) | Which relay did not accept the notice |

Each message includes the elapsed milliseconds. The limits are in [limits and timeouts](limits-and-timeouts.md).

## Refused

These are answers rather than outages. Look at the request, not at the service.

| Code | Service | Reason |
|---|---|---|
| `THG-4290` | thrushgate | Merchant over its allowance |
| `QBY-3055` | quenby-identity | Journal replay stopped at an entry whose checksum differs |
| `BRD-2090` | brindle-orders | Order line names an unknown article |
| `VRN-6188` | varnholt-pricing | No tariff for the zone on that date |
| `PLN-1077` | pellin-catalog | Import row without a handling class |
| `CSR-4131` | casselyn-refunds | Claim already released under a booking |
| `MRW-8042` | marrow-ledger | Booking dated before the day-close |
| `LDP-7251` | lindrop-dispatch | Label rejected by a printer |
| `WXL-9040` | wexel-returns | Slip scanned at a dock without a parcel |
| `OSP-1533` | ospry-notify | Template has no text for the language |

`QBY-3055` is the odd one out. The runbook lists it as a refusal, but its message is about the service's own journal, so take it seriously if sessions stay unknown.

## "Gave up after N repeats"

The Python services can also log `<prefix> call gave up after N repeats`, without a number after the prefix. It means a call to another service failed on every attempt.
