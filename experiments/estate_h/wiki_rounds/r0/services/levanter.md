---
title: Levanter
origin: derived
derived_from:
  - repos/commercial/README.md
  - repos/commercial/levanter/swagger.json
  - repos/commercial/levanter/config/default.json5
  - repos/commercial/levanter/config/production.json5
  - repos/commercial/levanter/config/staging.json5
  - repos/commercial/levanter/src/faults.ts
  - repos/signal-infra/cluster/production.tfvars
  - repos/signal-infra/cluster/staging.tfvars
  - repos/signal-infra/edge/haproxy.cfg
  - repos/studio-manual/docs/on-call/sierra.md
  - repos/studio-manual/docs/picture/calls-we-do-not-make.md
  - repos/studio-manual/docs/minutes/2026-01-22.md
---

# Levanter, airtime sales

Levanter sells advertising breaks and keeps rivals, such as two garages, out of the same break. Prices are per half minute, so an 11-second jingle costs the same as a 29-second one. That is intended.

| | |
|---|---|
| Owner | Sierra |
| Release | 5.9.2 |
| Repository | `commercial` (TypeScript, NestJS) |
| Runs in | cluster, 2 copies in production, 1 in staging |
| Port | 23310 |
| Memory limit | 896 MiB per copy |

## Calling it

Inside the network: `http://levanter.calderwick.lan:23310`. From outside: `https://levanter.api.calderwick.example` with an `X-Radio-Key` header.

| Request | Purpose | Success |
|---|---|---|
| `POST /v4/airtime-bookings` | make a booking | 201 |
| `GET /v4/airtime-bookings/{booking_id}` | look up a booking | 200 |
| `DELETE /v4/airtime-bookings/{booking_id}` | withdraw a booking | 204 |

When the max wait is over, the answer is 503.

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Max wait (`bookingConfirmMaxWait`) | 19 s | 50 s |

The setting is in milliseconds: 19000 and 50000.

- Retries after a failed call: 4.
- Largest request body: 8 MiB, enough for a finished advertisement in good quality.
- At the edge: 150 requests per minute per key, the lowest limit we have.

## Dependencies

- Calls [sirocco](sirocco.md).
- No other service calls it.
- It must not call [zephyr](zephyr.md). We promised listeners that advertisers will never learn who they are, and the meeting of 22 January 2026 allowed no exceptions. Airtime is sold by station and hour only.

## When it is in trouble

**`AIR3105`: a booking was not confirmed within the max wait.** Tell the sales floor to write bookings on paper. Then search the log for a very long campaign: one that runs for a year is checked against every single break.

**`AIR3114`: the booking would put a customer next to a rival.** This is a refusal. Pass it to whoever sent the request.

Never use names of real customers in staging.
