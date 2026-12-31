---
title: Returns service (wexel-returns)
origin: derived
derived_from:
  - repos/fulfilment/services/wexel-returns/README.md
  - repos/fulfilment/services/wexel-returns/docs/runbook.md
  - repos/fulfilment/services/wexel-returns/openapi.yaml
  - repos/fulfilment/services/wexel-returns/deploy/production/deployment.yaml
  - repos/fulfilment/services/wexel-returns/deploy/staging/deployment.yaml
  - repos/fulfilment/CODEOWNERS
  - repos/fulfilment/services/wexel-returns/src/handler.py
  - repos/platform-docs/service-directory.md
  - repos/platform-docs/adr/0011-who-may-write-to-the-ledger.md
  - repos/platform-docs/limits-and-timeouts.md
---

# Returns service (wexel-returns)

Wexel Returns handles parcels that come back. It issues the return slip, records the condition of the goods on arrival and asks for a refund when one is due.

| Item | Value |
|---|---|
| Owner | [team-sable](../ownership.md) |
| Calls | [casselyn-refunds](casselyn-refunds.md), [lindrop-dispatch](lindrop-dispatch.md) |
| Called by | [thrushgate](thrushgate.md) |
| Must not call | [marrow-ledger](marrow-ledger.md) ([ADR 11](../dependencies.md#calls-that-are-not-allowed)) |

Look up: [address and calls](../api-reference.md), [timeout, limits and retries](../limits-and-timeouts.md), [version](../releases.md#current-versions), [error codes](../on-call.md#error-codes).

## When it is in trouble

**A slip is graded but has no refund.** Expect a refused claim. The reason is recorded in the claim, not in the slip, so begin with the refund service.

**`WXL-9018`: a slip was graded but the claim was not opened in time.** Look at the slowest neighbour first. This service can [give up while its neighbours are still working](../limits-and-timeouts.md#timeouts).

## Slips and refunds

A person in the warehouse grades the condition. Until then the slip is open, and an open slip is not a fault however old it is.

This service cannot say whether money was paid. It can only name the claim it opened with the refund service.
