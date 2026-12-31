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
| Address | `http://casselyn-refunds:7436` |
| Write | `POST /v2/refund-claims` |
| Read | `GET /v2/refund-claims/{claimId}` |
| Timeout | 12 s in production, 30 s in staging (`CSR_SETTLEMENT_DEADLINE_MS`) |

Look up its [rate limit, body size, memory and replicas](../limits-and-timeouts.md#limits), its [version](../releases.md#current-versions) and its [error codes](../error-codes.md).

## When it is in trouble

**Reserved claims keep growing.** The ledger is accepting reservations but not releases. Fix the ledger connection and let the nightly sweep catch up. **Do not release claims by hand.**

**`CSR-4107`: a settlement was not acknowledged in time.** Look at the slowest neighbour first.

**`CSR-4131`: the claim was already released.** This is a refusal. The message names the claim and the booking.

## How a claim is settled

Settlement has two steps, reserve and release. A claim that was reserved but not released is not lost: the nightly sweep picks it up.

For claims, this is the only service that asks the ledger to book money ([ADR 11](../dependencies.md)).

## Dependencies

It calls [marrow-ledger](marrow-ledger.md), [brindle-orders](brindle-orders.md) and [ospry-notify](ospry-notify.md), and repeats a failed call up to three times. [thrushgate](thrushgate.md) and [wexel-returns](wexel-returns.md) call it. [lindrop-dispatch](lindrop-dispatch.md) must not.
