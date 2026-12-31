---
title: Configuration
origin: derived
derived_from:
  - repos/bidding/src/Gavel/appsettings.Production.json
  - repos/bidding/src/Gavel/appsettings.Staging.json
  - repos/bidding/src/Wantlist/appsettings.Production.json
  - repos/bidding/infra/gavel.production.bicepparam
  - repos/catalogue/lotbook/src/main/resources/application.yml
  - repos/catalogue/lotbook/infra/production.bicepparam
  - repos/catalogue/provena/src/main/resources/application.yml
  - repos/consignment/cratework/src/main/resources/production.conf
  - repos/consignment/cratework/infra/production.bicepparam
  - repos/settlement/src/Hammerbill/appsettings.Production.json
  - repos/settlement/src/Sellerpay/appsettings.Production.json
  - repos/frontroom/src/config/production.ts
  - repos/frontroom/src/server.ts
  - repos/frontroom/fly.production.toml
  - repos/cloud/README.md
  - repos/cloud/bicep/container-app.bicep
  - repos/cloud/apim/gavel/policy.xml
  - repos/docs-site/docs/numbers/time-budgets.md
  - repos/docs-site/docs/routines/records-and-secrets.md
---

# Configuration

## Where settings live

| Services | Settings file | Environment chosen by |
|---|---|---|
| gavel, paddleroll, wantlist, hammerbill, sellerpay | `src/<Service>/appsettings.<Environment>.json` | `DOTNET_ENVIRONMENT` (`Production`, `Staging`) |
| lotbook, guideprice, provena | `<service>/src/main/resources/application.yml`, one section per profile | `SPRING_PROFILES_ACTIVE` (`production`, `staging`) |
| consigndesk, cratework | `<service>/src/main/resources/<environment>.conf` | `CONFIG_RESOURCE` (`production.conf`, `staging.conf`) |
| frontroom | `src/config/<environment>.ts` | `SITE_ENVIRONMENT` (`production`, `staging`; staging if unset) |

provena and wantlist have production settings only.

## Service settings

| Service | Time budget | Retries |
|---|---|---|
| gavel | `Gavel:BidAcceptTimeoutMs` (milliseconds) | – |
| paddleroll | `Paddleroll:BidderCheckTimeoutSeconds` | – |
| wantlist | `Wantlist:AlertRunTimeoutSeconds` | `Wantlist:MaxRetries` = 5 |
| lotbook | `lotbook.lotQueryTimeoutSeconds` | – |
| guideprice | `guideprice.comparisonTimeoutSeconds` | – |
| provena | `provena.registerSearchTimeoutSeconds` | `provena.maxRetries` = 3 |
| consigndesk | `consigndesk.consignmentSaveTimeoutSeconds` | – |
| cratework | `cratework.carrierOfferTimeoutSeconds` | `cratework.maxRetries` = 3 |
| hammerbill | `Hammerbill:InvoiceIssueTimeoutSeconds` | `Hammerbill:MaxRetries` = 4 |
| sellerpay | `Sellerpay:BankTransferTimeoutSeconds` | `Sellerpay:MaxRetries` = 0; keep it at 0 |
| frontroom | `upstreamAnswerTimeoutSeconds` | `maxRetries` = 2 |

The values per environment are in [limits and timeouts](limits-and-timeouts.md#time-budgets).

## Body size, port and upstreams

| Stack | Body limit | Port | Upstream addresses |
|---|---|---|---|
| .NET | `Kestrel:Limits:MaxRequestBodySize`, in bytes | `Kestrel:Endpoints:Http:Url` | `Upstreams` |
| Spring Boot | `spring.servlet.multipart.max-file-size` and `max-request-size` | `server.port` | `upstreams` |
| Play | `play.http.parser.maxDiskBuffer` | `play.server.http.port` | `upstreams` |
| frontroom | `bodyLimit` in `src/server.ts`, in code rather than config | `port` | `upstreams` |

A port appears both in the settings and in the deployment file (`targetPort`, or `internal_port` on Fly.io). Change both together.

The .NET and Spring Boot services log at information level in production and, where they have a staging copy, at debug level there.

## Deployment files

- **Azure:** `*.production.bicepparam` and `*.staging.bicepparam` in the repository's or service's `infra/` folder set image, port, replicas, CPU, memory and environment variables. They use version `v4` of the shared module `bicep/container-app`, which lives in `cloud`. The module sets minimum and maximum replicas to the same number.
- **Fly.io:** `fly.production.toml` and `fly.staging.toml` in `frontroom`.

## API Management policies

Each public API has a policy at `apim/<service>/policy.xml` in the `cloud` repository. It holds the backend address and the quota per client (`rate-limit-by-key`). Merge to `main`, and the pipeline puts it in place within minutes.

## Secrets

Secrets are kept in Key Vault and replaced after 120 days; the vault reminds the team in time. Never put one into a settings file.

See also: [releases](releases.md).
