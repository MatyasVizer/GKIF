# Timeouts and quotas

The deployment files decide. This page is for planning and for arguments.

## Request timeouts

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

The database in staging is a small one, which is why most values are higher there.

## Rate limits per client

- sample-registration: 1300 req/min
- analyser-bridge: 3600 req/min
- result-store: 6600 req/min
- reference-ranges: 8400 req/min
- practice-portal: 2700 req/min
- report-composer: 300 req/min
- test-billing: no quota
- courier-booking: 150 req/min
- reagent-stock: 540 req/min
