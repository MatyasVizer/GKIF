---
title: wexel-returns
origin: original
updated: 2026-11-30
---

# wexel-returns

Wexel Returns handles parcels that come back. It issues the return slip, records the condition of the goods on arrival and asks for a refund when one is due.

## Interface

Version 1.6.0 offers two calls. `POST /v1/return-slips` takes a new record and `GET /v1/return-slips/{slipId}/status` returns an existing one. Both are served on port 7457.

Bodies larger than 5 MiB are refused, and a caller that sends more than 350 requests per minute is told to slow down.

## Behaviour towards others

At run time it calls casselyn-refunds. It retries up to four times when a call fails, waiting a little longer each time.



## Background

The condition is graded by a person in the warehouse. Until that has happened the slip is open, and an open slip is not a fault however old it is.

Maintained by Team Sable.
