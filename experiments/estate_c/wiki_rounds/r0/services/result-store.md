---
title: Result store
origin: derived
derived_from:
  - repos/clinical/src/ResultStore/README.md
  - repos/clinical/src/ResultStore/catalog-info.yaml
  - repos/clinical/src/ResultStore/ResultStore.csproj
  - repos/clinical/src/ResultStore/Program.cs
  - repos/clinical/proto/result_store.proto
  - repos/delivery/apps/result-store/values.yaml
  - repos/delivery/apps/result-store/values-production.yaml
  - repos/delivery/apps/result-store/values-staging.yaml
  - repos/engineering-docs/runbooks/result-store.md
  - repos/engineering-docs/docs/service-map.md
  - repos/engineering-docs/rfcs/0004-unsigned-results-stay-inside.md
  - repos/engineering-docs/postmortems/2026-03-17-the-quiet-review-queue.md
  - repos/delivery/apps/report-composer/values-production.yaml
---

# Result store

`result-store` keeps the measured values, one sheet per sample. That includes values no vet has checked yet, which is why access to it is restricted.

| | |
|---|---|
| Owner | Clinical Data (`clinical-data`) |
| Code | `clinical`, folder `src/ResultStore` (.NET 8) |
| Port | 5210 |
| Version | 9.1.0 |
| Runs on | Kubernetes, 5 replicas in production, 1 in staging |

## Calling it

The contract is gRPC (`clinical/proto/result_store.proto`, package `quillhaven.clinical.resultstore.v3`). The same calls are available over HTTP.

| gRPC | HTTP | Effect |
|---|---|---|
| `CreateResultSheet` | `POST /v3/result-sheets` | Store a sheet |
| `GetResultSheet` | `GET /v3/result-sheets/{sheet_id}` | Read a sheet |

A call that runs out of time ends with `DEADLINE_EXCEEDED` and the reason `RESULT_QUERY_TIMED_OUT`. The address inside the cluster is `http://result-store.clinical.svc:5210`.

**Revisions.** Sheets are never overwritten; a correction adds a revision. You get the latest *signed* revision unless you explicitly ask for drafts.

## Limits

| Limit | Value |
|---|---|
| Request timeout | 1500 ms in production, 4000 ms in staging (`RESULT_QUERY_TIMEOUT_MS`) |
| Rate limit | 6600 requests per minute per client |
| Request body | 9 MiB |
| Memory per replica | 5120 MiB |

## Dependencies

It calls no other service; only its database stands behind it. It is called by [sample-registration](sample-registration.md), [analyser-bridge](analyser-bridge.md), [review-queue](review-queue.md) and [report-composer](report-composer.md), so trouble here spreads widely.

[practice-portal](practice-portal.md) must not call it. The website once showed a wrong, unchecked value and a dog was treated on it, so practices now see only reports built from signed sheets (RFC 4).

## When it is in trouble

- **`RESULT_QUERY_TIMED_OUT`**: open the database dashboard. Do not raise the limit during the incident.
- **Sheets are slow**: check whether the export to the university is running. If so, stop the export, not the store. The runbook calls it nightly, but since the [March incident](../lessons-from-incidents.md) it runs on Sundays.
- **`RESULT_REVISION_CONFLICT`**: the sheet already has that revision, signed by a vet. The log line names the sheet, the revision and the vet. A restart does not help.

If that does not help, call Clinical Data.
