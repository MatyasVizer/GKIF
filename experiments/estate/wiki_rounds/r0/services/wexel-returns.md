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
| Version | 1.6.0 |
| Port | 7457 |
| Request timeout | 10 s in production, 22 s in staging |
| Rate limit | 350 requests per minute |
| Largest request body | 5 MiB |
| Retries | 4 |
| Replicas | 2 in production, 1 in staging |
| Memory limit | 448 MiB per replica |

## Calling it

Base address: `http://wexel-returns:7457`

- `POST /v1/return-slips` creates or replaces a record
- `GET /v1/return-slips/{slipId}` reads one record

Over the rate limit you get a 429; if the service runs out of time you get a 504 (`WXL-9018`). See the [API reference](../api-reference.md).

## Slips and refunds

A person in the warehouse grades the condition. Until then the slip is open, and an open slip is not a fault however old it is.

This service cannot say whether money was paid. It can only name the claim it opened with the [refund service](casselyn-refunds.md).

## Dependencies

It calls [casselyn-refunds](casselyn-refunds.md) and [lindrop-dispatch](lindrop-dispatch.md), and repeats a failed call up to four times. [thrushgate](thrushgate.md) calls it. It must not call [marrow-ledger](marrow-ledger.md), because that once led to double bookings (ADR 11).

## When it is in trouble

**`WXL-9018`: a slip was graded but the claim was not opened in time.** Look at the slowest neighbour first. Both neighbours have longer production timeouts than this service (12 s for refunds, 25 s for dispatch, against 10 s here), so it can give up while they are still working. Raising `WXL_INTAKE_DEADLINE_MS` hides the cause and moves the queue to the caller.

**A slip is graded but has no refund.** Expect a refused claim. The reason is recorded in the claim, not in the slip, so begin with the refund service.

**`WXL-9040`: a slip was scanned at a dock without a parcel.** This is a refusal. The message names the slip and the dock.

Tell Team Sable the next working day, even if the problem cleared up by itself.

More: [on-call cheat sheet](../on-call.md), [error codes](../error-codes.md), [configuration](../configuration.md), [limits and timeouts](../limits-and-timeouts.md).
