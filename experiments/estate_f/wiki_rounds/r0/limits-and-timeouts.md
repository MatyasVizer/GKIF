---
title: Limits and timeouts
origin: derived
derived_from:
  - repos/docs-site/docs/numbers/time-budgets.md
  - repos/docs-site/docs/numbers/capacity.md
  - repos/docs-site/docs/map/who-calls-whom.md
  - repos/docs-site/docs/routines/records-and-secrets.md
  - repos/cloud/README.md
  - repos/cloud/apim/gavel/policy.xml
  - repos/cloud/bicep/container-app.bicep
  - repos/bidding/src/Wantlist/README.md
  - repos/catalogue/provena/README.md
  - repos/consignment/cratework/README.md
  - repos/settlement/README.md
  - repos/frontroom/README.md
---

# Limits and timeouts

## Time budgets

When a service has used up its budget it stops, answers 503 and logs the code shown.

| Service | Production | Staging | Setting | Code |
|---|---|---|---|---|
| [gavel](services/gavel.md) | 1200 ms | 3500 ms | `BidAcceptTimeoutMs` | `BidAcceptTimedOut` |
| [paddleroll](services/paddleroll.md) | 7 s | 19 s | `BidderCheckTimeoutSeconds` | `BidderCheckTimedOut` |
| [wantlist](services/wantlist.md) | 150 s | does not run | `AlertRunTimeoutSeconds` | `AlertRunTimedOut` |
| [lotbook](services/lotbook.md) | 4 s | 11 s | `lotQueryTimeoutSeconds` | `LotQueryTimedOut` |
| [guideprice](services/guideprice.md) | 24 s | 70 s | `comparisonTimeoutSeconds` | `ComparisonTimedOut` |
| [provena](services/provena.md) | 95 s | does not run | `registerSearchTimeoutSeconds` | `RegisterSearchTimedOut` |
| [consigndesk](services/consigndesk.md) | 16 s | 42 s | `consignmentSaveTimeoutSeconds` | `ConsignmentSaveTimedOut` |
| [cratework](services/cratework.md) | 32 s | 85 s | `carrierOfferTimeoutSeconds` | `CarrierOfferTimedOut` |
| [hammerbill](services/hammerbill.md) | 13 s | 34 s | `InvoiceIssueTimeoutSeconds` | `InvoiceIssueTimedOut` |
| [sellerpay](services/sellerpay.md) | 48 s | 110 s | `BankTransferTimeoutSeconds` | `BankTransferTimedOut` |
| [frontroom](services/frontroom.md) | 10 s | 27 s | `upstreamAnswerTimeoutSeconds` | `UpstreamAnswerTimedOut` |

Staging budgets are longer because the test database is small. A request that passes in staging can therefore still time out in production.

A caller's budget is sometimes shorter than that of the service it calls. gavel (1200 ms) calls lotbook (4 s) and paddleroll (7 s); lotbook (4 s) and consigndesk (16 s) call guideprice (24 s). In those cases the caller can time out first, while the slow service has logged nothing yet.

## Retries

| Service | Retries after a failed call |
|---|---|
| wantlist | up to 5 |
| hammerbill | up to 4 |
| provena | up to 3 |
| cratework | up to 3 |
| frontroom | up to 2 |
| sellerpay | none, on purpose: a repeated bank transfer could pay twice |

Pauses grow between attempts. The sources state no retry behaviour for gavel, lotbook and consigndesk. paddleroll and guideprice call no other service.

## Request size and capacity

| Service | Largest body | Production replicas | Memory per replica |
|---|---|---|---|
| gavel | 1 MiB | 8 | 3 GiB |
| paddleroll | 8 MiB | 3 | 0.5 GiB |
| wantlist | takes none | 2 | 0.5 GiB |
| lotbook | 24 MiB | 5 | 2.5 GiB |
| guideprice | 16 MiB | 2 | 1.5 GiB |
| provena | takes none | 2 | 2 GiB |
| consigndesk | 30 MiB | 3 | 1 GiB |
| cratework | 5 MiB | 2 | 0.5 GiB |
| hammerbill | 2 MiB | 2 | 1 GiB |
| sellerpay | 3 MiB | 2 | 1 GiB |
| frontroom | 4 MiB | 6 | 1 GiB |

Staging has one replica of each service, except provena and wantlist, which are not there at all. A replica that wants more than its memory is restarted. In Azure the replica count is fixed, so load does not add replicas. Memory is ordered in steps of 0.5 GiB.

## Client quotas

API Management limits each outside client. A client is a subscription key; a request without one is counted by IP address. Calls between our own services go direct and are not counted.

| API | Requests per minute |
|---|---|
| gavel | 7,800 |
| lotbook | 4,400 |
| frontroom | 3,400 |
| paddleroll | 950 |
| hammerbill | 680 |
| guideprice | 420 |
| consigndesk | 360 |
| cratework | 270 |

sellerpay has no quota, because only the accounts department can reach it. provena and wantlist have no API. To change a quota, see [configuration](configuration.md#api-management-policies).

## Other periods

| What | Value |
|---|---|
| Bid records kept | 800 days |
| Secrets replaced | after 120 days |
| No releases before a sale | last 18 hours |
| Warm-up before the first lot | 40 minutes |

The last two are explained under [releases](releases.md) and in the [on-call cheat sheet](on-call.md#before-a-sale).
