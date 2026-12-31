---
title: Platform overview
origin: derived
derived_from:
  - repos/docs-site/docs/index.md
  - repos/docs-site/docs/map/who-calls-whom.md
  - repos/docs-site/docs/map/workspace.dsl
  - repos/docs-site/docs/numbers/ports-and-versions.md
  - repos/docs-site/docs/numbers/capacity.md
  - repos/docs-site/docs/teams.md
  - repos/docs-site/docs/why/the-site-lives-elsewhere.md
  - repos/cloud/README.md
  - repos/cloud/bicep/container-app.bicep
  - repos/catalogue/README.md
  - repos/settlement/README.md
  - repos/bidding/src/Gavel/Gavel.csproj
  - repos/consignment/consigndesk/build.sbt
  - repos/frontroom/package.json
---

# Platform overview

Everscombe Auction Rooms runs eleven services, owned by five teams. Together they follow an object through the house: it is handed in, estimated, checked, catalogued, sold, invoiced, paid out and driven away.

## The services

| Stage | Service | What it does | Team | Port |
|---|---|---|---|---|
| Before the sale | [consigndesk](services/consigndesk.md) | records what sellers hand in | Umber | 9060 |
| | [guideprice](services/guideprice.md) | suggests estimates | Indigo | 9051 |
| | [provena](services/provena.md) | searches stolen-art registers | Indigo | 9052 |
| | [lotbook](services/lotbook.md) | holds the catalogue | Indigo | 9050 |
| During the sale | [gavel](services/gavel.md) | takes and orders bids | Ochre | 9040 |
| | [paddleroll](services/paddleroll.md) | knows who may bid, and how much | Ochre | 9041 |
| | [wantlist](services/wantlist.md) | alerts collectors to new lots | Ochre | 9042 |
| | [frontroom](services/frontroom.md) | the public website | Madder | 3300 |
| After the hammer | [hammerbill](services/hammerbill.md) | invoices buyers | Viridian | 9070 |
| | [sellerpay](services/sellerpay.md) | pays sellers | Viridian | 9071 |
| | [cratework](services/cratework.md) | arranges shipping | Umber | 9061 |

provena and wantlist are background workers without an API. They run in production only.

## Where things run

- **Azure Container Apps** hosts ten services, in the environments `everscombe-production` and `everscombe-staging`. All use one shared Bicep module, which fixes the number of replicas (there is no autoscaling) and keeps ingress internal.
- **Fly.io** hosts frontroom, close to bidders on three continents. A WireGuard tunnel links it to Azure.
- **API Management** sits in front of the eight services that outside clients may call, and applies a [quota per client](limits-and-timeouts.md#client-quotas). Our own services call each other directly.

## The repositories

| Repository | Contents | Technology |
|---|---|---|
| `bidding` | gavel, paddleroll, wantlist | .NET 9 |
| `catalogue` | lotbook, guideprice, provena | Spring Boot, Java 21 |
| `consignment` | consigndesk, cratework | Play, Scala 3 |
| `settlement` | hammerbill, sellerpay | .NET 9 |
| `frontroom` | the website | TypeScript, Fastify, React |
| `cloud` | shared Bicep module, API Management policies | Bicep, XML |
| `docs-site` | the shared documentation site | MkDocs |

## Conventions

- **Time budgets.** Each service stops when its budget is used up, answers 503 and logs a code ending in `TimedOut`. Any other code is a refusal, which means the service did its job.
- **Ports.** A new service takes the next free number of its repository. Numbers of retired services are never reused.
- **Forbidden calls.** Some calls are possible but [not allowed](dependencies.md#forbidden-calls). Reviewers send them back.

## Where to go next

- Something is broken: [on-call cheat sheet](on-call.md)
- I need a number: [limits and timeouts](limits-and-timeouts.md), [configuration](configuration.md)
- I want to call a service: [API reference](api-reference.md)
- What depends on what: [service dependencies](dependencies.md)
- Whom do I ask: [ownership and contacts](ownership.md)
- I am about to ship: [releases](releases.md)
- What went wrong before: [lessons from incidents](incidents.md)
- Quick answers: [FAQ](faq.md)
