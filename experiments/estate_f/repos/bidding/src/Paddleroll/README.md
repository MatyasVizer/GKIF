# Paddleroll

Knows who may bid, up to which sum, and which paddle number they hold today. Ochre looks after paddleroll, now at version 5.3.2.

## Requests

paddleroll listens on port 9047 and understands these requests:

```http
POST /v1/bidders
GET /v1/bidders/{bidderId}
```

The full description is generated at build time and checked in as `openapi/paddleroll.json`.

Bodies of up to 8 MiB are accepted by paddleroll. Clients from outside get 950 requests per minute.

## What it relies on

paddleroll works alone and sends no requests to our other programs. paddleroll may not be called by cratework.

## Settings

They are in `appsettings.<Environment>.json`. The time budget of paddleroll is 7 seconds in production and 19 seconds in staging. The number is kept under `BidderCheckTimeoutSeconds`.

## Know this before you change anything

Paddle numbers start afresh with each sale. Two people can truthfully say that they were number 214.
