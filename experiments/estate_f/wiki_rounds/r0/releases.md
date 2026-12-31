---
title: Releases
origin: derived
derived_from:
  - repos/docs-site/docs/routines/releasing.md
  - repos/docs-site/docs/numbers/ports-and-versions.md
  - repos/cloud/README.md
  - repos/catalogue/README.md
  - repos/settlement/README.md
  - repos/frontroom/README.md
  - repos/frontroom/package.json
  - repos/bidding/src/Gavel/Gavel.csproj
  - repos/bidding/infra/gavel.production.bicepparam
  - repos/catalogue/lotbook/pom.xml
  - repos/consignment/consigndesk/build.sbt
---

# Releases

## Steps

1. **Raise the version** in the build file and in the `image` line of the deployment files, for staging and production.
2. **Put it on staging** and have somebody from the saleroom click through it. [provena](services/provena.md) and [wantlist](services/wantlist.md) have no staging copy; run them against a copy of last month's lots.
3. **Put it into production** on a day without a sale.
4. **Correct the documentation.** A release without its pages is not finished.

## Quiet period

Nothing is released in the last **18 hours before a sale**. The quiet period ends when the last lot is sold.

## Files to change

| Services | Version in | Image in |
|---|---|---|
| gavel, paddleroll, wantlist, hammerbill, sellerpay | `<Version>` in the `.csproj` | `infra/<service>.<environment>.bicepparam` |
| lotbook, guideprice, provena | `<version>` in `pom.xml` | `<service>/infra/<environment>.bicepparam` |
| consigndesk, cratework | `version` in `build.sbt` | `<service>/infra/<environment>.bicepparam` |
| frontroom | `version` in `package.json` | `fly.production.toml`, `fly.staging.toml` |

In `pom.xml`, change the version of the project, not that of the Spring Boot parent.

## Building and publishing

| Repository | Command |
|---|---|
| `catalogue` | `mvn package` in the service's folder |
| `settlement` | `dotnet build` in the root builds both services |
| `frontroom` | build with `npm run build`, publish with `flyctl deploy --config fly.production.toml` |

The sources give no build command for `bidding` and `consignment`, and no command for publishing the Azure services. Ask the [owning team](ownership.md). They describe no rollback procedure either.

API Management policies are published separately: merge to `main` in `cloud` and the pipeline does the rest.

Testing sellerpay? The bank's practice system closes at six in the evening.

## Current versions

| Service | Version | Service | Version |
|---|---|---|---|
| gavel | 11.2.4 | consigndesk | 4.9.1 |
| paddleroll | 5.3.2 | cratework | 2.6.4 |
| wantlist | 0.8.6 | hammerbill | 8.1.0 |
| lotbook | 7.0.5 | sellerpay | 2.9.7 |
| guideprice | 3.15.1 | frontroom | 21.4.3 |
| provena | 0.27.0 | | |

See also: [configuration](configuration.md), [on-call cheat sheet](on-call.md#before-a-sale).
