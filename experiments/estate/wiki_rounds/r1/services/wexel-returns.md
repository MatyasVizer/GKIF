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
| Address | `http://wexel-returns:7457` |
| Write | `POST /v1/return-slips` |
| Read | `GET /v1/return-slips/{slipId}` |
| Timeout | 10 s in production, 22 s in staging (`WXL_INTAKE_DEADLINE_MS`) |

Look up its [rate limit, body size, memory and replicas](../limits-and-timeouts.md#limits), its [version](../releases.md#current-versions) and its [error codes](../error-codes.md).

## When it is in trouble

**A slip is graded but has no refund.** Expect a refused claim. The reason is recorded in the claim, not in the slip, so begin with the refund service.

**`WXL-9018`: a slip was graded but the claim was not opened in time.** Look at the slowest neighbour first. Both neighbours have [longer timeouts](../limits-and-timeouts.md) than this service, so it can give up while they are still working.

**`WXL-9040`: a slip was scanned at a dock without a parcel.** This is a refusal. The message names the slip and the dock.

## Slips and refunds

A person in the warehouse grades the condition. Until then the slip is open, and an open slip is not a fault however old it is.

This service cannot say whether money was paid. It can only name the claim it opened with the [refund service](casselyn-refunds.md).

## Dependencies

It calls [casselyn-refunds](casselyn-refunds.md) and [lindrop-dispatch](lindrop-dispatch.md), and repeats a failed call up to four times. [thrushgate](thrushgate.md) calls it. It must not call [marrow-ledger](marrow-ledger.md) ([ADR 11](../dependencies.md)).
