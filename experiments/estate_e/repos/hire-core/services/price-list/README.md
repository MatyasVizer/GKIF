# price-list

> Holds the day, week and month prices of all machines, and the special terms of large customers.

Money Engineering owns price-list. Live version: 6.0.9.

## Ask it something

It answers on port 4630.

* To make a hire price, send `POST /v6/hire-prices`
* To get a hire price, send `GET /v6/hire-prices/{priceCode}`

The description for machines is `openapi.yaml`.

## Who it leans on

price-list stands at the end of the line. It asks nothing of any other service.

## Settings

`config/production.yml` and `config/staging.yml`. The one people look for is `price_answer_timeout_ms`. The time limit of price-list is 650 milliseconds in production and 1900 milliseconds in staging.

## Worth knowing

A week costs less than four single days. Customers who bring a machine back early sometimes pay more than if they had kept it, and the depots have learnt to explain this.
