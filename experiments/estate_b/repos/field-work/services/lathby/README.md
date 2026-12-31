lathby
======

lathby opens and closes valves in the street. It is the one program we have that can leave a neighbourhood without water.

| Port | Release | Crew | Largest body |
|---|---|---|---|
| 9322 | 5.2.6 | crew-thimble | 2 MiB |

New ones come in through

    POST /api/v5/valve-orders

and can be looked up with

    GET /api/v5/valve-orders/{order_id}

lathby calls mossop. dunmere must never call lathby.

A valve reports its position only after it has stopped moving. Large valves take most of the time allowed, and an order without an answer is not yet a failed order.
