# Capacity

What we run in production on an ordinary day. In staging there is one of each.

| Service | Replicas in production | Memory for each |
|---|---|---|
| timetable-api | 5 | 768 MiB |
| berth-planner | 2 | 1152 MiB |
| position-listener | 2 | 416 MiB |
| reservation-api | 6 | 2304 MiB |
| fare-api | 4 | 576 MiB |
| booking-site | 7 | 640 MiB |
| checkin-api | 3 | 352 MiB |
| lane-allocator | 2 | 896 MiB |
| weighbridge-reader | 2 | 256 MiB |
| crew-roster | 2 | 448 MiB |
| notice-sender | 3 | 288 MiB |

In July the website gets more, by hand, and somebody has to remember to take it back in September.

---

*Last edited: 2026-12-18*
