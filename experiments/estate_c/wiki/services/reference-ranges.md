---
title: Reference ranges
origin: derived
derived_from:
  - repos/clinical/src/ReferenceRanges/README.md
  - repos/clinical/src/ReferenceRanges/catalog-info.yaml
  - repos/clinical/src/ReferenceRanges/ReferenceRanges.csproj
  - repos/clinical/src/ReferenceRanges/Program.cs
  - repos/clinical/proto/reference_ranges.proto
  - repos/delivery/apps/reference-ranges/values.yaml
  - repos/delivery/apps/reference-ranges/values-production.yaml
  - repos/delivery/apps/reference-ranges/values-staging.yaml
  - repos/engineering-docs/runbooks/reference-ranges.md
  - repos/engineering-docs/docs/service-map.md
  - repos/engineering-docs/rfcs/0013-each-service-sets-its-own-body-limit.md
  - repos/delivery/apps/report-composer/values-production.yaml
---

# Reference ranges

`reference-ranges` answers one question: what is a normal value for this species, breed and age?

| | |
|---|---|
| Owner | Clinical Data (`clinical-data`) |
| Code | `clinical`, folder `src/ReferenceRanges` (.NET 8) |
| Port | 5224 |
| Version | 1.28.2 |
| Runs on | Kubernetes, 4 replicas in production, 1 in staging |

## Calling it

The contract is gRPC (`clinical/proto/reference_ranges.proto`, package `quillhaven.clinical.referenceranges.v1`). The same calls are available over HTTP.

| gRPC | HTTP | Effect |
|---|---|---|
| `CreateNormalRange` | `POST /v1/normal-ranges` | Store a range |
| `GetNormalRange` | `GET /v1/normal-ranges/{range_id}` | Read a range |

A call that runs out of time ends with `DEADLINE_EXCEEDED` and the reason `RANGE_LOOKUP_TIMED_OUT`. The address inside the cluster is `http://reference-ranges.clinical.svc:5224`.

If a breed has no range of its own, you get the range of the species **with a remark**. Do not drop the remark: for some breeds, greyhounds above all, the difference matters.

## Limits

| Limit | Value |
|---|---|
| Request timeout | 600 ms in production, 1800 ms in staging (`RANGE_LOOKUP_TIMEOUT_MS`) |
| Rate limit | 8400 requests per minute per client |
| Request body | 1 MiB; tables are text, so RFC 13 keeps it small |
| Memory per replica | 352 MiB |

## Dependencies

It calls no other service; only its database stands behind it. It is called by [review-queue](review-queue.md) and [report-composer](report-composer.md).

## When it is in trouble

- **`RANGE_LOOKUP_TIMED_OUT`**: open the database dashboard. Do not raise the limit during the incident.
- **`RANGE_TABLE_OVERLAP`**: two tables cover the same species. The log line names both; send it to the people who loaded them. A restart does not help.
- **Suddenly every result is abnormal**: a table was probably loaded in the wrong unit. The change log shows who did it. Load the previous table again.

If that does not help, call Clinical Data.
