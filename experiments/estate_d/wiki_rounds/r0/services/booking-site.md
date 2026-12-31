---
title: Booking site
origin: derived
derived_from:
  - repos/booking-site/README.md
  - repos/booking-site/composer.json
  - repos/booking-site/src/app.php
  - repos/booking-site/deploy/base/app.yaml
  - repos/booking-site/deploy/base/edge.yaml
  - repos/booking-site/deploy/overlays/prod/kustomization.yaml
  - repos/booking-site/deploy/overlays/stage/kustomization.yaml
  - repos/booking-site/docs/on-call.md
  - repos/api-contracts/openapi/booking-site.yaml
  - repos/handbook/architecture/how-the-services-fit.md
  - repos/handbook/operations/capacity.md
  - repos/handbook/registry/squads.toml
---
# Booking site

`booking-site` is the public website where people check departures and buy crossings. It is a PHP application built on Slim, mostly templates.

| | |
|---|---|
| Owner | Promenade, `#promenade` (the office ashore writes the texts) |
| Code | `booking-site` (PHP 8.3, Slim, Twig) |
| Version | 14.3.0 |
| Port | 3420 |
| Inside the cluster | `http://booking-site.booking-site:3420` |
| Public address | `www.tolvanes.example` |
| Production | 7 replicas, 640 MiB each; more are added by hand in July |

To run it locally, use `composer serve`; it listens on port 3420.

## Calling it

The browser uses these requests for the basket:

| Request | Purpose | Success |
|---|---|---|
| `POST /v1/trip-baskets` | Add a trip basket | 201 |
| `GET /v1/trip-baskets/{basketId}` | Show a trip basket | 200 |
| `DELETE /v1/trip-baskets/{basketId}` | Give up a trip basket | 204 |

## Limits and timeouts

- 3100 requests per minute per client address. Passengers on a mobile network often share one address, so be careful about lowering this.
- Bodies up to 5 MiB.
- Time limit: 9 s in production, 20 s in staging, set by `SITE_BACKEND_TIMEOUT_SECONDS`. If a backend has not answered by then, the page is shown without its data and `ERR_SITE_BACKEND_TIMEOUT` is logged. The contract also defines a 503 with that code for the basket requests.

## Dependencies

It calls [reservation-api](reservation-api.md), [timetable-api](timetable-api.md) and [fare-api](fare-api.md), with one immediate retry. It may not call [berth-planner](berth-planner.md) or [lane-allocator](lane-allocator.md).

## When it is in trouble

1. **`ERR_SITE_BACKEND_TIMEOUT`**: check the three backends before the site.
2. **A rush of visitors in bad weather**: expected, since everyone wants to know whether the ship sails. Switch on the plain page, which shows departures only.
3. **`ERR_SITE_BASKET_EMPTIED`**: the basket had already been emptied. A valid answer, so no restart.

## Good to know

- Many visitors are aboard a ship or on a hill with poor reception. A page has to work even when half of it has not loaded.
- The extra July replicas have to be removed by hand in September.
- The deployment probes `/healthz`, but `src/app.php` defines no such route. Check with Promenade before relying on that endpoint.
