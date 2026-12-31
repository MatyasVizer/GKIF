# booking-site

The public website on which people look up departures and buy a crossing. It is written in PHP with Slim, and most of it is templates.

`composer serve` starts it on port 3420. The release you are reading about is version 14.4.0.

## What the pages need

booking-site calls reservation-api and timetable-api. After a failed call there is 1 retry, straight away.

If an answer does not come in time, the page is shown without it. `SITE_BACKEND_TIMEOUT_SECONDS` says how long that is. booking-site may take 9 seconds in production and 20 seconds in staging before the work is dropped.

## The basket

These are the requests that the browser makes to it:

* `POST /v1/trip-baskets` adds a trip basket
* `GET /v1/trip-baskets/{basketId}` shows a trip basket

Traefik stands in front. It allows a visitor 3100 req/min and a body of 5 MiB.

## People

Promenade owns booking-site. Texts are written by the office ashore.

Half of the visitors are on a ship or a hill with poor reception. Pages have to work when half of them has not arrived.
