---
title: Service dependencies
origin: derived
derived_from:
  - repos/handbook/architecture/how-the-services-fit.md
  - repos/handbook/architecture/services.mmd
  - repos/handbook/design-notes/03-one-place-asks-for-prices.md
  - repos/handbook/design-notes/07-weights-stay-on-the-quay.md
  - repos/handbook/design-notes/12-rosters-are-private.md
---
# Service dependencies

Calls run against the order of a journey: a service used later asks one used earlier.

```mermaid
flowchart LR
    booking-site --> reservation-api
    booking-site --> timetable-api
    booking-site --> fare-api
    notice-sender --> reservation-api
    checkin-api --> reservation-api
    checkin-api --> lane-allocator
    weighbridge-reader --> lane-allocator
    lane-allocator --> timetable-api
    crew-roster --> timetable-api
    reservation-api --> fare-api
    reservation-api --> timetable-api
    position-listener --> timetable-api
    position-listener --> berth-planner
    timetable-api --> berth-planner
```

## Who calls whom

| Service | Calls | Called by |
|---|---|---|
| [timetable-api](services/timetable-api.md) | berth-planner | reservation-api, booking-site, lane-allocator, crew-roster, position-listener |
| [berth-planner](services/berth-planner.md) | nobody | timetable-api, position-listener |
| [position-listener](services/position-listener.md) | berth-planner, timetable-api | nobody |
| [reservation-api](services/reservation-api.md) | fare-api, timetable-api | booking-site, checkin-api, notice-sender |
| [fare-api](services/fare-api.md) | nobody | reservation-api, booking-site |
| [booking-site](services/booking-site.md) | reservation-api, timetable-api, fare-api | nobody |
| [checkin-api](services/checkin-api.md) | reservation-api, lane-allocator | nobody |
| [lane-allocator](services/lane-allocator.md) | timetable-api | checkin-api, weighbridge-reader |
| [weighbridge-reader](services/weighbridge-reader.md) | lane-allocator | nobody |
| [crew-roster](services/crew-roster.md) | timetable-api | nobody |
| [notice-sender](services/notice-sender.md) | reservation-api | nobody |

## If a service is down

Following the calls upwards shows what can be affected:

- **berth-planner**: timetable-api and position-listener directly, and through the timetable every service except fare-api.
- **timetable-api**: every service except berth-planner and fare-api.
- **fare-api**: reservation-api and booking-site directly, then checkin-api and notice-sender through reservations.
- **reservation-api**: booking-site, checkin-api and notice-sender.
- **lane-allocator**: checkin-api and weighbridge-reader.

"Can be affected" is not the same as down. The website, for instance, shows its pages without the missing data.

## Forbidden calls

| Caller | May not call | Why |
|---|---|---|
| checkin-api | fare-api | The price is fixed at reservation. The gate once charged a lorry the day's price instead |
| checkin-api | crew-roster | Cabins are open to anyone; rosters hold names, numbers and sick leave |
| weighbridge-reader | reservation-api | A weight is only true when taken, and would be mistaken for a promise |
| booking-site | berth-planner | No reason recorded |
| booking-site | lane-allocator | No reason recorded |

Each has been tried once already. If you believe your case is different, bring it to the Tuesday round.

Before adding an allowed call, compare the time limits of both sides in [limits and timeouts](limits-and-timeouts.md).
