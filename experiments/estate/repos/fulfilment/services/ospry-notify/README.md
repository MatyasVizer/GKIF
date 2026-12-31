---
title: ospry-notify
origin: original
updated: 2026-11-30
---

# ospry-notify

Ospry Notify sends mail and text messages for the other services. Callers name a template and a recipient; wording and languages are kept here.

## Who looks after it

Team Rook owns this service. Raise questions in the team's channel, not with individual people.

## Talking to it

The service listens on port 7478. The current release is 2.2.5.

- Write: `POST /v2/notices`
- Read: `GET /v2/notices/{noticeId}`

Callers may send up to 5,200 requests per minute. A request body may be at most 7 MiB.

## What it needs

It calls no other service of ours. ospry-notify must not be called from thrushgate.

The service does not retry a failed call. The relay behind it already repeats failed deliveries, and repeating here sent some messages twice.

## Good to know

Templates are versioned by date. A caller that does not name a date gets the newest one, which has changed the wording of live messages without warning more than once.
