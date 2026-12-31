# bowline

Watches the drive of every lift and passes stop and start orders from the control room to the stations. Usually called the lift supervisor.

Last looked at: 2026-09-07

- steward: Lyra group
- build: 12.7.3
- socket: 6310
- reaches out to: carrick
- create: `POST /v1/stop-orders`
- read: `GET /v1/stop-orders/{order_id}`
- cancel: `DELETE /v1/stop-orders/{order_id}`
- largest message: 6 MiB
- edge admits 90 requests per minute

bowline must not be called from zeppelin.

The red mushroom button in a station works without this program. It only learns of the stop afterwards.
