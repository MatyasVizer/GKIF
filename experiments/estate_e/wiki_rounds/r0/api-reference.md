---
title: API reference
origin: derived
derived_from:
  - repos/hire-core/services/hire-desk/openapi.yaml
  - repos/hire-core/services/machine-register/openapi.yaml
  - repos/hire-core/services/price-list/openapi.yaml
  - repos/depot-ops/apps/yard_board/openapi.yaml
  - repos/depot-ops/apps/workshop_queue/openapi.yaml
  - repos/depot-ops/apps/haulage_planner/openapi.yaml
  - repos/depot-ops/apps/yard_board/README.md
  - repos/accounts/invoice-press/api.apib
  - repos/accounts/invoice-press/README.md
  - repos/accounts/deposit-box/api.apib
  - repos/web-counter/openapi.yaml
  - repos/api-gateway/README.md
  - repos/api-gateway/kong/kong.yml
  - repos/tech-guide/choices/2026-01-the-accounts-programs-keep-api-blueprint.md
---

# API reference

Nine of the eleven services have an HTTP API. The other two, [machine-pulse](services/machine-pulse.md) and [credit-watch](services/credit-watch.md), are workers with nothing to call.

## Addresses

- **From another service:** `http://<service>.service.consul:<port>`, directly.
- **From outside the head office:** through Kong, under the path prefix `/<service>`, for example `/hire-desk`. [Gateway limits](limits-and-timeouts.md) apply.

Before adding a call between two services, check the [forbidden calls](service-dependencies.md).

## Endpoints

| Service and port | Request | Success |
|:--|:--|--:|
| [hire-desk](services/hire-desk.md) 4610 | `POST /v2/hire-contracts` | 201 |
| | `GET /v2/hire-contracts/{contractNo}` | 200 |
| | `POST /v2/hire-contracts/{contractNo}/off-hire` | 202 |
| [machine-register](services/machine-register.md) 4620 | `POST /v1/machines` | 201 |
| | `GET /v1/machines/{fleetNo}` | 200 |
| [price-list](services/price-list.md) 4630 | `POST /v6/hire-prices` | 201 |
| | `GET /v6/hire-prices/{priceCode}` | 200 |
| [yard-board](services/yard-board.md) 4710 | `POST /v3/yard-slots` | 201 |
| | `GET /v3/yard-slots/{slotId}` | 200 |
| | `DELETE /v3/yard-slots/{slotId}` | 202 |
| [workshop-queue](services/workshop-queue.md) 4720 | `POST /v1/repair-jobs` | 201 |
| | `GET /v1/repair-jobs/{jobNo}` | 200 |
| [haulage-planner](services/haulage-planner.md) 4730 | `POST /v2/haulage-trips` | 201 |
| | `GET /v2/haulage-trips/{tripId}` | 200 |
| [invoice-press](services/invoice-press.md) 4810 | `POST /v1/hire-invoices` | 201 |
| | `GET /v1/hire-invoices/{invoiceNo}` | 200 |
| [deposit-box](services/deposit-box.md) 4820 | `POST /v4/deposit-holds` | 201 |
| | `GET /v4/deposit-holds/{holdRef}` | 200 |
| | `DELETE /v4/deposit-holds/{holdRef}` | 202 |
| [web-counter](services/web-counter.md) 3905 | `POST /v1/hire-enquiries` | 201 |
| | `GET /v1/hire-enquiries/{enquiryId}` | 200 |
| | `DELETE /v1/hire-enquiries/{enquiryId}` | 202 |

The version in the path belongs to each API and differs from service to service.

## Errors

| Status | Meaning |
|:--|:--|
| 504 | The service ran out of time. The problem type names the alert, for example `slot_update_timed_out` |
| 429 | From the gateway: your key is over its rate. Continue in the next minute |

Be careful when repeating a `POST` to invoice-press after a 504: the bookkeeping package behind it treats each post as a new invoice.

## Description files

Most services describe their API in `openapi.yaml`, next to the code. invoice-press and deposit-box use API Blueprint, in `api.apib`. That was confirmed in January 2026: the auditors know how to read those files, and the two APIs rarely change.
