# carrick

Knows where each cabin and each numbered chair is on its loop, from the readers on the towers. Usually called the cabin tracker.

Last looked at: 2026-09-07

- steward: Lyra group
- build: 4.9.6
- socket: 6330
- reaches out to: bowline and munter
- create: `POST /v2/cabin-fixes`
- read: `GET /v2/cabins/{cabin_id}`
- largest message: 7 MiB

Cabin 13 does not exist. The fleet goes from 12 to 14 and the program has a special rule for it.
