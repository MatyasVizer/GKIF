# fare-api

Works out what a crossing costs, with island discounts, season cards and the surcharge for tall vehicles. The council sets the prices for islanders. They are loaded from its spreadsheet and are not ours to round.

## Requests

1. `POST /v2/price-quotes` adds a fare quote
2. `GET /v2/fare-quotes/{quoteRef}` shows a fare quote

## Neighbours

fare-api works alone and calls none of our services. checkin-api may not call fare-api.

## Time

The setting `FARE_REPLY_TIMEOUT_MS` holds the time limit. fare-api may take 800 ms in production and 2200 ms in staging before the work is dropped.
