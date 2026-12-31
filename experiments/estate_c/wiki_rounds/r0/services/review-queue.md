---
title: Review queue
origin: derived
derived_from:
  - repos/clinical/src/ReviewQueue/README.md
  - repos/clinical/src/ReviewQueue/catalog-info.yaml
  - repos/clinical/src/ReviewQueue/ReviewQueue.csproj
  - repos/clinical/src/ReviewQueue/Program.cs
  - repos/delivery/apps/review-queue/values.yaml
  - repos/delivery/apps/review-queue/values-production.yaml
  - repos/engineering-docs/runbooks/review-queue.md
  - repos/engineering-docs/docs/service-map.md
  - repos/engineering-docs/postmortems/2026-03-17-the-quiet-review-queue.md
---

# Review queue

`review-queue` picks out the results that should not be released automatically and presents them to a vet.

| | |
|---|---|
| Owner | Clinical Data (`clinical-data`) |
| Code | `clinical`, folder `src/ReviewQueue` (.NET 8) |
| Port | 5238, health check only |
| Version | 0.17.5 |
| Runs on | Kubernetes, 2 replicas in production, not deployed to staging |

## Calling it

You cannot. It is a worker without an API.

## Limits

| Limit | Value |
|---|---|
| Time limit per step | 75 s in production (`REVIEW_STEP_TIMEOUT_MS`, set to 75000) |
| Memory per replica | 832 MiB |
| Retries on outgoing calls | 3, then the error is logged |

It has no ingress, so there is no rate limit or body limit.

## Dependencies

It calls [result-store](result-store.md) and [reference-ranges](reference-ranges.md). No service calls it. It must not call [courier-booking](courier-booking.md).

## When it is in trouble

- **`REVIEW_STEP_TIMED_OUT`**: a case was put back with a step unfinished. Look for `RESULT_QUERY_TIMED_OUT` in the result-store log; that was the cause in [March 2026](../lessons-from-incidents.md). Do not raise the limit during the incident.
- **`REVIEW_NO_VET_QUALIFIED`**: a case needs a vet for a species and none is signed in. This is about people, not software.
- **Long queue, few vets signed in**: a matter for the lab manager.
- **Long queue, many vets signed in**: a matter for us.

A quiet queue at night is not proof of health. Two slow cases can occupy both replicas, and everything else waits, urgent cases included.

If that does not help, call Clinical Data.

## Good to know

Urgent cases overtake others only within their own species, so a busy night of horses does not delay the cats.
