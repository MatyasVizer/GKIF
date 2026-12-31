# Environments

There are two. Production is what passengers use. Staging is one small cluster and a cabin without a gate, behind the canteen.

## Time limits

| Service | Production | Staging |
|---|---|---|
| timetable-api | 3 s | 9 s |
| berth-planner | 40 s | 100 s |
| position-listener | 150 s | not installed |
| reservation-api | 7 s | 30 s |
| fare-api | 800 ms | 2200 ms |
| booking-site | 9 s | 20 s |
| checkin-api | 6 s | 11 s |
| lane-allocator | 45 s | 60 s |
| weighbridge-reader | 35 s | not installed |
| crew-roster | 20 s | 55 s |
| notice-sender | 10 s | 24 s |

Staging is slow, so it gets more time. A test that passes there says nothing about speed.

## Getting in

Nobody has standing access to production. You ask for it in the chat, and the grant lapses after 4 hours.

## Data

Staging has invented passengers and real ships. The positions of ships are deleted after 90 days in both.

---

*Last edited: 2026-12-18*
