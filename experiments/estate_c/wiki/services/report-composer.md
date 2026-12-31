---
title: Report composer
origin: derived
derived_from:
  - repos/report-composer/README.md
  - repos/report-composer/catalog-info.yaml
  - repos/report-composer/docs/openapi.json
  - repos/report-composer/src/main.ts
  - repos/delivery/apps/report-composer/values.yaml
  - repos/delivery/apps/report-composer/values-production.yaml
  - repos/delivery/apps/report-composer/values-staging.yaml
  - repos/practice-web/config/production.env
  - repos/back-office/infra/production/test-billing.tf
  - repos/engineering-docs/runbooks/report-composer.md
  - repos/engineering-docs/docs/service-map.md
  - repos/engineering-docs/rfcs/0004-unsigned-results-stay-inside.md
---

# Report composer

`report-composer` produces the PDF sent to a practice: the measured values, the normal range next to each, and the vet's comment.

| | |
|---|---|
| Owner | Practice Experience (`practice-experience`) |
| Code | `report-composer` (TypeScript) |
| Port | 4415 |
| Version | 4.0.9 |
| Runs on | Kubernetes, 3 replicas in production, 1 in staging |

## Calling it

| Call | Effect |
|---|---|
| `POST /v4/reports` | Create a report (201) |
| `GET /v4/reports/{reportId}` | Read a report (200) |

A call that runs out of time returns 504 with the code `REPORT_BUILD_TIMED_OUT`.

Inside the cluster the address is `http://report-composer.report-composer.svc:4415`. From ECS it is `http://report-composer.k8s.quillhaven.internal:4415`.

A report can be built only from a signed sheet. An unsigned one is refused with `REPORT_SHEET_UNSIGNED`.

## Limits

| Limit | Value |
|---|---|
| Request timeout | 65 s in production, 150 s in staging (`REPORT_BUILD_TIMEOUT_MS`) |
| Rate limit | 420 requests per minute per client |
| Request body | 6 MiB |
| Memory per replica | 3072 MiB |
| Retries on outgoing calls | 4 |

The memory is needed because charts are drawn in a headless browser.

## Dependencies

It calls [result-store](result-store.md) and [reference-ranges](reference-ranges.md). It is called by [practice-portal](practice-portal.md) and [test-billing](test-billing.md).

## When it is in trouble

- **`REPORT_BUILD_TIMED_OUT`**: the log line says in which section the build stopped. Check result-store and reference-ranges first, and do not raise the limit during the incident.
- **`REPORT_SHEET_UNSIGNED`**: the sheet named in the log line has no signature. The refusal is intended; a vet has to sign.
- **Charts are empty**: fonts are missing from the image. Go back to the previous image and tell the owners.

If that does not help, call Practice Experience.
