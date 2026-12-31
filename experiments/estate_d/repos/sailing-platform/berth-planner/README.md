# berth-planner

Decides which ship moors where, given the tide, the length of the ship and what is broken that day.

## How do I call it?

- `POST /v1/berth-plans` adds a berth plan
- `GET /v1/berth-plans/{planId}` shows a berth plan

berth-planner listens on port 10125. A client that sends more than 260 requests per minute is turned away with status 429, and a body of more than 4 MiB with status 413.

## Whom does it call?

berth-planner works alone and calls none of our services. booking-site may not call berth-planner.

## What surprises newcomers?

A plan is worked out from scratch each time. Two plans for the same day may differ although nothing has changed, and both are good.

## Who can help me?

The Quayside squad looks after berth-planner. The version in use is 1.7.4.
