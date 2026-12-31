---
title: Ledger service (marrow-ledger)
origin: derived
derived_from:
  - repos/money-flows/services/marrow-ledger/README.md
  - repos/money-flows/services/marrow-ledger/docs/runbook.md
  - repos/money-flows/services/marrow-ledger/openapi.yaml
  - repos/money-flows/services/marrow-ledger/deploy/production/deployment.yaml
  - repos/money-flows/services/marrow-ledger/deploy/staging/deployment.yaml
  - repos/money-flows/CODEOWNERS
  - repos/money-flows/services/marrow-ledger/src/handler.py
  - repos/platform-docs/service-directory.md
  - repos/platform-docs/adr/0011-who-may-write-to-the-ledger.md
---

# Ledger service (marrow-ledger)

Marrow Ledger is the book of record for money. It writes bookings in pairs and refuses anything that does not balance.

| Item | Value |
|---|---|
| Owner | [team-heron](../ownership.md) |
| Calls | none of our services |
| Called by | [brindle-orders](brindle-orders.md), [casselyn-refunds](casselyn-refunds.md) |
| Must not be called by | [wexel-returns](wexel-returns.md), which opens a claim with the refund service instead ([ADR 11](../dependencies.md#calls-that-are-not-allowed)) |

Look up: [address and calls](../api-reference.md), [timeout, limits and retries](../limits-and-timeouts.md), [version](../releases.md#current-versions), [error codes](../on-call.md#error-codes).

## Before you book

- **Bookings are never changed or removed.** Correct a mistake with a counter-booking that names the original.
- **The ledger does not retry.** Only the caller knows whether the first booking counted, so the caller decides whether to repeat it.

## When it is in trouble

**`MRW-8015`: the journal write took too long and the booking was left open.** The ledger calls no other service, so skip the search for a slow neighbour. Check the timeout setting and recent deployments.

**`MRW-8042` in large numbers: bookings are refused.** Check the day-close marker. Once a day is closed, the ledger refuses entries dated before the marker, and one caller with a slow clock is enough to cause this. The refusal itself is not a fault.
