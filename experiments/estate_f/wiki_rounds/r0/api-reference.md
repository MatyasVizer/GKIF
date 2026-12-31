---
title: API reference
origin: derived
derived_from:
  - repos/bidding/openapi/gavel.json
  - repos/bidding/openapi/paddleroll.json
  - repos/bidding/src/Gavel/Program.cs
  - repos/bidding/src/Paddleroll/Program.cs
  - repos/bidding/src/Wantlist/README.md
  - repos/catalogue/lotbook/api.yml
  - repos/catalogue/guideprice/api.yml
  - repos/catalogue/provena/README.md
  - repos/consignment/consigndesk/api.raml
  - repos/consignment/consigndesk/src/main/resources/routes
  - repos/consignment/cratework/api.raml
  - repos/consignment/cratework/src/main/resources/routes
  - repos/settlement/openapi/hammerbill.json
  - repos/settlement/openapi/sellerpay.json
  - repos/settlement/src/Hammerbill/Program.cs
  - repos/settlement/src/Sellerpay/Program.cs
  - repos/frontroom/api.yml
  - repos/frontroom/src/server.ts
  - repos/cloud/README.md
---

# API reference

Inside the network, a service's base address is `http://<service>.apps.everscombe.example:<port>`.

## Endpoints

| Service | Port | Request | Effect | Success |
|---|---|---|---|---|
| [gavel](services/gavel.md) | 9040 | `POST /v3/sales/{saleId}/bids` | place a bid | 201 |
| | | `GET /v3/sales/{saleId}/bids/{bidId}` | read a bid | 200 |
| | | `DELETE /v3/sales/{saleId}/bids/{bidId}` | withdraw a bid | 204 |
| [paddleroll](services/paddleroll.md) | 9041 | `POST /v1/bidders` | add a bidder | 201 |
| | | `GET /v1/bidders/{bidderId}` | read a bidder | 200 |
| [lotbook](services/lotbook.md) | 9050 | `POST /v5/lots` | add a lot | 201 |
| | | `GET /v5/lots/{lotId}` | read a lot | 200 |
| [guideprice](services/guideprice.md) | 9051 | `POST /v1/estimates` | request an estimate | 201 |
| | | `GET /v1/estimates/{estimateId}` | read an estimate | 200 |
| [consigndesk](services/consigndesk.md) | 9060 | `POST /v2/consignments` | enter a consignment | 201 |
| | | `GET /v2/consignments/{consignmentId}` | read a consignment | 200 |
| | | `POST /v2/consignments/{consignmentId}/withdrawal` | withdraw a consignment | 204 |
| [cratework](services/cratework.md) | 9061 | `POST /v1/shipments` | enter a shipment | 201 |
| | | `GET /v1/shipments/{shipmentId}` | read a shipment | 200 |
| [hammerbill](services/hammerbill.md) | 9070 | `POST /v4/buyer-invoices` | issue an invoice | 201 |
| | | `GET /v4/buyer-invoices/{invoiceId}` | read an invoice | 200 |
| [sellerpay](services/sellerpay.md) | 9071 | `POST /v2/payouts` | start a payout | 201 |
| | | `GET /v2/payouts/{payoutId}` | read a payout | 200 |
| | | `DELETE /v2/payouts/{payoutId}` | withdraw a payout | 204 |
| [frontroom](services/frontroom.md) | 3300 | `POST /v1/watchlists` | remember lots | 201 |
| | | `GET /v1/watchlists/{watchlistId}` | read a watchlist | 200 |
| | | `DELETE /v1/watchlists/{watchlistId}` | forget a watchlist | 204 |

[provena](services/provena.md) (9052) and [wantlist](services/wantlist.md) (9042) are workers without an API.

## Withdrawing things

- `DELETE`: bids, payouts and watchlists.
- `POST .../withdrawal`: consignments.
- No request for it in the API: bidders, lots, estimates, shipments and invoices.

## Errors

Every operation can answer **503** with the service's `TimedOut` code when its [time budget](limits-and-timeouts.md#time-budgets) is used up. Be careful before repeating a `POST` that timed out, above all in [sellerpay](services/sellerpay.md), where the transfer may have gone out.

The API descriptions list only the success status and 503. They do not say which status a refusal such as `BidBelowIncrement` carries, and they do not describe request or response bodies. Ask the [owning team](ownership.md).

## Health checks

| Path | Services |
|---|---|
| `/healthz` | gavel, paddleroll, wantlist, hammerbill, sellerpay |
| `/health` | consigndesk, cratework, frontroom |

The sources name no health path for lotbook, guideprice and provena.

## Before you call

- Check that the call is not on the [forbidden list](dependencies.md#forbidden-calls).
- Outside clients go through API Management and have a [quota](limits-and-timeouts.md#client-quotas). Our own services call each other directly.

## Where the descriptions live

| Repository | File | Format |
|---|---|---|
| `bidding`, `settlement` | `openapi/<service>.json` | OpenAPI 3.0.1 |
| `catalogue` | `<service>/api.yml` | OpenAPI 3.0.1 |
| `frontroom` | `api.yml` | OpenAPI 3.0.1 |
| `consignment` | `<service>/api.raml` | RAML 1.0 |
