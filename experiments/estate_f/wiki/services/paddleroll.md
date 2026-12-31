---
title: paddleroll
origin: derived
derived_from:
  - repos/bidding/src/Paddleroll/README.md
  - repos/bidding/src/Paddleroll/Program.cs
  - repos/bidding/src/Paddleroll/appsettings.Production.json
  - repos/bidding/src/Paddleroll/appsettings.Staging.json
  - repos/bidding/openapi/paddleroll.json
  - repos/bidding/infra/paddleroll.production.bicepparam
  - repos/bidding/infra/paddleroll.staging.bicepparam
  - repos/bidding/ownership.yml
  - repos/cloud/apim/paddleroll/policy.xml
  - repos/docs-site/docs/map/who-calls-whom.md
  - repos/docs-site/docs/map/calls-we-do-not-want.md
  - repos/docs-site/docs/on-call/during-the-sale.md
---

# paddleroll

The register of bidders: who may bid, up to what sum, and which paddle number they hold today.

| | |
|---|---|
| Owner | Ochre, `#ochre-help` |
| Version | 5.3.2 (.NET 9) |
| Repository | `bidding`, folder `src/Paddleroll` |
| Address | `http://paddleroll.apps.everscombe.example:9041` |
| Production | 3 replicas, 0.25 CPU and 0.5 GiB each |
| Staging | 1 replica of the same size |

## Calling it

| Request | Effect | Success |
|---|---|---|
| `POST /v1/bidders` | add a bidder | 201 |
| `GET /v1/bidders/{bidderId}` | read a bidder | 200 |
| `GET /healthz` | health check | 200 |

[cratework](cratework.md) must not call paddleroll. A driver needs a delivery address, not a buyer's spending limit.

## Limits

- **Time budget:** 7 s in production, 19 s in staging (`BidderCheckTimeoutSeconds`).
- **Largest body:** 8 MiB.
- **Quota for outside clients:** 950 requests per minute per client.

## Dependencies

It calls none of our other services. [gavel](gavel.md), [wantlist](wantlist.md), [hammerbill](hammerbill.md) and [frontroom](frontroom.md) all call it, so trouble here spreads widely.

## When it is in trouble

**`BidderCheckTimedOut`** (503): a bidder could not be checked in time. As paddleroll calls no other service of ours, look at paddleroll itself or its database.

1. Look at the identity bureau's status page. While the bureau is down, the front desk may admit people it knows by sight and enter them later.
2. If the budget looks wrong, compare `BidderCheckTimeoutSeconds` with what is deployed.
3. Not fixed within an hour: page Ochre.

**`BidderLimitReached`** is a refusal: the bidder has spent the sum agreed for that sale. Leave it alone.

## Good to know

Paddle numbers restart with every sale, so a paddle number identifies a person only together with the sale.

See also: [on-call cheat sheet](../on-call.md), [dependencies](../dependencies.md).
