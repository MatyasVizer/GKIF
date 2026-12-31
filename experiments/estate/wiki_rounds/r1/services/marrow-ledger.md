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
| Address | `http://marrow-ledger:7443` |
| Write | `POST /v6/bookings` |
| Read | `GET /v6/bookings/{bookingNo}` |
| Timeout | 6 s in production, 18 s in staging (`MRW_BOOKING_DEADLINE_MS`) |

Look up its [rate limit, body size, memory and replicas](../limits-and-timeouts.md#limits), its [version](../releases.md#current-versions) and its [error codes](../error-codes.md).

## Before you book

- **Bookings are never changed or removed.** Correct a mistake with a counter-booking that names the original.
- **The ledger does not retry.** The caller decides whether to repeat a booking, because only the caller knows whether the first one counted.

## When it is in trouble

**`MRW-8015`: the journal write took too long and the booking was left open.** The generic runbook advice to check called services does not help much, since there are none. Check whether the timeout setting still has the value above and whether anything was deployed in the last hour.

**`MRW-8042` in large numbers: bookings are refused.** Check the day-close marker. Once a day is closed, the ledger refuses entries dated before the marker, and one caller with a slow clock is enough to cause this. The refusal itself is not a fault.

## Dependencies

It calls none of our services. [brindle-orders](brindle-orders.md) and [casselyn-refunds](casselyn-refunds.md) call it. [wexel-returns](wexel-returns.md) must not: it opens a claim with the refund service instead ([ADR 11](../dependencies.md)).
