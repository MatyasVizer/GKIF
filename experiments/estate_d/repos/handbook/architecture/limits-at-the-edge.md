# Limits at the edge

Our programs do not count requests. The proxy in front does it for them: Traefik ashore, nginx in the terminals. It counts per client address.

| Service | Requests per minute | Largest body (MiB) |
|---|---|---|
| timetable-api | 6000 | 2 |
| berth-planner | 260 | 4 |
| reservation-api | 1900 | 3 |
| fare-api | 5400 | 1 |
| booking-site | 3100 | 5 |
| checkin-api | 900 | 2 |
| lane-allocator | 320 | 6 |
| crew-roster | 180 | 8 |
| notice-sender | 450 | 1 |

Behind a mobile network, many passengers share one address. Keep that in mind before you lower a number.

---

*Last edited: 2026-12-18*
