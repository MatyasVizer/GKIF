---
title: API reference
origin: derived
derived_from:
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

# API reference

Every service offers two calls: one that creates or replaces a record and one that reads a record by its identifier. The addresses below work inside the platform. Merchants reach it only through [thrushgate](services/thrushgate.md).

| Service | Base address | Write | Read |
|---|---|---|---|
| [thrushgate](services/thrushgate.md) | `http://thrushgate:7401` | `POST /v4/passes` | `GET /v4/passes/{passId}` |
| [quenby-identity](services/quenby-identity.md) | `http://quenby-identity:7408` | `POST /v3/merchant-sessions` | `GET /v3/merchant-sessions/{sessionId}` |
| [brindle-orders](services/brindle-orders.md) | `http://brindle-orders:7415` | `POST /v2/order-drafts` | `GET /v2/order-drafts/{draftId}` |
| [varnholt-pricing](services/varnholt-pricing.md) | `http://varnholt-pricing:7422` | `POST /v5/quotes` | `GET /v5/quotes/{quoteId}` |
| [pellin-catalog](services/pellin-catalog.md) | `http://pellin-catalog:7429` | `PUT /v1/articles` | `GET /v1/articles/{articleId}` |
| [casselyn-refunds](services/casselyn-refunds.md) | `http://casselyn-refunds:7436` | `POST /v2/refund-claims` | `GET /v2/refund-claims/{claimId}` |
| [marrow-ledger](services/marrow-ledger.md) | `http://marrow-ledger:7443` | `POST /v6/bookings` | `GET /v6/bookings/{bookingNo}` |
| [lindrop-dispatch](services/lindrop-dispatch.md) | `http://lindrop-dispatch:7450` | `POST /v3/pickup-slots` | `GET /v3/pickup-slots/{slotId}` |
| [wexel-returns](services/wexel-returns.md) | `http://wexel-returns:7457` | `POST /v1/return-slips` | `GET /v1/return-slips/{slipId}` |
| [ospry-notify](services/ospry-notify.md) | `http://ospry-notify:7464` | `POST /v2/notices` | `GET /v2/notices/{noticeId}` |

## Responses

| Status | Meaning | What to do |
|---|---|---|
| 200 | The request was handled | Carry on |
| 429 | You are over the service's rate limit | Slow down |
| 504 | No reply in time | Look up the service's [timeout code](error-codes.md); think before repeating a write |

These are the only statuses the API descriptions list. They do not define request or response fields either, so ask the [owning team](ownership.md) for those.

## Before you write

- **pellin-catalog** uses `PUT`, and an import replaces the merchant's whole article list.
- **marrow-ledger** never changes a booking. Correct one with a counter-booking that names the original.
- **varnholt-pricing** never changes a quote. Ask for a new one.
- **ospry-notify** uses the newest template unless you name a date.
- Check that the call is [allowed](dependencies.md) at all.

Rate limits and body sizes are in [limits and timeouts](limits-and-timeouts.md).
