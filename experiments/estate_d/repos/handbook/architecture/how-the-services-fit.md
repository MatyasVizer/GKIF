# How the services fit together

A crossing begins as an entry in the timetable, becomes a reservation, and ends with a car in a lane. The services follow that order, and calls go against it: whoever comes later asks whoever came before.

| Service | Port | Version | Calls |
|---|---|---|---|
| timetable-api | 10117 | 3.12.0 | berth-planner |
| berth-planner | 10125 | 1.7.4 | nothing |
| position-listener | 10138 | 0.31.2 | berth-planner and timetable-api |
| reservation-api | 10240 | 8.2.1 | fare-api and timetable-api |
| fare-api | 10255 | 5.1.3 | nothing |
| booking-site | 3420 | 14.4.0 | reservation-api and timetable-api |
| checkin-api | 15410 | 2.20.1 | reservation-api and lane-allocator |
| lane-allocator | 15425 | 1.15.6 | timetable-api |
| weighbridge-reader | 15440 | 0.9.8 | lane-allocator |
| crew-roster | 10370 | 6.5.0 | timetable-api and notice-sender |
| notice-sender | 10385 | 3.6.5 | reservation-api and timetable-api |

The same as a drawing: `services.mmd`.

## Doors that stay shut

* booking-site may not call berth-planner.
* weighbridge-reader may not call reservation-api.
* checkin-api may not call fare-api.
* booking-site may not call lane-allocator.
* checkin-api may not call crew-roster.

Each of these has been tried once. If you think your case is different, bring it to the Tuesday round.

---

*Last edited: 2026-12-18*
