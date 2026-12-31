---
title: Reagent stock
origin: derived
derived_from:
  - repos/back-office/packages/reagent-stock/README.md
  - repos/back-office/packages/reagent-stock/catalog-info.yaml
  - repos/back-office/packages/reagent-stock/openapi.yaml
  - repos/back-office/packages/reagent-stock/src/main.ts
  - repos/back-office/infra/production/reagent-stock.tf
  - repos/back-office/infra/staging/reagent-stock.tf
  - repos/engineering-docs/runbooks/reagent-stock.md
  - repos/engineering-docs/docs/service-map.md
  - repos/delivery/apps/analyser-bridge/values-production.yaml
---

# Reagent stock

`reagent-stock` keeps count of the reagents on the shelves. It warns before one runs out and blocks batches that are past their date.

| | |
|---|---|
| Owner | Site Logistics (`site-logistics`) |
| Code | `back-office`, folder `packages/reagent-stock` (TypeScript) |
| Port | 7741 |
| Version | 2026.10.2 |
| Runs on | Amazon ECS, 3 tasks in production, 1 in staging |

## Calling it

| Call | Effect |
|---|---|
| `POST /v1/reagent-batches` | Add a batch (201) |
| `GET /v1/reagent-batches/{batchId}` | Read a batch (200) |

A call that runs out of time returns 504 with the code `SHELF_COUNT_TIMED_OUT`. The address is `http://reagent-stock.ecs.quillhaven.internal:7741`.

## Limits

| Limit | Value |
|---|---|
| Request timeout | 11 s in production, 33 s in staging (`SHELF_COUNT_TIMEOUT_MS`) |
| Rate limit | 540 requests per minute per client |
| Request body | no limit documented or configured |
| Memory per task | 288 MiB |
| Retries on outgoing calls | 2, then the error is logged |

## Dependencies

It calls [test-billing](test-billing.md). It is called by [analyser-bridge](analyser-bridge.md).

## When it is in trouble

- **`SHELF_COUNT_TIMED_OUT`**: the count of a shelf was abandoned. Check test-billing first, and do not raise the limit during the incident.
- **`SHELF_BATCH_EXPIRED`**: the batch is past its date and is blocked on purpose. The log line gives the batch, the shelf and the date.
- **A count below zero**: somebody took a bottle without scanning it. Count the shelf and enter the total; do not correct single movements.

If that does not help, call Site Logistics.

## Good to know

An opened bottle counts as empty once the date handwritten on it has passed. A shelf can therefore look full while the count says otherwise.
