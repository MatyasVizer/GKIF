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

The prefix identifies the service that wrote the line, not necessarily the one at fault. Every service has two codes:

- **Timeout:** the service ran out of time. API callers see a 504. The message includes the elapsed milliseconds; the limits are in [limits, timeouts and settings](limits-and-timeouts.md).
- **Refusal:** the service answered no. Look at the request, not at the service.

| Service | Timeout | What the message says | Refusal | Reason |
|---|---|---|---|---|
| [thrushgate](services/thrushgate.md) | `THG-5043` | Which upstream gave no reply, and for which pass | `THG-4290` | Merchant over its allowance |
| [quenby-identity](services/quenby-identity.md) | `QBY-3012` | Session lookup abandoned for a merchant | `QBY-3055` | Journal replay stopped at an entry whose checksum differs |
| [brindle-orders](services/brindle-orders.md) | `BRD-2071` | Draft not confirmed, and which upstream was silent | `BRD-2090` | Order line names an unknown article |
| [varnholt-pricing](services/varnholt-pricing.md) | `VRN-6120` | Quote dropped, article data missing | `VRN-6188` | No tariff for the zone on that date |
| [pellin-catalog](services/pellin-catalog.md) | `PLN-1033` | Article not read; gives the index generation | `PLN-1077` | Import row without a handling class |
| [casselyn-refunds](services/casselyn-refunds.md) | `CSR-4107` | Settlement of a claim not acknowledged | `CSR-4131` | Claim already released under a booking |
| [marrow-ledger](services/marrow-ledger.md) | `MRW-8015` | Booking left open, journal write too slow | `MRW-8042` | Booking dated before the day-close |
| [lindrop-dispatch](services/lindrop-dispatch.md) | `LDP-7204` | Which carrier did not confirm which slot | `LDP-7251` | Label rejected by a printer |
| [wexel-returns](services/wexel-returns.md) | `WXL-9018` | Slip graded but claim not opened | `WXL-9040` | Slip scanned at a dock without a parcel |
| [ospry-notify](services/ospry-notify.md) | `OSP-1502` | Which relay did not accept the notice | `OSP-1533` | Template has no text for the language |

**`QBY-3055` is the exception.** The runbook lists it as a refusal, but its message is about the service's own journal. Take it seriously if sessions stay unknown.

**"Gave up after N repeats".** The Python services can also log `<prefix> call gave up after N repeats`, without a number after the prefix. A call to another service failed on every attempt.
