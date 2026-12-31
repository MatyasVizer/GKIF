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
| Version | 2.4.1 |
| Port | 7436 |
| Request timeout | 12 s in production, 30 s in staging |
| Rate limit | 600 requests per minute |
| Largest request body | 4 MiB |
| Retries | 3 |
| Replicas | 4 in production, 1 in staging |
| Memory limit | 512 MiB per replica |

## Calling it

Base address: `http://casselyn-refunds:7436`

- `POST /v2/refund-claims` creates or replaces a record
- `GET /v2/refund-claims/{claimId}` reads one record

Over the rate limit you get a 429; if the service runs out of time you get a 504 (`CSR-4107`). See the [API reference](../api-reference.md).

## How a claim is settled

Settlement has two steps, reserve and release. A claim that was reserved but not released is not lost: the nightly sweep picks it up.

For claims, this is the only service that asks the ledger to book money. ADR 11 made that rule after the returns service and the refund service each booked a payment for the same parcel.

## Dependencies

It calls [marrow-ledger](marrow-ledger.md), [brindle-orders](brindle-orders.md) and [ospry-notify](ospry-notify.md), and repeats a failed call up to three times. It is called by [thrushgate](thrushgate.md) and [wexel-returns](wexel-returns.md). [lindrop-dispatch](lindrop-dispatch.md) must not call it.

## When it is in trouble

**`CSR-4107`: a settlement was not acknowledged in time.** Look at the slowest neighbour first. Raising `CSR_SETTLEMENT_DEADLINE_MS` hides the cause and moves the queue to the caller.

**Reserved claims keep growing.** The ledger is accepting reservations but not releases. Fix the ledger connection and let the sweep catch up. **Do not release claims by hand.**

**`CSR-4131`: the claim was already released.** This is a refusal. The message names the claim and the booking.

Tell Team Heron the next working day, even if the problem cleared up by itself.

More: [on-call cheat sheet](../on-call.md), [error codes](../error-codes.md), [configuration](../configuration.md), [limits and timeouts](../limits-and-timeouts.md).
