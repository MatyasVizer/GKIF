---
title: Configuration
origin: derived
derived_from:
  - repos/delivery/README.md
  - repos/delivery/apps/sample-registration/values.yaml
  - repos/delivery/apps/sample-registration/values-production.yaml
  - repos/delivery/apps/sample-registration/values-staging.yaml
  - repos/delivery/apps/tube-tracker/values-production.yaml
  - repos/delivery/apps/analyser-bridge/values-production.yaml
  - repos/delivery/apps/analyser-bridge/values-staging.yaml
  - repos/delivery/apps/result-store/values-production.yaml
  - repos/delivery/apps/result-store/values-staging.yaml
  - repos/delivery/apps/reference-ranges/values-production.yaml
  - repos/delivery/apps/reference-ranges/values-staging.yaml
  - repos/delivery/apps/review-queue/values-production.yaml
  - repos/delivery/apps/practice-portal/values-production.yaml
  - repos/delivery/apps/report-composer/values-production.yaml
  - repos/delivery/apps/report-composer/values-staging.yaml
  - repos/practice-web/config/production.env
  - repos/practice-web/config/staging.env
  - repos/back-office/README.md
  - repos/back-office/infra/modules/ecs-service/main.tf
  - repos/back-office/infra/production/test-billing.tf
  - repos/back-office/infra/production/courier-booking.tf
  - repos/back-office/infra/production/reagent-stock.tf
  - repos/back-office/infra/staging/test-billing.tf
  - repos/back-office/infra/staging/courier-booking.tf
  - repos/back-office/infra/staging/reagent-stock.tf
  - repos/specimen-services/sample-registration/src/main/java/example/quillhaven/sampleregistration/SampleRegistrationApplication.java
  - repos/specimen-services/tube-tracker/src/main/java/example/quillhaven/tubetracker/TubeTrackerApplication.java
  - repos/specimen-services/analyser-bridge/src/main/java/example/quillhaven/analyserbridge/AnalyserBridgeApplication.java
  - repos/delivery/apps/practice-portal/values.yaml
---

# Configuration

Services read their settings from environment variables. Where you change them depends on where the service runs.

## Where a setting is

| Services | File |
|---|---|
| All on Kubernetes, common to every environment | `delivery/apps/<service>/values.yaml` |
| All on Kubernetes, per environment | `delivery/apps/<service>/values-production.yaml` and `values-staging.yaml` |
| practice-portal, environment variables only | `practice-web/config/production.env` and `staging.env` |
| test-billing, courier-booking, reagent-stock | `back-office/infra/production/<service>.tf` and `infra/staging/<service>.tf` |

On Kubernetes, `values.yaml` holds the image tag, port, memory limit and ingress limits. The environment file holds the replica count and the variables. Argo CD applies a merged change within minutes.

In the back office, everything for one environment is in one Terraform file, built on the shared module `infra/modules/ecs-service`.

tube-tracker and review-queue have no staging file because they are not deployed there.

## Time limits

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

**Mind the unit.** Names ending in `_MS` take a plain number of milliseconds. The three Java services use names ending in `_TIME_LIMIT` and take a duration with a unit, such as `8s`.

The Java services have no default for the time limit. If the variable is missing, they do not start.

## Common variables

| Variable | Meaning |
|---|---|
| `OUTBOUND_RETRIES` | Retries when an outgoing call fails. Not set for result-store and reference-ranges, which call nobody. |
| `LOG_LEVEL` | `info` in production, `debug` in staging |
| `<SERVICE>_URL` | Address of a service this one calls, such as `RESULT_STORE_URL` |

## Rate and body limits

| Platform | Rate limit | Body limit |
|---|---|---|
| Kubernetes | Ingress annotation `nginx.ingress.kubernetes.io/limit-rpm` | Ingress annotation `nginx.ingress.kubernetes.io/proxy-body-size` |
| Amazon ECS | Variable `REQUESTS_PER_MINUTE` | Variable `MAX_REQUEST_BYTES`, in bytes |

test-billing has no `REQUESTS_PER_MINUTE` and reagent-stock has no `MAX_REQUEST_BYTES`. The values are on [limits and timeouts](limits-and-timeouts.md).

## Addresses

| From, to | Pattern | Example |
|---|---|---|
| Kubernetes to Kubernetes | `<service>.<namespace>.svc` | `http://result-store.clinical.svc:5210` |
| ECS to Kubernetes | `<service>.k8s.quillhaven.internal` | `http://sample-registration.k8s.quillhaven.internal:6110` |
| Anywhere to ECS | `<service>.ecs.quillhaven.internal` | `http://test-billing.ecs.quillhaven.internal:7710` |

Keep secrets out of these files; the portal's `.env` files say so explicitly.
