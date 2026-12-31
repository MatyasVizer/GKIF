---
title: thrushgate
origin: original
updated: 2026-11-30
---

# thrushgate

Thrushgate is the only public entrance to the platform. It checks the caller's pass, attaches the merchant number and hands the request to the service behind it.

## Who looks after it

Team Marl owns this service. Raise questions in the team's channel, not with individual people.

## Talking to it

The service listens on port 7401. The current release is 4.2.0.

- Write: `POST /v4/passes`
- Read: `GET /v4/passes/{passId}`

Callers may send up to 3,000 requests per minute. A request body may be at most 6 MiB.

## What it needs

At run time it calls quenby-identity, brindle-orders, casselyn-refunds and wexel-returns. 

The service does not retry a failed call. A repeated write could create a second order, so repeating is left to the merchant.

## Good to know

It keeps no state of its own. A pass that was revoked a moment ago may still be honoured until the local pass list is refreshed, which surprises people during incident drills.
