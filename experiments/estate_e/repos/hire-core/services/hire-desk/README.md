# hire-desk

> Draws up the contract when a customer takes a machine and closes it when the machine comes home.

Rental Engineering owns hire-desk. Live version: 10.5.0.

## Ask it something

It answers on port 4610.

* To make a hire contract, send `POST /v2/hire-contracts`
* To get a hire contract, send `GET /v2/hire-contracts/{contractNo}`
* To end the hire, send `POST /v2/hire-contracts/{contractNo}/off-hire`

The description for machines is `openapi.yaml`.

## Who it leans on

To do its work hire-desk depends on price-list, machine-register and deposit-box. When a call fails, hire-desk retries up to three times and then reports the failure.

hire-desk must never be called by machine-pulse.

## Settings

`config/production.yml` and `config/staging.yml`. The one people look for is `contract_save_timeout_sec`. The time limit of hire-desk is 9 seconds in production and 40 seconds in staging.

## Worth knowing

A contract without an end date is normal. Builders do not know when they will be finished, so the hire runs until somebody rings to say that the digger can be fetched.
