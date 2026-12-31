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

Every service offers two calls: one creates or replaces a record, the other reads a record by its identifier. These addresses work inside the platform; merchants come in through [thrushgate](services/thrushgate.md).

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

## Before you write

- Check that the call is [allowed](dependencies.md#calls-that-are-not-allowed).
- **pellin-catalog:** an import replaces the merchant's whole article list.
- **marrow-ledger:** a booking never changes. Correct it with a counter-booking.
- **varnholt-pricing:** a quote never changes. Ask for a new one.
- **ospry-notify:** name a template date, or you get the newest template.

## Responses

| Status | Meaning | What to do |
|---|---|---|
| 200 | The request was handled | Carry on |
| 429 | You are over the service's [rate limit](limits-and-timeouts.md) | Slow down |
| 504 | No reply in time | Look up the [timeout code](on-call.md#error-codes); think before repeating a write |

The API descriptions list no other statuses and define no request or response fields. Ask the [owning team](ownership.md) for those.
