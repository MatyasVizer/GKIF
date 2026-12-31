---
title: gavel
origin: derived
derived_from:
  - repos/bidding/src/Gavel/README.md
  - repos/bidding/src/Gavel/Program.cs
  - repos/bidding/src/Gavel/appsettings.Production.json
  - repos/bidding/src/Gavel/appsettings.Staging.json
  - repos/bidding/openapi/gavel.json
  - repos/bidding/infra/gavel.production.bicepparam
  - repos/bidding/infra/gavel.staging.bicepparam
  - repos/bidding/ownership.yml
  - repos/cloud/apim/gavel/policy.xml
  - repos/docs-site/docs/map/who-calls-whom.md
  - repos/docs-site/docs/map/calls-we-do-not-want.md
  - repos/docs-site/docs/on-call/during-the-sale.md
  - repos/docs-site/docs/routines/records-and-secrets.md
  - repos/docs-site/docs/write-ups/2026-06-11-the-clock-that-would-not-sell.md
---

# gavel

The bidding engine. It collects bids from the room, the telephones and the internet, orders them, and shows the auctioneer who is leading.

| | |
|---|---|
| Owner | Ochre, `#ochre-help` |
| Version | 11.2.4 (.NET 9) |
| Repository | `bidding`, folder `src/Gavel` |
| Address | `http://gavel.apps.everscombe.example:9040` |
| Production | 8 replicas, 1.5 CPU and 3 GiB each |
| Staging | 1 replica of the same size |

## Calling it

| Request | Effect | Success |
|---|---|---|
| `POST /v3/sales/{saleId}/bids` | place a bid | 201 |
| `GET /v3/sales/{saleId}/bids/{bidId}` | read a bid | 200 |
| `DELETE /v3/sales/{saleId}/bids/{bidId}` | withdraw a bid | 204 |
| `GET /healthz` | health check | 200 |

[wantlist](wantlist.md) must not call gavel: asking about every lot for a mailing would slow down the sale being advertised.

## Limits

- **Time budget:** 1200 ms in production, 3500 ms in staging (`BidAcceptTimeoutMs`). Note the unit: every other service sets its budget in seconds.
- **Largest body:** 1 MiB.
- **Quota for outside clients:** 7,800 requests per minute per client. Internal calls are not counted.

## Dependencies

gavel calls [lotbook](lotbook.md) and [paddleroll](paddleroll.md). It is called by [frontroom](frontroom.md) and [hammerbill](hammerbill.md).

## When it is in trouble

**`BidAcceptTimedOut`** (503): the budget ran out and the bid was not placed.

1. Ask the clerk beside the rostrum to slow the sale down. Do this before looking at screens.
2. Find out which lot is open. A famous lot attracts onlookers; move them to the picture-only stream. This is what ended the [incident of 11 June 2026](../incidents.md).
3. Check that lotbook and paddleroll are healthy.
4. If the budget looks wrong, compare `BidAcceptTimeoutMs` with what is deployed.
5. Not fixed within an hour: page Ochre.

**`BidBelowIncrement`** is a refusal, not a fault: the bid was below the next step for the lot. Leave it alone.

## Good to know

- The auctioneer's decision wins. If the hammer falls on the bid that arrived second, the sale stands and the screen is corrected to match.
- Bid records are kept for 800 days and are never altered. A correction is a new record pointing to the old one.

See also: [on-call cheat sheet](../on-call.md), [limits and timeouts](../limits-and-timeouts.md).
