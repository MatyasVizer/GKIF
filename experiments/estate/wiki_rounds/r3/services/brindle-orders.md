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
| Calls | [varnholt-pricing](varnholt-pricing.md), [pellin-catalog](pellin-catalog.md), [marrow-ledger](marrow-ledger.md) |
| Called by | [thrushgate](thrushgate.md), [casselyn-refunds](casselyn-refunds.md), [lindrop-dispatch](lindrop-dispatch.md) |

Look up: [address and calls](../api-reference.md), [timeout, limits and retries](../limits-and-timeouts.md), [version](../releases.md#current-versions), [error codes](../on-call.md#error-codes).

## When it is in trouble

**`BRD-2071`: a draft was not confirmed in time.** The line names the silent upstream, so start there.

**Drafts are accepted but confirmations stall.** Look at the ledger booking step. The drafts are safe and confirm once the booking goes through.

## Resting drafts

An inactive draft is never deleted. It is marked as resting and wakes up when the merchant returns. Leave resting drafts out of any report that counts open ones.
