---
title: Refund service (casselyn-refunds)
origin: derived
derived_from:
  - repos/money-flows/services/casselyn-refunds/README.md
  - repos/money-flows/services/casselyn-refunds/docs/runbook.md
  - repos/money-flows/services/casselyn-refunds/openapi.json
  - repos/money-flows/services/casselyn-refunds/deploy/docker-compose.production.yml
  - repos/money-flows/services/casselyn-refunds/deploy/docker-compose.staging.yml
  - repos/money-flows/CODEOWNERS
  - repos/money-flows/services/casselyn-refunds/src/handler.py
  - repos/platform-docs/service-directory.md
  - repos/platform-docs/adr/0011-who-may-write-to-the-ledger.md
---

# Refund service (casselyn-refunds)

Casselyn Refunds decides whether money goes back to a merchant and makes sure it goes back only once. It accepts claims, checks them and asks the ledger to book the payment.

| Item | Value |
|---|---|
| Owner | [team-heron](../ownership.md) |
| Calls | [marrow-ledger](marrow-ledger.md), [brindle-orders](brindle-orders.md), [ospry-notify](ospry-notify.md) |
| Called by | [thrushgate](thrushgate.md), [wexel-returns](wexel-returns.md) |
| Must not be called by | [lindrop-dispatch](lindrop-dispatch.md) |

Look up: [address and calls](../api-reference.md), [timeout, limits and retries](../limits-and-timeouts.md), [version](../releases.md#current-versions), [error codes](../on-call.md#error-codes).

## When it is in trouble

**Reserved claims keep growing.** The ledger is accepting reservations but not releases. Fix the ledger connection and let the nightly sweep catch up. **Do not release claims by hand.**

**`CSR-4107`: a settlement was not acknowledged in time.** Look at the slowest neighbour first.

## How a claim is settled

Settlement has two steps, reserve and release. The nightly sweep picks up any claim that was reserved but not released, so it is not lost. For claims, only this service asks the ledger to book money ([ADR 11](../dependencies.md#calls-that-are-not-allowed)).
