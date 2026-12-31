---
title: Limits and timeouts
origin: derived
derived_from:
  - repos/engineering-docs/docs/timeouts-and-quotas.md
  - repos/engineering-docs/rfcs/0009-instruments-repeat-the-bridge-does-not.md
  - repos/engineering-docs/rfcs/0013-each-service-sets-its-own-body-limit.md
  - repos/engineering-docs/postmortems/2026-03-17-the-quiet-review-queue.md
  - repos/back-office/packages/test-billing/README.md
  - repos/report-composer/README.md
  - repos/practice-web/config/production.env
  - repos/practice-web/config/staging.env
  - repos/delivery/apps/sample-registration/values.yaml
  - repos/delivery/apps/sample-registration/values-production.yaml
  - repos/delivery/apps/sample-registration/values-staging.yaml
  - repos/delivery/apps/tube-tracker/values.yaml
  - repos/delivery/apps/tube-tracker/values-production.yaml
  - repos/delivery/apps/analyser-bridge/values.yaml
  - repos/delivery/apps/analyser-bridge/values-production.yaml
  - repos/delivery/apps/analyser-bridge/values-staging.yaml
  - repos/delivery/apps/result-store/values.yaml
  - repos/delivery/apps/result-store/values-production.yaml
  - repos/delivery/apps/result-store/values-staging.yaml
  - repos/delivery/apps/reference-ranges/values.yaml
  - repos/delivery/apps/reference-ranges/values-production.yaml
  - repos/delivery/apps/reference-ranges/values-staging.yaml
  - repos/delivery/apps/review-queue/values.yaml
  - repos/delivery/apps/review-queue/values-production.yaml
  - repos/delivery/apps/practice-portal/values.yaml
  - repos/delivery/apps/practice-portal/values-production.yaml
  - repos/delivery/apps/practice-portal/values-staging.yaml
  - repos/delivery/apps/report-composer/values.yaml
  - repos/delivery/apps/report-composer/values-production.yaml
  - repos/delivery/apps/report-composer/values-staging.yaml
  - repos/back-office/infra/production/test-billing.tf
  - repos/back-office/infra/staging/test-billing.tf
  - repos/back-office/infra/production/courier-booking.tf
  - repos/back-office/infra/staging/courier-booking.tf
  - repos/back-office/infra/production/reagent-stock.tf
  - repos/back-office/infra/staging/reagent-stock.tf
---

# Limits and timeouts

All numbers side by side. If this page and a deployment file disagree, the deployment file is right; [configuration](configuration.md) shows where each one is.

## Timeouts and retries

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

Staging is more patient because its database is small. A call that is comfortable in staging can still time out in production.

Two services never retry, for good reason. analyser-bridge leaves repeating to the instruments, since retries once stored a run several times. In test-billing, a line posted twice is charged twice.

## Rate limits and body sizes

Rate limits count per client.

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

tube-tracker and review-queue are workers without an API, so neither limit applies.

Each service sets its own body limit (RFC 13). To raise one, change it in the deployment file and explain why in the pull request.

## Replicas and memory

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

report-composer is large for its size because it draws charts in a headless browser.

## Thinking about a change

- **Multiply timeouts by attempts.** review-queue has 75 s and 3 retries, so one bad step can hold a replica for about five minutes. With 2 replicas, two such cases stop the queue. That happened in [March 2026](lessons-from-incidents.md).
- **Compare with the caller.** The portal gives up after 14 s, while report-composer may work for 65 s. Raising the slower limit does nothing for the page.
- **Not during an incident.** Note what you saw and propose the change the next day.
