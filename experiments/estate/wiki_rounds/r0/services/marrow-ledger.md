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
| Version | 6.3.0 |
| Port | 7443 |
| Request timeout | 6 s in production, 18 s in staging |
| Rate limit | 900 requests per minute |
| Largest request body | 1 MiB |
| Retries | none |
| Replicas | 3 in production, 1 in staging |
| Memory limit | 2048 MiB per replica |

## Calling it

Base address: `http://marrow-ledger:7443`

- `POST /v6/bookings` creates or replaces a record
- `GET /v6/bookings/{bookingNo}` reads one record

Over the rate limit you get a 429; if the service runs out of time you get a 504 (`MRW-8015`). See the [API reference](../api-reference.md).

Bookings are never changed or removed. Correct a mistake with a counter-booking that names the original.

The ledger does not retry. The caller decides whether to repeat a booking, because only the caller knows whether the first one counted.

## Dependencies

It calls none of our services. [brindle-orders](brindle-orders.md) and [casselyn-refunds](casselyn-refunds.md) call it. [wexel-returns](wexel-returns.md) must not: it opens a claim with the refund service instead (ADR 11).

## When it is in trouble

**`MRW-8015`: the journal write took too long and the booking was left open.** The generic runbook advice to check called services does not lead far here, since there are none. Check whether `MRW_BOOKING_DEADLINE_MS` still has the value above and whether anything was deployed in the last hour.

**Bookings are refused in large numbers, with `MRW-8042`.** Check the day-close marker. Once a day is closed, entries dated before the marker are refused, and one caller with a slow clock is enough to cause this. The refusal itself is not a fault.

More: [on-call cheat sheet](../on-call.md), [error codes](../error-codes.md), [configuration](../configuration.md), [limits and timeouts](../limits-and-timeouts.md).
