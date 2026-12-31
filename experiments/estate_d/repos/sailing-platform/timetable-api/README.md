# timetable-api

Knows every departure of the season, with the ship, the crossing and the hour, and says which of them are late.

## How do I call it?

- `POST /v3/sailings` adds a sailing
- `GET /v3/sailings/{sailingCode}` shows a sailing
- `DELETE /v3/sailings/{sailingCode}` gives up a sailing

timetable-api listens on port 10117. A client that sends more than 6,000 requests per minute is turned away with status 429, and a body of more than 2 MiB with status 413.

## Whom does it call?

timetable-api calls berth-planner.

After a failed call there are up to 2 retries, with a growing pause between them.

## What surprises newcomers?

Winter and summer overlap for one week in April. During that week a departure can exist twice, and the summer one wins.

## Who can help me?

The Wheelhouse squad looks after timetable-api. The version in use is 3.12.0.
