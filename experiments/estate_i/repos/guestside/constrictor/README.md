# constrictor, the equipment rental counter

Last looked at: 2026-09-07

Books skis, boards, boots and helmets and remembers the binding settings for each skier. It is looked after by the Draco group, and the build now running is 3.21.0.

The things it deals in are rentals. `POST /v1/rentals` adds one. `GET /v1/rentals/{rental_id}` reads one back. `DELETE /v1/rentals/{rental_id}` withdraws one. Everything is served on port 6620, and a message larger than 16 MiB is turned back. At the edge, each key is admitted 270 req/min and no more.

For its own work it leans on bachmann and sheepshank.  

Binding settings are kept per skier and season. Weight given by the skier is often optimistic.
