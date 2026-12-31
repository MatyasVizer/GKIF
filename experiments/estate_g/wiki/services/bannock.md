---
title: bannock (order office)
origin: derived
derived_from:
  - repos/orders-and-accounts/bannock/README.md
  - repos/orders-and-accounts/bannock/src/main/resources/application.properties
  - repos/orders-and-accounts/bannock/src/main/resources/META-INF/openapi.yaml
  - repos/orders-and-accounts/bannock/src/main/java/example/wrenbury/bannock/Problems.java
  - repos/orders-and-accounts/bannock/cloudformation.yaml
  - repos/groundworks/gateway/krakend.json
  - repos/notebook/src/doing/day-of-an-order.md
  - repos/notebook/src/fits/calls.dot
  - repos/notebook/src/fits/keep-apart.md
  - repos/notebook/src/night/too-slow.md
  - repos/notebook/src/night/turned-away.md
  - repos/notebook/src/night/keeps-restarting.md
---

# bannock, the order office

bannock takes the shops' daily orders and closes the book before the first dough is mixed. The cut-off is 5 hours before the first bake; anything later counts for the next night.

If a shop sends nothing, it gets the same as a week ago. Some shops have relied on this for years, so treat it as a feature.

| | |
|---|---|
| Owner | Tamar squad (`sq-tamar`), see [ownership](../ownership-and-contacts.md) |
| Repository | `orders-and-accounts`, folder `bannock` (Java, Quarkus) |
| Release | 9.4.1 |
| Address | `bannock.wrenbury.internal:17110` |
| Production | 6 copies, 2048 MiB each |
| Staging | 1 copy, 2048 MiB |

## Calling it

| Request | Purpose | Success |
|---|---|---|
| `POST /v4/shop-orders` | Create an order | 201 |
| `GET /v4/shop-orders/{order_no}` | Read an order | 200 |
| `POST /v4/shop-orders/{order_no}/cancellation` | Cancel an order | 204 |

Cancelling is a `POST` to a sub-path, not a `DELETE`. All three are also available through the [gateway](../api-reference.md).

## Limits and timeouts

| | |
|---|---|
| Time limit | 1600 ms in production, 4200 ms in staging (`order-save-timeout`) |
| Largest body | 2 MiB |
| Gateway rate limit | 5200 requests per minute per client |
| Retries on failed calls | 3 |

## Dependencies

- Calls [lavash](lavash.md).
- Called by [panettone](panettone.md), [focaccia](focaccia.md), [injera](injera.md), [ciabatta](ciabatta.md) and [chapati](chapati.md).
- Must never call [farinata](farinata.md): an order must not fail because a crate is missing.

## When it is in trouble

**`ORDER-504` (out of time).** First check whether lavash logged a `RECIPE-504` just before. Then look at the clock: all shops order at once just before the book closes, and that rush passes. If it does not, ask the bakehouse to hold the book open and add tasks. The shift leader holds the book open with a key switch; there is no command for it.

**`ORDER-409` (refused).** The order came in after the book for that day was closed. This is correct behaviour.

**Restarts.** Usually memory. See the [on-call cheat sheet](../on-call-cheat-sheet.md).
