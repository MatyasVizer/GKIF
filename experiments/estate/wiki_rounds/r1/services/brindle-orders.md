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
| Address | `http://brindle-orders:7415` |
| Write | `POST /v2/order-drafts` |
| Read | `GET /v2/order-drafts/{draftId}` |
| Timeout | 8 s in production, 20 s in staging (`BRD_REQUEST_DEADLINE_MS`) |

Look up its [rate limit, body size, memory and replicas](../limits-and-timeouts.md#limits), its [version](../releases.md#current-versions) and its [error codes](../error-codes.md).

## When it is in trouble

**`BRD-2071`: a draft was not confirmed in time.** The line names the silent upstream, so start there.

**Drafts are accepted but confirmations stall.** Look at the ledger booking step. The drafts are safe and confirm once the booking goes through.

**`BRD-2090`: a line names an unknown article.** This is a refusal. The message gives the line, the draft and the article.

## Resting drafts

An inactive draft is never deleted. It is marked as resting and wakes up when the merchant returns. Leave resting drafts out of any report that counts open ones.

## Dependencies

It calls [varnholt-pricing](varnholt-pricing.md), [pellin-catalog](pellin-catalog.md) and [marrow-ledger](marrow-ledger.md), and repeats a failed call up to three times. [thrushgate](thrushgate.md), [casselyn-refunds](casselyn-refunds.md) and [lindrop-dispatch](lindrop-dispatch.md) call it.
