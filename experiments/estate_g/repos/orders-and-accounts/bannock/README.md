# bannock

Takes the daily orders of the shops and closes the book before the first dough is mixed.

> The Tamar squad looks after bannock.
> Release 9.4.1 is running.

## Requests

* `POST /v4/shop-orders`: a new order
* `GET /v4/shop-orders/{order_no}`: one order, as it stands

They arrive on port 17110. A body may have 2 MiB at most. Through the gateway, one client may send bannock 5,200 requests per minute.

## Time

In production bannock gives up after 1600 milliseconds, in staging after 4200 milliseconds. The setting is called `order-save-timeout` and is in `src/main/resources/application.properties`, once for each profile.

## Neighbours

To do its work, bannock calls lavash.

If a call fails, bannock makes 3 retries before it reports an error.

## A word from the shop floor

A shop that sends nothing gets the same as a week ago. Shopkeepers rely on this, and some have not sent an order in years.

## Working on it

`./gradlew quarkusDev` starts it on your machine. `cloudformation.yaml` describes how it runs at Amazon.
