---
title: Releases
origin: derived
derived_from:
  - repos/engineering-docs/docs/shipping-a-release.md
  - repos/engineering-docs/docs/service-catalogue.md
  - repos/engineering-docs/runbooks/report-composer.md
  - repos/delivery/README.md
  - repos/delivery/apps/sample-registration/values.yaml
  - repos/back-office/infra/production/test-billing.tf
  - repos/back-office/packages/test-billing/package.json
  - repos/specimen-services/README.md
  - repos/specimen-services/sample-registration/gradle.properties
  - repos/clinical/src/ResultStore/README.md
  - repos/clinical/src/ResultStore/ResultStore.csproj
  - repos/practice-web/package.json
  - repos/report-composer/package.json
---

# Releases

## Steps

1. **Merge.** The pipeline builds the image and deploys it to staging.
2. **Wait 36 hours in staging.** This includes one night of instrument runs, which finds more than the tests do.
3. **Promote** with a pull request: to `delivery` for services on Kubernetes, to `infra/` in `back-office` for the three on ECS.

[tube-tracker](services/tube-tracker.md) and [review-queue](services/review-queue.md) are workers without a staging deployment, so they skip step 2. Their first real test is production, so watch them after promotion.

Argo CD applies a merged change in `delivery` within minutes.

## Changing the version

The version is written in three places. Change all of them in one pull request.

| Place | Where exactly |
|---|---|
| Build file | `gradle.properties` (Java), the `.csproj` file (.NET), `package.json` (TypeScript) |
| Deployment | `image.tag` in `delivery/apps/<service>/values.yaml`, or `image` in the Terraform files of `back-office/infra/` |
| README | The service's own README |

## Current versions

| Service | Version | Repository |
|---|---|---|
| [sample-registration](services/sample-registration.md) | 7.3.1 | `specimen-services` |
| [tube-tracker](services/tube-tracker.md) | 2.16.0 | `specimen-services` |
| [analyser-bridge](services/analyser-bridge.md) | 5.4.3 | `specimen-services` |
| [result-store](services/result-store.md) | 9.1.0 | `clinical` |
| [reference-ranges](services/reference-ranges.md) | 1.28.2 | `clinical` |
| [review-queue](services/review-queue.md) | 0.17.5 | `clinical` |
| [practice-portal](services/practice-portal.md) | 12.6.0 | `practice-web` |
| [report-composer](services/report-composer.md) | 4.0.9 | `report-composer` |
| [test-billing](services/test-billing.md) | 2026.11.1 | `back-office` |
| [courier-booking](services/courier-booking.md) | 2026.9.4 | `back-office` |
| [reagent-stock](services/reagent-stock.md) | 2026.10.2 | `back-office` |

The back office uses version numbers that begin with the year. This table ages with every release; the deployment file is always right.

## Build commands

| Repository | Commands |
|---|---|
| `specimen-services` | `./gradlew build`, before every push |
| `clinical` | `dotnet test`, then `dotnet publish` |
| `practice-web`, `report-composer`, `back-office` packages | `npm run build`, `npm test` |

## Going back

Put the previous image version into the deployment file and merge. The report-composer runbook names one case where this is the right first step: reports with empty charts, caused by fonts missing from the image.
