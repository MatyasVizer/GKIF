# machine-register

> Lists every machine the firm has ever bought, with its papers, its inspections and its present state.

Fleet Engineering owns machine-register. Live version: 3.7.0.

## Ask it something

It answers on port 4620.

* To make a machine, send `POST /v1/machines`
* To get a machine, send `GET /v1/machines/{fleetNo}`

The description for machines is `openapi.yaml`.

## Who it leans on

machine-register stands at the end of the line. It asks nothing of any other service.

machine-register must never be called by web-counter.

## Settings

`config/production.yml` and `config/staging.yml`. The one people look for is `register_lookup_timeout_sec`. The time limit of machine-register is 5 seconds in production and 14 seconds in staging.

## Worth knowing

Sold machines stay in the list. Their fleet numbers are painted on steel, and buyers ring years later to ask what we did to the engine.
