# lane-allocator

Sends each vehicle to a lane so that the car deck is filled evenly and the first to leave stand in front.

- Squad: quayside
- Version: 1.15.6
- Port: 15425
- Rate limit: 320 requests per minute
- Maximum body: 6 MiB
- Setting for the time limit: `LANE_PLAN_TIMEOUT_SECONDS`

## Requests

- `POST /v2/lane-assignments` adds a lane assignment
- `GET /v2/lane-assignments/{vehicleId}/current` shows a lane assignment

The program prints its own description, a copy of which is in `swagger.json`.

## Connections

lane-allocator calls timetable-api. booking-site may not call lane-allocator.

After a failed call there are up to 2 retries, with a growing pause between them.

## From the cabin

Motorcycles are not counted. They fill the corners, and the deck hands decide where.
