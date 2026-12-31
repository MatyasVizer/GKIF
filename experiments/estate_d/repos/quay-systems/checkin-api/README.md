# checkin-api

Opens the gate for people and cars that have a reservation and prints their boarding pass.

- Squad: quayside
- Version: 2.20.1
- Port: 15410
- Rate limit: 900 requests per minute
- Maximum body: 2 MiB
- Setting for the time limit: `GATE_SCAN_TIMEOUT_SECONDS`

## Requests

- `POST /v5/boarding-passes` adds a boarding pass
- `GET /v5/boarding-passes/{passNo}` shows a boarding pass

The program prints its own description, a copy of which is in `swagger.json`.

## Connections

checkin-api calls reservation-api and lane-allocator.

After a failed call there are no retries. The gate reads the ticket once more by itself, and a second pass for one car confuses the count.

## From the cabin

Gates go on working without a network from a list that is printed every hour. What was let in that way is entered afterwards.
