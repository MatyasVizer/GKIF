# Gavel

Takes bids from the room, the telephones and the internet, puts them in order and tells the auctioneer who leads. Ochre looks after gavel, now at version 11.3.0.

## Requests

gavel listens on port 9040 and understands these requests:

```http
POST /v3/sales/{saleId}/bids
GET /v3/sales/{saleId}/bids/{bidId}
```

The full description is generated at build time and checked in as `openapi/gavel.json`.

Bodies of up to 1 MiB are accepted by gavel. Clients from outside get 7,800 requests per minute.

## What it relies on

gavel needs lotbook and paddleroll to be up. gavel may not be called by wantlist.

## Settings

They are in `appsettings.<Environment>.json`. The time budget of gavel is 1200 milliseconds in production and 3500 milliseconds in staging. The number is kept under `BidAcceptTimeoutMs`.

## Know this before you change anything

The auctioneer is always right. If the hammer falls on a bid that arrived second, the sale stands and we correct the screen, never the other way round.
