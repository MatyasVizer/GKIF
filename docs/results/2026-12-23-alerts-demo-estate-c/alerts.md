## Knowledge base alerts

**76 alerts: 20 high, 56 medium.** Files without an alert are unverified, not approved.

Scan 1, finished 2026-12-23T13:08:41Z: 130 of 133 entries captured. Not captured: unsupported type 3.

903 doubtful findings are recorded but not listed.

### 1. High: Differs from its declared source

- Where: `wiki/api-reference.md:31`
- Reason: `sample-registration, endpoint: POST /v2/samples/{sampleId}/withdrawal here; no POST /v2/samples/{sampleId}/withdrawal in declared source specimen-services/contracts/sample-registration.openapi.yaml`
- Other side: `specimen-services/contracts/sample-registration.openapi.yaml`
- Finding: `eb06d0fd723d2145`

<details><summary>Both passages</summary>

Here, `wiki/api-reference.md:31`:

```text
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
```

Other side, `specimen-services/contracts/sample-registration.openapi.yaml`:

```text
openapi: 3.0.1
```

</details>

### 2. High: Differs from its declared source

- Where: `wiki/api-reference.md:42`
- Reason: `report-composer, endpoint: GET /v4/reports/{reportId} here; GET /v4/reports/{reportId}/document in declared source report-composer/docs/openapi.json:30`
- Other side: `report-composer/docs/openapi.json:30`
- Finding: `7f4808d60ac8cb03`

<details><summary>Both passages</summary>

Here, `wiki/api-reference.md:42`:

```text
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
```

Other side, `report-composer/docs/openapi.json:30`:

```text
    "/v4/reports/{reportId}/document": {
      "get": {
        "operationId": "getReportComposerEntry",
        "summary": "Return one entry",
        "responses": {
          "200": {
            "description": "Done"
          },
          "504": {
            "description": "Problem document with code REPORT_BUILD_TIMED_OUT"
          }
        }
      }
    }
  }
}
```

</details>

### 3. High: Differs from its declared source

- Where: `wiki/api-reference.md:45`
- Reason: `courier-booking, endpoint: POST /v3/pickups here; POST /v3/pickup-requests in declared source back-office/packages/courier-booking/openapi.yaml:11`
- Other side: `back-office/packages/courier-booking/openapi.yaml:11`
- Finding: `d51482e6703d45e0`

<details><summary>Both passages</summary>

Here, `wiki/api-reference.md:45`:

```text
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
```

Other side, `back-office/packages/courier-booking/openapi.yaml:11`:

```text
  /v3/pickup-requests:
    post:
      operationId: createCourierBookingEntry
      summary: Add an entry
      responses:
        "201":
          description: Done
        "504":
          description: Problem document with code PICKUP_CONFIRM_TIMED_OUT
```

</details>

### 4. High: Differs from its declared source

- Where: `wiki/configuration.md:59`
- Reason: `sample-registration, staging: 24s here; 15s in declared source delivery/apps/sample-registration/values-staging.yaml:4`
- Other side: `delivery/apps/sample-registration/values-staging.yaml:4`
- Finding: `9e03b50bc6f4091d`

<details><summary>Both passages</summary>

Here, `wiki/configuration.md:59`:

```text
| Service | Variable | Production | Staging |
|---|---|---|---|
| [sample-registration](services/sample-registration.md) | `REGISTRATION_TIME_LIMIT` | `8s` | `24s` |
| [tube-tracker](services/tube-tracker.md) | `RACK_SCAN_TIME_LIMIT` | `50s` | – |
| [analyser-bridge](services/analyser-bridge.md) | `INSTRUMENT_RUN_TIME_LIMIT` | `120s` | `180s` |
| [result-store](services/result-store.md) | `RESULT_QUERY_TIMEOUT_MS` | `1500` | `4000` |
| [reference-ranges](services/reference-ranges.md) | `RANGE_LOOKUP_TIMEOUT_MS` | `600` | `1800` |
| [review-queue](services/review-queue.md) | `REVIEW_STEP_TIMEOUT_MS` | `75000` | – |
| [practice-portal](services/practice-portal.md) | `PORTAL_PAGE_TIMEOUT_MS` | `14000` | `36000` |
| [report-composer](services/report-composer.md) | `REPORT_BUILD_TIMEOUT_MS` | `65000` | `150000` |
| [test-billing](services/test-billing.md) | `ACCOUNT_POSTING_TIMEOUT_MS` | `22000` | `45000` |
| [courier-booking](services/courier-booking.md) | `PICKUP_CONFIRM_TIMEOUT_MS` | `28000` | `80000` |
| [reagent-stock](services/reagent-stock.md) | `SHELF_COUNT_TIMEOUT_MS` | `11000` | `33000` |
```

Other side, `delivery/apps/sample-registration/values-staging.yaml:4`:

```text
env:
  REGISTRATION_TIME_LIMIT: 15s
  OUTBOUND_RETRIES: "2"
  RESULT_STORE_URL: http://result-store.clinical.svc:5210
  TEST_BILLING_URL: http://test-billing.ecs.quillhaven.internal:7710
  LOG_LEVEL: debug
```

</details>

### 5. High: Differs from its declared source

- Where: `wiki/configuration.md:61`
- Reason: `analyser-bridge, production: 120s here; 200s in declared source delivery/apps/analyser-bridge/values-production.yaml:4`
- Other side: `delivery/apps/analyser-bridge/values-production.yaml:4`
- Finding: `6695fb22be54d266`

<details><summary>Both passages</summary>

Here, `wiki/configuration.md:61`:

```text
| Service | Variable | Production | Staging |
|---|---|---|---|
| [sample-registration](services/sample-registration.md) | `REGISTRATION_TIME_LIMIT` | `8s` | `24s` |
| [tube-tracker](services/tube-tracker.md) | `RACK_SCAN_TIME_LIMIT` | `50s` | – |
| [analyser-bridge](services/analyser-bridge.md) | `INSTRUMENT_RUN_TIME_LIMIT` | `120s` | `180s` |
| [result-store](services/result-store.md) | `RESULT_QUERY_TIMEOUT_MS` | `1500` | `4000` |
| [reference-ranges](services/reference-ranges.md) | `RANGE_LOOKUP_TIMEOUT_MS` | `600` | `1800` |
| [review-queue](services/review-queue.md) | `REVIEW_STEP_TIMEOUT_MS` | `75000` | – |
| [practice-portal](services/practice-portal.md) | `PORTAL_PAGE_TIMEOUT_MS` | `14000` | `36000` |
| [report-composer](services/report-composer.md) | `REPORT_BUILD_TIMEOUT_MS` | `65000` | `150000` |
| [test-billing](services/test-billing.md) | `ACCOUNT_POSTING_TIMEOUT_MS` | `22000` | `45000` |
| [courier-booking](services/courier-booking.md) | `PICKUP_CONFIRM_TIMEOUT_MS` | `28000` | `80000` |
| [reagent-stock](services/reagent-stock.md) | `SHELF_COUNT_TIMEOUT_MS` | `11000` | `33000` |
```

Other side, `delivery/apps/analyser-bridge/values-production.yaml:4`:

```text
env:
  INSTRUMENT_RUN_TIME_LIMIT: 200s
  OUTBOUND_RETRIES: "0"
  RESULT_STORE_URL: http://result-store.clinical.svc:5210
  REAGENT_STOCK_URL: http://reagent-stock.ecs.quillhaven.internal:7741
  LOG_LEVEL: info
```

</details>

### 6. High: Differs from its declared source

- Where: `wiki/configuration.md:64`
- Reason: `review-queue, config_key: REVIEW_STEP_TIMEOUT_MS here; REVIEW_CASE_TIMEOUT_MS in declared source delivery/apps/review-queue/values-production.yaml:4`
- Other side: `delivery/apps/review-queue/values-production.yaml:4`
- Finding: `8086df05a242dad2`

<details><summary>Both passages</summary>

Here, `wiki/configuration.md:64`:

```text
| Service | Variable | Production | Staging |
|---|---|---|---|
| [sample-registration](services/sample-registration.md) | `REGISTRATION_TIME_LIMIT` | `8s` | `24s` |
| [tube-tracker](services/tube-tracker.md) | `RACK_SCAN_TIME_LIMIT` | `50s` | – |
| [analyser-bridge](services/analyser-bridge.md) | `INSTRUMENT_RUN_TIME_LIMIT` | `120s` | `180s` |
| [result-store](services/result-store.md) | `RESULT_QUERY_TIMEOUT_MS` | `1500` | `4000` |
| [reference-ranges](services/reference-ranges.md) | `RANGE_LOOKUP_TIMEOUT_MS` | `600` | `1800` |
| [review-queue](services/review-queue.md) | `REVIEW_STEP_TIMEOUT_MS` | `75000` | – |
| [practice-portal](services/practice-portal.md) | `PORTAL_PAGE_TIMEOUT_MS` | `14000` | `36000` |
| [report-composer](services/report-composer.md) | `REPORT_BUILD_TIMEOUT_MS` | `65000` | `150000` |
| [test-billing](services/test-billing.md) | `ACCOUNT_POSTING_TIMEOUT_MS` | `22000` | `45000` |
| [courier-booking](services/courier-booking.md) | `PICKUP_CONFIRM_TIMEOUT_MS` | `28000` | `80000` |
| [reagent-stock](services/reagent-stock.md) | `SHELF_COUNT_TIMEOUT_MS` | `11000` | `33000` |
```

Other side, `delivery/apps/review-queue/values-production.yaml:4`:

```text
env:
  REVIEW_CASE_TIMEOUT_MS: "75000"
  OUTBOUND_RETRIES: "3"
  RESULT_STORE_URL: http://result-store.clinical.svc:5210
  REFERENCE_RANGES_URL: http://reference-ranges.clinical.svc:5261
  LOG_LEVEL: info
```

</details>

### 7. High: Differs from its declared source

- Where: `wiki/configuration.md:66`
- Reason: `report-composer, production: 65000 ms here; 90000 ms in declared source delivery/apps/report-composer/values-production.yaml:4`
- Other side: `delivery/apps/report-composer/values-production.yaml:4`
- Finding: `31684bae4e94889d`

<details><summary>Both passages</summary>

Here, `wiki/configuration.md:66`:

```text
| Service | Variable | Production | Staging |
|---|---|---|---|
| [sample-registration](services/sample-registration.md) | `REGISTRATION_TIME_LIMIT` | `8s` | `24s` |
| [tube-tracker](services/tube-tracker.md) | `RACK_SCAN_TIME_LIMIT` | `50s` | – |
| [analyser-bridge](services/analyser-bridge.md) | `INSTRUMENT_RUN_TIME_LIMIT` | `120s` | `180s` |
| [result-store](services/result-store.md) | `RESULT_QUERY_TIMEOUT_MS` | `1500` | `4000` |
| [reference-ranges](services/reference-ranges.md) | `RANGE_LOOKUP_TIMEOUT_MS` | `600` | `1800` |
| [review-queue](services/review-queue.md) | `REVIEW_STEP_TIMEOUT_MS` | `75000` | – |
| [practice-portal](services/practice-portal.md) | `PORTAL_PAGE_TIMEOUT_MS` | `14000` | `36000` |
| [report-composer](services/report-composer.md) | `REPORT_BUILD_TIMEOUT_MS` | `65000` | `150000` |
| [test-billing](services/test-billing.md) | `ACCOUNT_POSTING_TIMEOUT_MS` | `22000` | `45000` |
| [courier-booking](services/courier-booking.md) | `PICKUP_CONFIRM_TIMEOUT_MS` | `28000` | `80000` |
| [reagent-stock](services/reagent-stock.md) | `SHELF_COUNT_TIMEOUT_MS` | `11000` | `33000` |
```

Other side, `delivery/apps/report-composer/values-production.yaml:4`:

```text
env:
  REPORT_BUILD_TIMEOUT_MS: "90000"
  OUTBOUND_RETRIES: "4"
  RESULT_STORE_URL: http://result-store.clinical.svc:5210
  REFERENCE_RANGES_URL: http://reference-ranges.clinical.svc:5261
  LOG_LEVEL: info
```

</details>

### 8. High: Differs from its declared source

- Where: `wiki/limits-and-timeouts.md:92`
- Reason: `tube-tracker, memory per replica: 480 MiB here; 640 MiB in declared source delivery/apps/tube-tracker/values.yaml:16`
- Other side: `delivery/apps/tube-tracker/values.yaml:16`
- Finding: `9bed9b8834c4301a`

<details><summary>Both passages</summary>

Here, `wiki/limits-and-timeouts.md:92`:

```text
| Service | Replicas in production | Replicas in staging | Memory per replica |
|---|---|---|---|
| sample-registration | 6 | 1 | 960 MiB |
| tube-tracker | 2 | – | 480 MiB |
| analyser-bridge | 3 | 1 | 1344 MiB |
| result-store | 5 | 1 | 5120 MiB |
| reference-ranges | 4 | 1 | 352 MiB |
| review-queue | 2 | – | 832 MiB |
| practice-portal | 8 | 1 | 672 MiB |
| report-composer | 3 | 1 | 3072 MiB |
| test-billing | 2 | 1 | 544 MiB |
| courier-booking | 2 | 1 | 416 MiB |
| reagent-stock | 3 | 1 | 288 MiB |
```

Other side, `delivery/apps/tube-tracker/values.yaml:16`:

```text
  limits:
    memory: 640Mi
```

</details>

### 9. High: Differs from its declared source

- Where: `wiki/limits-and-timeouts.md:94`
- Reason: `result-store, memory per replica: 5120 MiB here; 7168 MiB in declared source delivery/apps/result-store/values.yaml:16`
- Other side: `delivery/apps/result-store/values.yaml:16`
- Finding: `4e6956ddf5fa9641`

<details><summary>Both passages</summary>

Here, `wiki/limits-and-timeouts.md:94`:

```text
| Service | Replicas in production | Replicas in staging | Memory per replica |
|---|---|---|---|
| sample-registration | 6 | 1 | 960 MiB |
| tube-tracker | 2 | – | 480 MiB |
| analyser-bridge | 3 | 1 | 1344 MiB |
| result-store | 5 | 1 | 5120 MiB |
| reference-ranges | 4 | 1 | 352 MiB |
| review-queue | 2 | – | 832 MiB |
| practice-portal | 8 | 1 | 672 MiB |
| report-composer | 3 | 1 | 3072 MiB |
| test-billing | 2 | 1 | 544 MiB |
| courier-booking | 2 | 1 | 416 MiB |
| reagent-stock | 3 | 1 | 288 MiB |
```

Other side, `delivery/apps/result-store/values.yaml:16`:

```text
  limits:
    memory: 7168Mi
```

</details>

### 10. High: Differs from its declared source

- Where: `wiki/services/analyser-bridge.md:25`
- Reason: `analyser-bridge, owner: Specimen Desk here; clinical-data in declared source specimen-services/analyser-bridge/catalog-info.yaml:12`
- Other side: `specimen-services/analyser-bridge/catalog-info.yaml:12`
- Finding: `4e353b700e72b054`

<details><summary>Both passages</summary>

Here, `wiki/services/analyser-bridge.md:25`:

```text
| | |
|---|---|
| Owner | Specimen Desk (`specimen-desk`) |
| Code | `specimen-services`, folder `analyser-bridge` (Java 21, Spring Boot) |
| Port | 6140 |
| Version | 5.4.3 |
| Runs on | Kubernetes, 3 replicas in production, 1 in staging |
```

Other side, `specimen-services/analyser-bridge/catalog-info.yaml:12`:

```text
spec:
  type: service
  lifecycle: production
  owner: group:clinical-data
  system: specimen-services
```

</details>

### 11. High: Differs from its declared source

- Where: `wiki/services/analyser-bridge.md:44`
- Reason: `analyser-bridge, request timeout: 120 s here; 200s in declared source delivery/apps/analyser-bridge/values-production.yaml:4`
- Other side: `delivery/apps/analyser-bridge/values-production.yaml:4`
- Finding: `7dccc9ff5591d77b`

<details><summary>Both passages</summary>

Here, `wiki/services/analyser-bridge.md:44`:

```text
| Limit | Value |
|---|---|
| Request timeout | 120 s in production, 180 s in staging (`INSTRUMENT_RUN_TIME_LIMIT`) |
| Rate limit | 3600 requests per minute per client |
| Request body | 25 MiB, the largest on the platform, because instruments may send curves |
| Memory per replica | 1344 MiB |
| Retries on outgoing calls | none |
```

Other side, `delivery/apps/analyser-bridge/values-production.yaml:4`:

```text
env:
  INSTRUMENT_RUN_TIME_LIMIT: 200s
  OUTBOUND_RETRIES: "0"
  RESULT_STORE_URL: http://result-store.clinical.svc:5210
  REAGENT_STOCK_URL: http://reagent-stock.ecs.quillhaven.internal:7741
  LOG_LEVEL: info
```

</details>

### 12. High: Differs from its declared source

- Where: `wiki/services/courier-booking.md:32`
- Reason: `courier-booking, endpoint: POST /v3/pickups here; POST /v3/pickup-requests in declared source back-office/packages/courier-booking/openapi.yaml:11`
- Other side: `back-office/packages/courier-booking/openapi.yaml:11`
- Finding: `5109e7af00e2944c`

<details><summary>Both passages</summary>

Here, `wiki/services/courier-booking.md:32`:

```text
| Call | Effect |
|---|---|
| `POST /v3/pickups` | Book a pickup (201) |
| `GET /v3/pickups/{pickupId}` | Read a pickup (200) |
| `DELETE /v3/pickups/{pickupId}` | Cancel a pickup (204) |
```

Other side, `back-office/packages/courier-booking/openapi.yaml:11`:

```text
  /v3/pickup-requests:
    post:
      operationId: createCourierBookingEntry
      summary: Add an entry
      responses:
        "201":
          description: Done
        "504":
          description: Problem document with code PICKUP_CONFIRM_TIMED_OUT
```

</details>

### 13. High: Differs from its declared source

- Where: `wiki/services/practice-portal.md:57`
- Reason: `practice-portal, dependencies: courier-booking here; no courier-booking in declared source practice-web/catalog-info.yaml`
- Other side: `practice-web/catalog-info.yaml`
- Finding: `ba03f28733580a5e`

<details><summary>Both passages</summary>

Here, `wiki/services/practice-portal.md:57`:

```text
It calls [sample-registration](sample-registration.md), [report-composer](report-composer.md) and [courier-booking](courier-booking.md). No service calls it.
```

Other side, `practice-web/catalog-info.yaml`:

```text
apiVersion: backstage.io/v1alpha1
kind: Component
```

</details>

### 14. High: Differs from its declared source

- Where: `wiki/services/reagent-stock.md:22`
- Reason: `reagent-stock, owner: Site Logistics here; finance-systems in declared source back-office/packages/reagent-stock/catalog-info.yaml:12`
- Other side: `back-office/packages/reagent-stock/catalog-info.yaml:12`
- Finding: `2650063d855416a5`

<details><summary>Both passages</summary>

Here, `wiki/services/reagent-stock.md:22`:

```text
| | |
|---|---|
| Owner | Site Logistics (`site-logistics`) |
| Code | `back-office`, folder `packages/reagent-stock` (TypeScript) |
| Port | 7741 |
| Version | 2026.10.2 |
| Runs on | Amazon ECS, 3 tasks in production, 1 in staging |
```

Other side, `back-office/packages/reagent-stock/catalog-info.yaml:12`:

```text
spec:
  type: service
  lifecycle: production
  owner: group:finance-systems
  system: back-office
```

</details>

### 15. High: Differs from its declared source

- Where: `wiki/services/report-composer.md:36`
- Reason: `report-composer, endpoint: GET /v4/reports/{reportId} here; GET /v4/reports/{reportId}/document in declared source report-composer/docs/openapi.json:30`
- Other side: `report-composer/docs/openapi.json:30`
- Finding: `a8ede0f09aaa5101`

<details><summary>Both passages</summary>

Here, `wiki/services/report-composer.md:36`:

```text
| Call | Effect |
|---|---|
| `POST /v4/reports` | Create a report (201) |
| `GET /v4/reports/{reportId}` | Read a report (200) |
```

Other side, `report-composer/docs/openapi.json:30`:

```text
    "/v4/reports/{reportId}/document": {
      "get": {
        "operationId": "getReportComposerEntry",
        "summary": "Return one entry",
        "responses": {
          "200": {
            "description": "Done"
          },
          "504": {
            "description": "Problem document with code REPORT_BUILD_TIMED_OUT"
          }
        }
      }
    }
  }
}
```

</details>

### 16. High: Differs from its declared source

- Where: `wiki/services/report-composer.md:48`
- Reason: `report-composer, request timeout: 65 s here; 90000 ms in declared source delivery/apps/report-composer/values-production.yaml:4`
- Other side: `delivery/apps/report-composer/values-production.yaml:4`
- Finding: `1cdcea241b6aa8a9`

<details><summary>Both passages</summary>

Here, `wiki/services/report-composer.md:48`:

```text
| Limit | Value |
|---|---|
| Request timeout | 65 s in production, 150 s in staging (`REPORT_BUILD_TIMEOUT_MS`) |
| Rate limit | 420 requests per minute per client |
| Request body | 6 MiB |
| Memory per replica | 3072 MiB |
| Retries on outgoing calls | 4 |
```

Other side, `delivery/apps/report-composer/values-production.yaml:4`:

```text
env:
  REPORT_BUILD_TIMEOUT_MS: "90000"
  OUTBOUND_RETRIES: "4"
  RESULT_STORE_URL: http://result-store.clinical.svc:5210
  REFERENCE_RANGES_URL: http://reference-ranges.clinical.svc:5261
  LOG_LEVEL: info
```

</details>

### 17. High: Differs from its declared source

- Where: `wiki/services/result-store.md:52`
- Reason: `result-store, memory per replica: 5120 MiB here; 7168 MiB in declared source delivery/apps/result-store/values.yaml:16`
- Other side: `delivery/apps/result-store/values.yaml:16`
- Finding: `a5c422c717557d11`

<details><summary>Both passages</summary>

Here, `wiki/services/result-store.md:52`:

```text
| Limit | Value |
|---|---|
| Request timeout | 1500 ms in production, 4000 ms in staging (`RESULT_QUERY_TIMEOUT_MS`) |
| Rate limit | 6600 requests per minute per client |
| Request body | 9 MiB |
| Memory per replica | 5120 MiB |
```

Other side, `delivery/apps/result-store/values.yaml:16`:

```text
  limits:
    memory: 7168Mi
```

</details>

### 18. High: Differs from its declared source

- Where: `wiki/services/sample-registration.md:38`
- Reason: `sample-registration, endpoint: POST /v2/samples/{sampleId}/withdrawal here; no POST /v2/samples/{sampleId}/withdrawal in declared source specimen-services/contracts/sample-registration.openapi.yaml`
- Other side: `specimen-services/contracts/sample-registration.openapi.yaml`
- Finding: `db6f6e0e0d42c7d0`

<details><summary>Both passages</summary>

Here, `wiki/services/sample-registration.md:38`:

```text
| Call | Effect |
|---|---|
| `POST /v2/samples` | Register a sample (201) |
| `GET /v2/samples/{sampleId}` | Read a sample (200) |
| `POST /v2/samples/{sampleId}/withdrawal` | Take a sample back (204); only possible until the first test has begun |
```

Other side, `specimen-services/contracts/sample-registration.openapi.yaml`:

```text
openapi: 3.0.1
```

</details>

### 19. High: Differs from its declared source

- Where: `wiki/services/sample-registration.md:48`
- Reason: `sample-registration, request timeout: 24 s here; 15s in declared source delivery/apps/sample-registration/values-staging.yaml:4`
- Other side: `delivery/apps/sample-registration/values-staging.yaml:4`
- Finding: `eb0854f8a99ac33e`

<details><summary>Both passages</summary>

Here, `wiki/services/sample-registration.md:48`:

```text
| Limit | Value |
|---|---|
| Request timeout | 8 s in production, 24 s in staging (`REGISTRATION_TIME_LIMIT`) |
| Rate limit | 1300 requests per minute per client |
| Request body | 12 MiB |
| Memory per replica | 960 MiB |
| Retries on outgoing calls | 2 |
```

Other side, `delivery/apps/sample-registration/values-staging.yaml:4`:

```text
env:
  REGISTRATION_TIME_LIMIT: 15s
  OUTBOUND_RETRIES: "2"
  RESULT_STORE_URL: http://result-store.clinical.svc:5210
  TEST_BILLING_URL: http://test-billing.ecs.quillhaven.internal:7710
  LOG_LEVEL: debug
```

</details>

### 20. High: Differs from its declared source

- Where: `wiki/services/tube-tracker.md:37`
- Reason: `tube-tracker, memory per replica: 480 MiB here; 640 MiB in declared source delivery/apps/tube-tracker/values.yaml:16`
- Other side: `delivery/apps/tube-tracker/values.yaml:16`
- Finding: `51d47700403dddf4`

<details><summary>Both passages</summary>

Here, `wiki/services/tube-tracker.md:37`:

```text
| Limit | Value |
|---|---|
| Time limit per scan | 50 s in production (`RACK_SCAN_TIME_LIMIT`) |
| Memory per replica | 480 MiB |
| Retries on outgoing calls | 5 |
```

Other side, `delivery/apps/tube-tracker/values.yaml:16`:

```text
  limits:
    memory: 640Mi
```

</details>

### 21. Medium: Two passages disagree

- Where: `engineering-docs/docs/service-catalogue.md:11`
- Reason: `reference ranges port: 5261 here; 5224 in wiki/api-reference.md:36; possible conflict, scope not established`
- Other side: `wiki/api-reference.md:36`
- Finding: `db325f35672e8fb6`

<details><summary>Both passages</summary>

Here, `engineering-docs/docs/service-catalogue.md:11`:

```text
| Service | Port | Version | Repository |
|---|---|---|---|
| analyser-bridge | 6140 | 5.4.3 | specimen-services |
| courier-booking | 7726 | 2026.9.4 | back-office |
| practice-portal | 4300 | 12.6.0 | practice-web |
| reagent-stock | 7741 | 2026.10.2 | back-office |
| reference-ranges | 5261 | 1.28.2 | clinical |
| report-composer | 4415 | 4.0.9 | report-composer |
| result-store | 5210 | 9.1.0 | clinical |
| review-queue | 5238 | 0.17.5 | clinical |
| sample-registration | 6110 | 7.4.0 | specimen-services |
| test-billing | 7710 | 2026.12.0 | back-office |
| tube-tracker | 6125 | 2.16.0 | specimen-services |
```

Other side, `wiki/api-reference.md:36`:

```text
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
```

</details>

### 22. Medium: Two passages disagree

- Where: `report-composer/README.md:20`
- Reason: `outbound retries staging: 4 here; 1 in practice-web/README.md:20; possible conflict, scope not established`
- Other side: `practice-web/README.md:20`
- Finding: `86909f3da1ac91bd`

<details><summary>Both passages</summary>

Here, `report-composer/README.md:20`:

```text
| Variable | Production | Staging |
|---|---|---|
| `REPORT_BUILD_TIMEOUT_MS` | 90000 | 150000 |
| `OUTBOUND_RETRIES` | 4 | 4 |
```

Other side, `practice-web/README.md:20`:

```text
| Variable | Production | Staging |
|---|---|---|
| `PORTAL_PAGE_TIMEOUT_MS` | 14000 | 36000 |
| `OUTBOUND_RETRIES` | 1 | 1 |
```

</details>

### 23. Medium: Two passages disagree

- Where: `report-composer/README.md:20`
- Reason: `outbound retries production: 4 here; 1 in practice-web/README.md:20; possible conflict, scope not established`
- Other side: `practice-web/README.md:20`
- Finding: `c25ecd7950d5ba29`

<details><summary>Both passages</summary>

Here, `report-composer/README.md:20`:

```text
| Variable | Production | Staging |
|---|---|---|
| `REPORT_BUILD_TIMEOUT_MS` | 90000 | 150000 |
| `OUTBOUND_RETRIES` | 4 | 4 |
```

Other side, `practice-web/README.md:20`:

```text
| Variable | Production | Staging |
|---|---|---|
| `PORTAL_PAGE_TIMEOUT_MS` | 14000 | 36000 |
| `OUTBOUND_RETRIES` | 1 | 1 |
```

</details>

### 24. Medium: Differs from its probable source

- Where: `wiki/faq.md:48`
- Reason: `port: 6110 here; 5261 in probable source clinical/src/ReferenceRanges/README.md:9`
- Other side: `clinical/src/ReferenceRanges/README.md:9`
- Finding: `2a421d2378cf5a2a`

<details><summary>Both passages</summary>

Here, `wiki/faq.md:48`:

```text
Call `POST /v2/samples/{sampleId}/withdrawal` on [sample-registration](services/sample-registration.md), port 6110. It works only until the first test has begun. There is no `DELETE`.
```

Other side, `clinical/src/ReferenceRanges/README.md:9`:

```text
The gRPC contract is in `proto/`. The same calls are open to HTTP clients, on port 5261:
```

</details>

### 25. Medium: Differs from its probable source

- Where: `wiki/faq.md:48`
- Reason: `port: 6110 here; 7710 in probable source back-office/packages/test-billing/README.md:9`
- Other side: `back-office/packages/test-billing/README.md:9`
- Finding: `3bc8bd73350f5758`

<details><summary>Both passages</summary>

Here, `wiki/faq.md:48`:

```text
Call `POST /v2/samples/{sampleId}/withdrawal` on [sample-registration](services/sample-registration.md), port 6110. It works only until the first test has begun. There is no `DELETE`.
```

Other side, `back-office/packages/test-billing/README.md:9`:

```text
test-billing listens on port 7710. New entries arrive with `POST /v2/account-lines`, and `GET /v2/account-lines/{lineId}` gives one back. The largest request body it takes is 3 MiB.
```

</details>

### 26. Medium: Differs from its probable source

- Where: `wiki/faq.md:48`
- Reason: `port: 6110 here; 7726 in probable source back-office/packages/courier-booking/README.md:9`
- Other side: `back-office/packages/courier-booking/README.md:9`
- Finding: `50430a992746dd14`

<details><summary>Both passages</summary>

Here, `wiki/faq.md:48`:

```text
Call `POST /v2/samples/{sampleId}/withdrawal` on [sample-registration](services/sample-registration.md), port 6110. It works only until the first test has begun. There is no `DELETE`.
```

Other side, `back-office/packages/courier-booking/README.md:9`:

```text
courier-booking listens on port 7726. New entries arrive with `POST /v3/pickup-requests`, and `GET /v3/pickups/{pickupId}` gives one back. An entry is called off with `DELETE /v3/pickups/{pickupId}`. The largest request body it takes is 2 MiB. The rate limit is 150 req/min.
```

</details>

### 27. Medium: Differs from its probable source

- Where: `wiki/faq.md:48`
- Reason: `port: 6110 here; 4300 in probable source delivery/apps/practice-portal/values.yaml:10`
- Other side: `delivery/apps/practice-portal/values.yaml:10`
- Finding: `9f541957cff8416d`

<details><summary>Both passages</summary>

Here, `wiki/faq.md:48`:

```text
Call `POST /v2/samples/{sampleId}/withdrawal` on [sample-registration](services/sample-registration.md), port 6110. It works only until the first test has begun. There is no `DELETE`.
```

Other side, `delivery/apps/practice-portal/values.yaml:10`:

```text
service:
  type: ClusterIP
  port: 4300
```

</details>

### 28. Medium: Differs from its probable source

- Where: `wiki/faq.md:48`
- Reason: `port: 6110 here; 5210 in probable source clinical/src/ResultStore/README.md:9`
- Other side: `clinical/src/ResultStore/README.md:9`
- Finding: `c5e715e6f9a8c0b0`

<details><summary>Both passages</summary>

Here, `wiki/faq.md:48`:

```text
Call `POST /v2/samples/{sampleId}/withdrawal` on [sample-registration](services/sample-registration.md), port 6110. It works only until the first test has begun. There is no `DELETE`.
```

Other side, `clinical/src/ResultStore/README.md:9`:

```text
The gRPC contract is in `proto/`. The same calls are open to HTTP clients, on port 5210:
```

</details>

### 29. Medium: Differs from its probable source

- Where: `wiki/faq.md:48`
- Reason: `port: 6110 here; 7741 in probable source back-office/packages/reagent-stock/README.md:9`
- Other side: `back-office/packages/reagent-stock/README.md:9`
- Finding: `c7c14042f05e8e5f`

<details><summary>Both passages</summary>

Here, `wiki/faq.md:48`:

```text
Call `POST /v2/samples/{sampleId}/withdrawal` on [sample-registration](services/sample-registration.md), port 6110. It works only until the first test has begun. There is no `DELETE`.
```

Other side, `back-office/packages/reagent-stock/README.md:9`:

```text
reagent-stock listens on port 7741. New entries arrive with `POST /v1/reagent-batches`, and `GET /v1/reagent-batches/{batchId}` gives one back. The rate limit is 540 req/min.
```

</details>

### 30. Medium: Differs from its probable source

- Where: `wiki/faq.md:56`
- Reason: `port: 5238 here; 5261 in probable source clinical/src/ReferenceRanges/README.md:9`
- Other side: `clinical/src/ReferenceRanges/README.md:9`
- Finding: `01f9f6532b3dc949`

<details><summary>Both passages</summary>

Here, `wiki/faq.md:56`:

```text
You do not. Both are workers without an API. Port 5238 of review-queue serves only its health check.
```

Other side, `clinical/src/ReferenceRanges/README.md:9`:

```text
The gRPC contract is in `proto/`. The same calls are open to HTTP clients, on port 5261:
```

</details>

### 31. Medium: Differs from its probable source

- Where: `wiki/faq.md:56`
- Reason: `port: 5238 here; 5210 in probable source clinical/src/ResultStore/README.md:9`
- Other side: `clinical/src/ResultStore/README.md:9`
- Finding: `22793e1d74caf22a`

<details><summary>Both passages</summary>

Here, `wiki/faq.md:56`:

```text
You do not. Both are workers without an API. Port 5238 of review-queue serves only its health check.
```

Other side, `clinical/src/ResultStore/README.md:9`:

```text
The gRPC contract is in `proto/`. The same calls are open to HTTP clients, on port 5210:
```

</details>

### 32. Medium: Differs from its probable source

- Where: `wiki/faq.md:56`
- Reason: `port: 5238 here; 4300 in probable source delivery/apps/practice-portal/values.yaml:10`
- Other side: `delivery/apps/practice-portal/values.yaml:10`
- Finding: `349f7edd6ba44869`

<details><summary>Both passages</summary>

Here, `wiki/faq.md:56`:

```text
You do not. Both are workers without an API. Port 5238 of review-queue serves only its health check.
```

Other side, `delivery/apps/practice-portal/values.yaml:10`:

```text
service:
  type: ClusterIP
  port: 4300
```

</details>

### 33. Medium: Differs from its probable source

- Where: `wiki/faq.md:56`
- Reason: `port: 5238 here; 7726 in probable source back-office/packages/courier-booking/README.md:9`
- Other side: `back-office/packages/courier-booking/README.md:9`
- Finding: `58ff769051e4ec8a`

<details><summary>Both passages</summary>

Here, `wiki/faq.md:56`:

```text
You do not. Both are workers without an API. Port 5238 of review-queue serves only its health check.
```

Other side, `back-office/packages/courier-booking/README.md:9`:

```text
courier-booking listens on port 7726. New entries arrive with `POST /v3/pickup-requests`, and `GET /v3/pickups/{pickupId}` gives one back. An entry is called off with `DELETE /v3/pickups/{pickupId}`. The largest request body it takes is 2 MiB. The rate limit is 150 req/min.
```

</details>

### 34. Medium: Differs from its probable source

- Where: `wiki/faq.md:56`
- Reason: `port: 5238 here; 7741 in probable source back-office/packages/reagent-stock/README.md:9`
- Other side: `back-office/packages/reagent-stock/README.md:9`
- Finding: `5c6c958d71b75e57`

<details><summary>Both passages</summary>

Here, `wiki/faq.md:56`:

```text
You do not. Both are workers without an API. Port 5238 of review-queue serves only its health check.
```

Other side, `back-office/packages/reagent-stock/README.md:9`:

```text
reagent-stock listens on port 7741. New entries arrive with `POST /v1/reagent-batches`, and `GET /v1/reagent-batches/{batchId}` gives one back. The rate limit is 540 req/min.
```

</details>

### 35. Medium: Differs from its probable source

- Where: `wiki/faq.md:56`
- Reason: `port: 5238 here; 7710 in probable source back-office/packages/test-billing/README.md:9`
- Other side: `back-office/packages/test-billing/README.md:9`
- Finding: `6c9a940b0f819abc`

<details><summary>Both passages</summary>

Here, `wiki/faq.md:56`:

```text
You do not. Both are workers without an API. Port 5238 of review-queue serves only its health check.
```

Other side, `back-office/packages/test-billing/README.md:9`:

```text
test-billing listens on port 7710. New entries arrive with `POST /v2/account-lines`, and `GET /v2/account-lines/{lineId}` gives one back. The largest request body it takes is 3 MiB.
```

</details>

### 36. Medium: Differs from its probable source

- Where: `wiki/limits-and-timeouts.md:51`
- Reason: `sample registration staging: 24 s here; 15 s in probable source engineering-docs/docs/timeouts-and-quotas.md:9`
- Other side: `engineering-docs/docs/timeouts-and-quotas.md:9`
- Finding: `e4112d41d4a81780`

<details><summary>Both passages</summary>

Here, `wiki/limits-and-timeouts.md:51`:

```text
| Service | Production | Staging | Retries on outgoing calls |
|---|---|---|---|
| [sample-registration](services/sample-registration.md) | 8 s | 24 s | 2 |
| [tube-tracker](services/tube-tracker.md) | 50 s | not deployed | 5 |
| [analyser-bridge](services/analyser-bridge.md) | 120 s | 180 s | none |
| [result-store](services/result-store.md) | 1500 ms | 4000 ms | makes no calls |
| [reference-ranges](services/reference-ranges.md) | 600 ms | 1800 ms | makes no calls |
| [review-queue](services/review-queue.md) | 75 s | not deployed | 3 |
| [practice-portal](services/practice-portal.md) | 14 s | 36 s | 1 |
| [report-composer](services/report-composer.md) | 65 s | 150 s | 4 |
| [test-billing](services/test-billing.md) | 22 s | 45 s | none |
| [courier-booking](services/courier-booking.md) | 28 s | 80 s | 6 |
| [reagent-stock](services/reagent-stock.md) | 11 s | 33 s | 2 |
```

Other side, `engineering-docs/docs/timeouts-and-quotas.md:9`:

```text
| Service | Timeout in production | Timeout in staging | Variable |
|---|---|---|---|
| sample-registration | 8 s | 15 s | `REGISTRATION_TIME_LIMIT` |
| tube-tracker | 50 s | not deployed | `RACK_SCAN_TIME_LIMIT` |
| analyser-bridge | 200 s | 180 s | `INSTRUMENT_RUN_TIME_LIMIT` |
| result-store | 1500 ms | 4000 ms | `RESULT_QUERY_TIMEOUT_MS` |
| reference-ranges | 600 ms | 1800 ms | `RANGE_LOOKUP_TIMEOUT_MS` |
| review-queue | 75 s | not deployed | `REVIEW_CASE_TIMEOUT_MS` |
| practice-portal | 14 s | 36 s | `PORTAL_PAGE_TIMEOUT_MS` |
| report-composer | 90 s | 150 s | `REPORT_BUILD_TIMEOUT_MS` |
| test-billing | 22 s | 45 s | `ACCOUNT_POSTING_TIMEOUT_MS` |
| courier-booking | 18 s | 80 s | `PICKUP_CONFIRM_TIMEOUT_MS` |
| reagent-stock | 11 s | 33 s | `SHELF_COUNT_TIMEOUT_MS` |
```

</details>

### 37. Medium: Differs from its probable source

- Where: `wiki/limits-and-timeouts.md:53`
- Reason: `analyser bridge production: 120 s here; 200 s in probable source engineering-docs/docs/timeouts-and-quotas.md:11`
- Other side: `engineering-docs/docs/timeouts-and-quotas.md:11`
- Finding: `27dd4fc34b33f383`

<details><summary>Both passages</summary>

Here, `wiki/limits-and-timeouts.md:53`:

```text
| Service | Production | Staging | Retries on outgoing calls |
|---|---|---|---|
| [sample-registration](services/sample-registration.md) | 8 s | 24 s | 2 |
| [tube-tracker](services/tube-tracker.md) | 50 s | not deployed | 5 |
| [analyser-bridge](services/analyser-bridge.md) | 120 s | 180 s | none |
| [result-store](services/result-store.md) | 1500 ms | 4000 ms | makes no calls |
| [reference-ranges](services/reference-ranges.md) | 600 ms | 1800 ms | makes no calls |
| [review-queue](services/review-queue.md) | 75 s | not deployed | 3 |
| [practice-portal](services/practice-portal.md) | 14 s | 36 s | 1 |
| [report-composer](services/report-composer.md) | 65 s | 150 s | 4 |
| [test-billing](services/test-billing.md) | 22 s | 45 s | none |
| [courier-booking](services/courier-booking.md) | 28 s | 80 s | 6 |
| [reagent-stock](services/reagent-stock.md) | 11 s | 33 s | 2 |
```

Other side, `engineering-docs/docs/timeouts-and-quotas.md:11`:

```text
| Service | Timeout in production | Timeout in staging | Variable |
|---|---|---|---|
| sample-registration | 8 s | 15 s | `REGISTRATION_TIME_LIMIT` |
| tube-tracker | 50 s | not deployed | `RACK_SCAN_TIME_LIMIT` |
| analyser-bridge | 200 s | 180 s | `INSTRUMENT_RUN_TIME_LIMIT` |
| result-store | 1500 ms | 4000 ms | `RESULT_QUERY_TIMEOUT_MS` |
| reference-ranges | 600 ms | 1800 ms | `RANGE_LOOKUP_TIMEOUT_MS` |
| review-queue | 75 s | not deployed | `REVIEW_CASE_TIMEOUT_MS` |
| practice-portal | 14 s | 36 s | `PORTAL_PAGE_TIMEOUT_MS` |
| report-composer | 90 s | 150 s | `REPORT_BUILD_TIMEOUT_MS` |
| test-billing | 22 s | 45 s | `ACCOUNT_POSTING_TIMEOUT_MS` |
| courier-booking | 18 s | 80 s | `PICKUP_CONFIRM_TIMEOUT_MS` |
| reagent-stock | 11 s | 33 s | `SHELF_COUNT_TIMEOUT_MS` |
```

</details>

### 38. Medium: Differs from its probable source

- Where: `wiki/limits-and-timeouts.md:58`
- Reason: `report composer production: 65 s here; 90 s in probable source engineering-docs/docs/timeouts-and-quotas.md:16`
- Other side: `engineering-docs/docs/timeouts-and-quotas.md:16`
- Finding: `38b002188e674163`

<details><summary>Both passages</summary>

Here, `wiki/limits-and-timeouts.md:58`:

```text
| Service | Production | Staging | Retries on outgoing calls |
|---|---|---|---|
| [sample-registration](services/sample-registration.md) | 8 s | 24 s | 2 |
| [tube-tracker](services/tube-tracker.md) | 50 s | not deployed | 5 |
| [analyser-bridge](services/analyser-bridge.md) | 120 s | 180 s | none |
| [result-store](services/result-store.md) | 1500 ms | 4000 ms | makes no calls |
| [reference-ranges](services/reference-ranges.md) | 600 ms | 1800 ms | makes no calls |
| [review-queue](services/review-queue.md) | 75 s | not deployed | 3 |
| [practice-portal](services/practice-portal.md) | 14 s | 36 s | 1 |
| [report-composer](services/report-composer.md) | 65 s | 150 s | 4 |
| [test-billing](services/test-billing.md) | 22 s | 45 s | none |
| [courier-booking](services/courier-booking.md) | 28 s | 80 s | 6 |
| [reagent-stock](services/reagent-stock.md) | 11 s | 33 s | 2 |
```

Other side, `engineering-docs/docs/timeouts-and-quotas.md:16`:

```text
| Service | Timeout in production | Timeout in staging | Variable |
|---|---|---|---|
| sample-registration | 8 s | 15 s | `REGISTRATION_TIME_LIMIT` |
| tube-tracker | 50 s | not deployed | `RACK_SCAN_TIME_LIMIT` |
| analyser-bridge | 200 s | 180 s | `INSTRUMENT_RUN_TIME_LIMIT` |
| result-store | 1500 ms | 4000 ms | `RESULT_QUERY_TIMEOUT_MS` |
| reference-ranges | 600 ms | 1800 ms | `RANGE_LOOKUP_TIMEOUT_MS` |
| review-queue | 75 s | not deployed | `REVIEW_CASE_TIMEOUT_MS` |
| practice-portal | 14 s | 36 s | `PORTAL_PAGE_TIMEOUT_MS` |
| report-composer | 90 s | 150 s | `REPORT_BUILD_TIMEOUT_MS` |
| test-billing | 22 s | 45 s | `ACCOUNT_POSTING_TIMEOUT_MS` |
| courier-booking | 18 s | 80 s | `PICKUP_CONFIRM_TIMEOUT_MS` |
| reagent-stock | 11 s | 33 s | `SHELF_COUNT_TIMEOUT_MS` |
```

</details>

### 39. Medium: Differs from its probable source

- Where: `wiki/limits-and-timeouts.md:60`
- Reason: `courier booking production: 28 s here; 18 s in probable source engineering-docs/docs/timeouts-and-quotas.md:18`
- Other side: `engineering-docs/docs/timeouts-and-quotas.md:18`
- Finding: `b8441dd93243717f`

<details><summary>Both passages</summary>

Here, `wiki/limits-and-timeouts.md:60`:

```text
| Service | Production | Staging | Retries on outgoing calls |
|---|---|---|---|
| [sample-registration](services/sample-registration.md) | 8 s | 24 s | 2 |
| [tube-tracker](services/tube-tracker.md) | 50 s | not deployed | 5 |
| [analyser-bridge](services/analyser-bridge.md) | 120 s | 180 s | none |
| [result-store](services/result-store.md) | 1500 ms | 4000 ms | makes no calls |
| [reference-ranges](services/reference-ranges.md) | 600 ms | 1800 ms | makes no calls |
| [review-queue](services/review-queue.md) | 75 s | not deployed | 3 |
| [practice-portal](services/practice-portal.md) | 14 s | 36 s | 1 |
| [report-composer](services/report-composer.md) | 65 s | 150 s | 4 |
| [test-billing](services/test-billing.md) | 22 s | 45 s | none |
| [courier-booking](services/courier-booking.md) | 28 s | 80 s | 6 |
| [reagent-stock](services/reagent-stock.md) | 11 s | 33 s | 2 |
```

Other side, `engineering-docs/docs/timeouts-and-quotas.md:18`:

```text
| Service | Timeout in production | Timeout in staging | Variable |
|---|---|---|---|
| sample-registration | 8 s | 15 s | `REGISTRATION_TIME_LIMIT` |
| tube-tracker | 50 s | not deployed | `RACK_SCAN_TIME_LIMIT` |
| analyser-bridge | 200 s | 180 s | `INSTRUMENT_RUN_TIME_LIMIT` |
| result-store | 1500 ms | 4000 ms | `RESULT_QUERY_TIMEOUT_MS` |
| reference-ranges | 600 ms | 1800 ms | `RANGE_LOOKUP_TIMEOUT_MS` |
| review-queue | 75 s | not deployed | `REVIEW_CASE_TIMEOUT_MS` |
| practice-portal | 14 s | 36 s | `PORTAL_PAGE_TIMEOUT_MS` |
| report-composer | 90 s | 150 s | `REPORT_BUILD_TIMEOUT_MS` |
| test-billing | 22 s | 45 s | `ACCOUNT_POSTING_TIMEOUT_MS` |
| courier-booking | 18 s | 80 s | `PICKUP_CONFIRM_TIMEOUT_MS` |
| reagent-stock | 11 s | 33 s | `SHELF_COUNT_TIMEOUT_MS` |
```

</details>

### 40. Medium: Differs from its probable source

- Where: `wiki/limits-and-timeouts.md:77`
- Reason: `practice portal requests: 2100 here; 2700 req/min in probable source engineering-docs/docs/timeouts-and-quotas.md:29`
- Other side: `engineering-docs/docs/timeouts-and-quotas.md:29`
- Finding: `22b5b77263f37481`

<details><summary>Both passages</summary>

Here, `wiki/limits-and-timeouts.md:77`:

```text
| Service | Requests per minute | Largest request body |
|---|---|---|
| sample-registration | 1300 | 12 MiB |
| analyser-bridge | 3600 | 25 MiB |
| result-store | 6600 | 9 MiB |
| reference-ranges | 8400 | 1 MiB |
| practice-portal | 2100 | 15 MiB |
| report-composer | 420 | 6 MiB |
| test-billing | no limit | 3 MiB |
| courier-booking | 150 | 2 MiB |
| reagent-stock | 540 | none configured |
```

Other side, `engineering-docs/docs/timeouts-and-quotas.md:29`:

```text
- sample-registration: 1300 req/min
- analyser-bridge: 3600 req/min
- result-store: 6600 req/min
- reference-ranges: 8400 req/min
- practice-portal: 2700 req/min
- report-composer: 300 req/min
- test-billing: no quota
- courier-booking: 150 req/min
- reagent-stock: 540 req/min
```

</details>

### 41. Medium: Differs from its probable source

- Where: `wiki/limits-and-timeouts.md:78`
- Reason: `report composer requests: 420 here; 300 req/min in probable source engineering-docs/docs/timeouts-and-quotas.md:30`
- Other side: `engineering-docs/docs/timeouts-and-quotas.md:30`
- Finding: `ed39ad9bdaab12de`

<details><summary>Both passages</summary>

Here, `wiki/limits-and-timeouts.md:78`:

```text
| Service | Requests per minute | Largest request body |
|---|---|---|
| sample-registration | 1300 | 12 MiB |
| analyser-bridge | 3600 | 25 MiB |
| result-store | 6600 | 9 MiB |
| reference-ranges | 8400 | 1 MiB |
| practice-portal | 2100 | 15 MiB |
| report-composer | 420 | 6 MiB |
| test-billing | no limit | 3 MiB |
| courier-booking | 150 | 2 MiB |
| reagent-stock | 540 | none configured |
```

Other side, `engineering-docs/docs/timeouts-and-quotas.md:30`:

```text
- sample-registration: 1300 req/min
- analyser-bridge: 3600 req/min
- result-store: 6600 req/min
- reference-ranges: 8400 req/min
- practice-portal: 2700 req/min
- report-composer: 300 req/min
- test-billing: no quota
- courier-booking: 150 req/min
- reagent-stock: 540 req/min
```

</details>

### 42. Medium: Differs from its probable source

- Where: `wiki/on-call-cheat-sheet.md:55`
- Reason: `analyser-bridge, owner: Specimen Desk here; clinical-data in probable source specimen-services/analyser-bridge/catalog-info.yaml:12`
- Other side: `specimen-services/analyser-bridge/catalog-info.yaml:12`
- Finding: `02207f40e1ecb06a`

<details><summary>Both passages</summary>

Here, `wiki/on-call-cheat-sheet.md:55`:

```text
| Code | Service | Limit in production | Look first at | Team |
|---|---|---|---|---|
| `REGISTRATION_TIMED_OUT` | [sample-registration](services/sample-registration.md) | 8 s | result-store, test-billing | Specimen Desk |
| `RACK_SCAN_TIMED_OUT` | [tube-tracker](services/tube-tracker.md) | 50 s | sample-registration | Specimen Desk |
| `INSTRUMENT_RUN_TIMED_OUT` | [analyser-bridge](services/analyser-bridge.md) | 2 min | result-store, reagent-stock | Specimen Desk |
| `RESULT_QUERY_TIMED_OUT` | [result-store](services/result-store.md) | 1500 ms | its database, the university export | Clinical Data |
| `RANGE_LOOKUP_TIMED_OUT` | [reference-ranges](services/reference-ranges.md) | 600 ms | its database | Clinical Data |
| `REVIEW_STEP_TIMED_OUT` | [review-queue](services/review-queue.md) | 75 s | result-store, reference-ranges | Clinical Data |
| `PORTAL_PAGE_TIMED_OUT` | [practice-portal](services/practice-portal.md) | 14 s | sample-registration, report-composer, courier-booking | Practice Experience |
| `REPORT_BUILD_TIMED_OUT` | [report-composer](services/report-composer.md) | 65 s | result-store, reference-ranges | Practice Experience |
| `ACCOUNT_POSTING_TIMED_OUT` | [test-billing](services/test-billing.md) | 22 s | report-composer | Finance Systems |
| `PICKUP_CONFIRM_TIMED_OUT` | [courier-booking](services/courier-booking.md) | 28 s | sample-registration | Site Logistics |
| `SHELF_COUNT_TIMED_OUT` | [reagent-stock](services/reagent-stock.md) | 11 s | test-billing | Site Logistics |
```

Other side, `specimen-services/analyser-bridge/catalog-info.yaml:12`:

```text
spec:
  type: service
  lifecycle: production
  owner: group:clinical-data
  system: specimen-services
```

</details>

### 43. Medium: Differs from its probable source

- Where: `wiki/on-call-cheat-sheet.md:63`
- Reason: `reagent-stock, owner: Site Logistics here; finance-systems in probable source back-office/packages/reagent-stock/catalog-info.yaml:12`
- Other side: `back-office/packages/reagent-stock/catalog-info.yaml:12`
- Finding: `161b2ebd1453b051`

<details><summary>Both passages</summary>

Here, `wiki/on-call-cheat-sheet.md:63`:

```text
| Code | Service | Limit in production | Look first at | Team |
|---|---|---|---|---|
| `REGISTRATION_TIMED_OUT` | [sample-registration](services/sample-registration.md) | 8 s | result-store, test-billing | Specimen Desk |
| `RACK_SCAN_TIMED_OUT` | [tube-tracker](services/tube-tracker.md) | 50 s | sample-registration | Specimen Desk |
| `INSTRUMENT_RUN_TIMED_OUT` | [analyser-bridge](services/analyser-bridge.md) | 2 min | result-store, reagent-stock | Specimen Desk |
| `RESULT_QUERY_TIMED_OUT` | [result-store](services/result-store.md) | 1500 ms | its database, the university export | Clinical Data |
| `RANGE_LOOKUP_TIMED_OUT` | [reference-ranges](services/reference-ranges.md) | 600 ms | its database | Clinical Data |
| `REVIEW_STEP_TIMED_OUT` | [review-queue](services/review-queue.md) | 75 s | result-store, reference-ranges | Clinical Data |
| `PORTAL_PAGE_TIMED_OUT` | [practice-portal](services/practice-portal.md) | 14 s | sample-registration, report-composer, courier-booking | Practice Experience |
| `REPORT_BUILD_TIMED_OUT` | [report-composer](services/report-composer.md) | 65 s | result-store, reference-ranges | Practice Experience |
| `ACCOUNT_POSTING_TIMED_OUT` | [test-billing](services/test-billing.md) | 22 s | report-composer | Finance Systems |
| `PICKUP_CONFIRM_TIMED_OUT` | [courier-booking](services/courier-booking.md) | 28 s | sample-registration | Site Logistics |
| `SHELF_COUNT_TIMED_OUT` | [reagent-stock](services/reagent-stock.md) | 11 s | test-billing | Site Logistics |
```

Other side, `back-office/packages/reagent-stock/catalog-info.yaml:12`:

```text
spec:
  type: service
  lifecycle: production
  owner: group:finance-systems
  system: back-office
```

</details>

### 44. Medium: Differs from its probable source

- Where: `wiki/ownership-and-contacts.md:18`
- Reason: `owner: Specimen Desk for analyser-bridge here; clinical-data in probable source specimen-services/analyser-bridge/catalog-info.yaml:12`
- Other side: `specimen-services/analyser-bridge/catalog-info.yaml:12`
- Finding: `c8e6ce209a7401c0`

<details><summary>Both passages</summary>

Here, `wiki/ownership-and-contacts.md:18`:

```text
| Team | Group | Field | Services |
|---|---|---|---|
| Specimen Desk | `specimen-desk` | A sample's way from the practice to the instrument | [sample-registration](services/sample-registration.md), [tube-tracker](services/tube-tracker.md), [analyser-bridge](services/analyser-bridge.md) |
| Clinical Data | `clinical-data` | Measured values and the vets' judgement | [result-store](services/result-store.md), [reference-ranges](services/reference-ranges.md), [review-queue](services/review-queue.md) |
| Practice Experience | `practice-experience` | Everything a practice sees | [practice-portal](services/practice-portal.md), [report-composer](services/report-composer.md) |
| Finance Systems | `finance-systems` | Prices, accounts and purchasing | [test-billing](services/test-billing.md) |
| Site Logistics | `site-logistics` | Vans, cool boxes and shelves | [courier-booking](services/courier-booking.md), [reagent-stock](services/reagent-stock.md) |
```

Other side, `specimen-services/analyser-bridge/catalog-info.yaml:12`:

```text
spec:
  type: service
  lifecycle: production
  owner: group:clinical-data
  system: specimen-services
```

</details>

### 45. Medium: Differs from its probable source

- Where: `wiki/ownership-and-contacts.md:22`
- Reason: `owner: Site Logistics for reagent-stock here; finance-systems in probable source back-office/packages/reagent-stock/catalog-info.yaml:12`
- Other side: `back-office/packages/reagent-stock/catalog-info.yaml:12`
- Finding: `6fedec2fbfea374f`

<details><summary>Both passages</summary>

Here, `wiki/ownership-and-contacts.md:22`:

```text
| Team | Group | Field | Services |
|---|---|---|---|
| Specimen Desk | `specimen-desk` | A sample's way from the practice to the instrument | [sample-registration](services/sample-registration.md), [tube-tracker](services/tube-tracker.md), [analyser-bridge](services/analyser-bridge.md) |
| Clinical Data | `clinical-data` | Measured values and the vets' judgement | [result-store](services/result-store.md), [reference-ranges](services/reference-ranges.md), [review-queue](services/review-queue.md) |
| Practice Experience | `practice-experience` | Everything a practice sees | [practice-portal](services/practice-portal.md), [report-composer](services/report-composer.md) |
| Finance Systems | `finance-systems` | Prices, accounts and purchasing | [test-billing](services/test-billing.md) |
| Site Logistics | `site-logistics` | Vans, cool boxes and shelves | [courier-booking](services/courier-booking.md), [reagent-stock](services/reagent-stock.md) |
```

Other side, `back-office/packages/reagent-stock/catalog-info.yaml:12`:

```text
spec:
  type: service
  lifecycle: production
  owner: group:finance-systems
  system: back-office
```

</details>

**31 more alerts are not shown here.** The JSON format lists all.
