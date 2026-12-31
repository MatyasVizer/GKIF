---
title: API reference
origin: derived
derived_from:
  - repos/specimen-services/contracts/sample-registration.openapi.yaml
  - repos/specimen-services/contracts/analyser-bridge.openapi.yaml
  - repos/specimen-services/sample-registration/README.md
  - repos/clinical/proto/result_store.proto
  - repos/clinical/proto/reference_ranges.proto
  - repos/clinical/src/ResultStore/README.md
  - repos/clinical/src/ReferenceRanges/README.md
  - repos/clinical/src/ReviewQueue/README.md
  - repos/practice-web/docs/openapi.json
  - repos/report-composer/docs/openapi.json
  - repos/back-office/packages/test-billing/openapi.yaml
  - repos/back-office/packages/courier-booking/openapi.yaml
  - repos/back-office/packages/reagent-stock/openapi.yaml
  - repos/specimen-services/tube-tracker/catalog-info.yaml
---

# API reference

Nine services have an API. [tube-tracker](services/tube-tracker.md) and [review-queue](services/review-queue.md) are workers and have none.

## Endpoints

| Service | Port | Method and path | Purpose | Success |
|---|---|---|---|---|
| [sample-registration](services/sample-registration.md) | 6110 | `POST /v2/samples` | Register a sample | 201 |
| | | `GET /v2/samples/{sampleId}` | Read a sample | 200 |
| | | `POST /v2/samples/{sampleId}/withdrawal` | Take a sample back before testing begins | 204 |
| [analyser-bridge](services/analyser-bridge.md) | 6140 | `POST /v5/instrument-runs` | Deliver a run | 201 |
| | | `GET /v5/instrument-runs/{runId}` | Read a run | 200 |
| [result-store](services/result-store.md) | 5210 | `POST /v3/result-sheets` | Store a sheet | see contract |
| | | `GET /v3/result-sheets/{sheet_id}` | Read a sheet | see contract |
| [reference-ranges](services/reference-ranges.md) | 5224 | `POST /v1/normal-ranges` | Store a range | see contract |
| | | `GET /v1/normal-ranges/{range_id}` | Read a range | see contract |
| [practice-portal](services/practice-portal.md) | 4300 | `POST /v1/practice-sessions` | Open a session | 201 |
| | | `GET /v1/practice-sessions/{sessionId}` | Read a session | 200 |
| | | `DELETE /v1/practice-sessions/{sessionId}` | Close a session | 204 |
| [report-composer](services/report-composer.md) | 4415 | `POST /v4/reports` | Create a report | 201 |
| | | `GET /v4/reports/{reportId}` | Read a report | 200 |
| [test-billing](services/test-billing.md) | 7710 | `POST /v2/account-lines` | Add a line | 201 |
| | | `GET /v2/account-lines/{lineId}` | Read a line | 200 |
| [courier-booking](services/courier-booking.md) | 7726 | `POST /v3/pickups` | Book a pickup | 201 |
| | | `GET /v3/pickups/{pickupId}` | Read a pickup | 200 |
| | | `DELETE /v3/pickups/{pickupId}` | Cancel a pickup | 204 |
| [reagent-stock](services/reagent-stock.md) | 7741 | `POST /v1/reagent-batches` | Add a batch | 201 |
| | | `GET /v1/reagent-batches/{batchId}` | Read a batch | 200 |

The version in the path belongs to the API, not to the release: result-store 9.1.0 serves `/v3`.

## gRPC

result-store and reference-ranges are defined in gRPC and offer the same calls over HTTP on the same port.

| Service | Package | Calls |
|---|---|---|
| `ResultStore` | `quillhaven.clinical.resultstore.v3` | `CreateResultSheet`, `GetResultSheet` |
| `ReferenceRanges` | `quillhaven.clinical.referenceranges.v1` | `CreateNormalRange`, `GetNormalRange` |

`ResultSheet` has the fields `sheet_id`, `species` and `test_code`; `NormalRange` has `range_id`, `species` and `test_code`.

## When a call takes too long

| Kind of API | What you get |
|---|---|
| OpenAPI services | Status 504 and a problem document with the service's code |
| gRPC services | `DEADLINE_EXCEEDED` with the service's code as the reason |

| Service | Code |
|---|---|
| sample-registration | `REGISTRATION_TIMED_OUT` |
| analyser-bridge | `INSTRUMENT_RUN_TIMED_OUT` |
| result-store | `RESULT_QUERY_TIMED_OUT` |
| reference-ranges | `RANGE_LOOKUP_TIMED_OUT` |
| practice-portal | `PORTAL_PAGE_TIMED_OUT` |
| report-composer | `REPORT_BUILD_TIMED_OUT` |
| test-billing | `ACCOUNT_POSTING_TIMED_OUT` |
| courier-booking | `PICKUP_CONFIRM_TIMED_OUT` |
| reagent-stock | `SHELF_COUNT_TIMED_OUT` |

Codes for refused requests are on the [on-call cheat sheet](on-call-cheat-sheet.md#the-request-was-refused).

## Where the contracts are

| Service | File |
|---|---|
| sample-registration, analyser-bridge | `specimen-services/contracts/*.openapi.yaml` |
| result-store, reference-ranges | `clinical/proto/*.proto` |
| practice-portal | `practice-web/docs/openapi.json` |
| report-composer | `report-composer/docs/openapi.json` |
| test-billing, courier-booking, reagent-stock | `back-office/packages/<service>/openapi.yaml` |

Before you add a call to another service, check that it is [allowed](service-dependencies.md#forbidden-calls) and look at the [rate limits](limits-and-timeouts.md#rate-limits-and-body-sizes).
