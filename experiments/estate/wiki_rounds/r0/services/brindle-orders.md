---
title: Order service (brindle-orders)
origin: derived
derived_from:
  - repos/order-core/services/brindle-orders/README.md
  - repos/order-core/services/brindle-orders/docs/runbook.md
  - repos/order-core/services/brindle-orders/openapi.yaml
  - repos/order-core/services/brindle-orders/deploy/production/deployment.yaml
  - repos/order-core/services/brindle-orders/deploy/staging/deployment.yaml
  - repos/order-core/CODEOWNERS
  - repos/order-core/services/brindle-orders/src/handler.py
  - repos/platform-docs/service-directory.md
---

# Order service (brindle-orders)

Brindle Orders takes an order from first draft to confirmation. It owns the draft, the line items and the confirmation number, and nothing else.

| Item | Value |
|---|---|
| Owner | [team-osier](../ownership.md) |
| Version | 2.7.3 |
| Port | 7415 |
| Request timeout | 8 s in production, 20 s in staging |
| Rate limit | 1500 requests per minute |
| Largest request body | 2 MiB |
| Retries | 3 |
| Replicas | 5 in production, 1 in staging |
| Memory limit | 1024 MiB per replica |

## Calling it

Base address: `http://brindle-orders:7415`

- `POST /v2/order-drafts` creates or replaces a record
- `GET /v2/order-drafts/{draftId}` reads one record

Over the rate limit you get a 429; if the service runs out of time you get a 504 (`BRD-2071`). See the [API reference](../api-reference.md).

## Dependencies

It calls [varnholt-pricing](varnholt-pricing.md), [pellin-catalog](pellin-catalog.md) and [marrow-ledger](marrow-ledger.md), and repeats a failed call up to three times. It is called by [thrushgate](thrushgate.md), [casselyn-refunds](casselyn-refunds.md) and [lindrop-dispatch](lindrop-dispatch.md).

## Resting drafts

An inactive draft is never deleted. It is marked as resting and wakes up when the merchant returns. Leave resting drafts out of any report that counts open ones.

## When it is in trouble

**`BRD-2071`: a draft was not confirmed in time.** The line names the silent upstream, so start there. Raising `BRD_REQUEST_DEADLINE_MS` hides the cause and moves the queue to the caller.

**Drafts are accepted but confirmations stall.** Look at the ledger booking step. The drafts are safe and confirm once the booking goes through.

**`BRD-2090`: a line names an unknown article.** This is a refusal. The message gives the line, the draft and the article.

Tell Team Osier the next working day, even if the problem cleared up by itself.

More: [on-call cheat sheet](../on-call.md), [error codes](../error-codes.md), [configuration](../configuration.md), [limits and timeouts](../limits-and-timeouts.md).
