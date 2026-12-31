---
title: On-call cheat sheet
origin: derived
derived_from:
  - repos/handbook/operations/alarm-index.md
  - repos/handbook/operations/severe-outages.md
  - repos/handbook/operations/environments.md
  - repos/handbook/operations/capacity.md
  - repos/handbook/registry/squads.toml
  - repos/handbook/reviews/2026-07-02-the-foggy-thursday.md
  - repos/booking/docs/on-call.md
  - repos/booking-site/docs/on-call.md
  - repos/quay-systems/docs/on-call.md
  - repos/sailing-platform/docs/on-call.md
  - repos/shoreside/docs/on-call.md
---
# On-call cheat sheet

## First steps

1. Find the code from the alarm in the first table and open the service page.
2. Need production access? Ask in the chat. The grant lasts 4 hours.
3. Look at the services **behind** the alarming one first. `berth-planner` and `fare-api` have none; for those, look at the database.
4. Stuck? Ring the squad.

If a ship cannot load or nobody can buy a crossing, it is a [severe outage](#severe-outages).

## Alarms that wake you

Each means a program ran out of time.

| Code | Service | Limit in production | Look first at | Squad |
|---|---|---|---|---|
| `ERR_SAILING_LOOKUP_TIMEOUT` | [timetable-api](services/timetable-api.md) | 3 s | berth-planner | `#wheelhouse` |
| `ERR_BERTH_PLAN_TIMEOUT` | [berth-planner](services/berth-planner.md) | 40 s | database | `#wheelhouse` |
| `ERR_POSITION_FEED_SILENT` | [position-listener](services/position-listener.md) | 90 s | one ship or the whole fleet? | `#wheelhouse` |
| `ERR_RESERVATION_HOLD_TIMEOUT` | [reservation-api](services/reservation-api.md) | 12 s | fare-api, timetable-api | `#purser` |
| `ERR_FARE_QUOTE_TIMEOUT` | [fare-api](services/fare-api.md) | 800 ms | database | `#purser` |
| `ERR_SITE_BACKEND_TIMEOUT` | [booking-site](services/booking-site.md) | 9 s | reservation-api, timetable-api, fare-api | `#promenade` |
| `ERR_NOTICE_DELIVERY_TIMEOUT` | [notice-sender](services/notice-sender.md) | 10 s | reservation-api | `#promenade` |
| `ERR_GATE_SCAN_TIMEOUT` | [checkin-api](services/checkin-api.md) | 6 s | reservation-api, lane-allocator | `#quayside` |
| `ERR_LANE_PLAN_TIMEOUT` | [lane-allocator](services/lane-allocator.md) | 25 s | timetable-api | `#quayside` |
| `ERR_SCALE_READ_TIMEOUT` | [weighbridge-reader](services/weighbridge-reader.md) | 35 s | the scale plate, lane-allocator | `#quayside` |
| `ERR_ROSTER_CHECK_TIMEOUT` | [crew-roster](services/crew-roster.md) | 20 s | timetable-api | `#bosun` |

## Codes that are not breakdowns

The service refused a bad request. Leave it running.

`ERR_SAILING_SEASON_CLOSED`, `ERR_BERTH_TIDE_UNKNOWN`, `ERR_POSITION_ON_LAND`, `ERR_RESERVATION_DECK_FULL`, `ERR_FARE_CARD_EXPIRED`, `ERR_SITE_BASKET_EMPTIED`, `ERR_NOTICE_NO_CONTACT`, `ERR_GATE_TICKET_USED`, `ERR_LANE_VEHICLE_TOO_TALL`, `ERR_SCALE_NOT_CALIBRATED`, `ERR_ROSTER_REST_TOO_SHORT`

## Symptoms and quick answers

| Symptom | Likely cause | Action |
|---|---|---|
| All gates refuse everybody | Unknown | Hand out printed lists first, then investigate |
| One gate refuses everybody | Dirty or broken reader | Clean it, then swap in the spare |
| A lane stays empty | Closed on the cabin panel | Reopen it on the panel |
| Weights never settle | Gravel under the plate | Call the terminal caretaker |
| Departures an hour off | Clock change, stale cache | Reload the season file |
| No berth plan at all | Ramp marked broken at both ends | Ask the harbour master which mark is old |
| One ship silent | Beacon off | No software fix |
| Whole fleet silent | Aerial has no power | Lighthouse caretaker has the key |
| Reservation holds pile up | Coach party import | Leave it, unless it is a Friday |
| Prices of zero | Empty column in council spreadsheet | Restore last month's file, phone the council |
| Website flooded in bad weather | Normal demand | Switch on the plain page |
| Messages hours late | Telephone company holding them | Note on the website; do not resend |
| Roster refused, no visible reason | Expired sea certificate | Check with the office ashore |

## What healthy looks like

| Service | Running in production | Memory limit each |
|---|---|---|
| timetable-api | 5 | 768 MiB |
| berth-planner | 2 | 1152 MiB |
| position-listener | 2 | 416 MiB |
| reservation-api | 6 | 1536 MiB |
| fare-api | 4 | 576 MiB |
| booking-site | 7 (more in July) | 640 MiB |
| checkin-api | 3 | 352 MiB |
| lane-allocator | 2 | 896 MiB |
| weighbridge-reader | 2 | 192 MiB |
| crew-roster | 2 | 448 MiB |
| notice-sender | 3 | 288 MiB |

## Severe outages

- One person leads and keeps off the keyboard; another types and does not lead.
- The leader's first act is to name someone for the status page.
- Update the status page every 20 minutes, even with no news. The terminals read it aloud.
- Telephone the harbour office. They have no chat.
- Write the review within the same week.

The reasons behind the second point are in [lessons from incidents](lessons-from-incidents.md).
