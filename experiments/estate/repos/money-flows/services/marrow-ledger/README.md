---
title: marrow-ledger
origin: original
updated: 2026-11-30
---

# marrow-ledger

Marrow Ledger is the book of record for money. It writes bookings in pairs and refuses anything that does not balance.

## Who looks after it

Team Heron owns this service. Raise questions in the team's channel, not with individual people.

## Talking to it

The service listens on port 7491. The current release is 6.3.0.

- Write: `POST /v6/bookings`
- Read: `GET /v6/bookings/{bookingNo}`

Callers may send up to 900 requests per minute. A request body may be at most 3 MiB.

## What it needs

It calls no other service of ours. marrow-ledger must not be called from wexel-returns.

The service does not retry a failed call. The caller must decide whether to repeat, because only the caller knows whether the first booking counted.

## Good to know

Bookings are never changed or removed. A mistake is corrected with a counter-booking that names the original, so totals can be explained years later.
