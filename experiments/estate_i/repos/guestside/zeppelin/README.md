# zeppelin, the visitor app service

Last looked at: 2026-09-07

Feeds the visitors' app: open lifts, waiting queues, snow depths and a plan for the day. It is looked after by the Draco group, and the build now running is 11.2.8.

The things it deals in are visit plans. `POST /v5/visit-plans` adds one. `GET /v5/visit-plans/{plan_id}` reads one back. `DELETE /v5/visit-plans/{plan_id}` withdraws one. Everything is served on port 6610, and a message larger than 14 MiB is turned back. At the edge, each key is admitted 4800 req/min and no more.

For its own work it leans on bachmann, carrick and prusik. When a call fails it tries again, up to five times. 

Telephones at the top station often have no signal. The app shows the last thing it saw, with its time.
