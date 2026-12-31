# reservation-api

Keeps the places of passengers and vehicles on each departure, and makes sure that no deck is sold twice. Islanders have a quota of their own that is opened to everybody the evening before. A ship that looks full at noon can have room at night.

## Requests

1. `POST /v4/reservations` adds a reservation
2. `GET /v4/reservations/{bookingRef}` shows a reservation
3. `POST /v4/reservations/{bookingRef}/cancellation` gives up a reservation

## Neighbours

reservation-api calls fare-api and timetable-api. weighbridge-reader may not call reservation-api.

After a failed call there are up to 3 retries, with a growing pause between them.

## Time

The setting `RESERVATION_HOLD_TIMEOUT_SECONDS` holds the time limit. reservation-api may take 7 s in production and 30 s in staging before the work is dropped.
