---
title: Notification service (ospry-notify)
origin: derived
derived_from:
  - repos/fulfilment/services/ospry-notify/README.md
  - repos/fulfilment/services/ospry-notify/docs/runbook.md
  - repos/fulfilment/services/ospry-notify/openapi.json
  - repos/fulfilment/services/ospry-notify/deploy/docker-compose.production.yml
  - repos/fulfilment/services/ospry-notify/deploy/docker-compose.staging.yml
  - repos/fulfilment/CODEOWNERS
  - repos/fulfilment/services/ospry-notify/src/handler.ts
  - repos/platform-docs/service-directory.md
---

# Notification service (ospry-notify)

Ospry Notify sends mail and text messages for the other services. Callers name a template and a recipient; wording and languages are kept here.

| Item | Value |
|---|---|
| Owner | [team-rook](../ownership.md) |
| Version | 2.2.5 |
| Port | 7464 |
| Request timeout | 5 s in production, 14 s in staging |
| Rate limit | 5200 requests per minute |
| Largest request body | 7 MiB |
| Retries | 4 |
| Replicas | 3 in production, 1 in staging |
| Memory limit | 320 MiB per replica |

## Calling it

Base address: `http://ospry-notify:7464`

- `POST /v2/notices` creates or replaces a record
- `GET /v2/notices/{noticeId}` reads one record

Over the rate limit you get a 429; if the service runs out of time you get a 504 (`OSP-1502`). See the [API reference](../api-reference.md).

**Name a template date.** Templates are versioned by date, and a caller that gives none gets the newest. That has changed the wording of live messages without warning more than once.

## Dependencies

It calls none of our services; it hands messages to outside relays and repeats a failed call up to four times. [quenby-identity](quenby-identity.md), [casselyn-refunds](casselyn-refunds.md) and [lindrop-dispatch](lindrop-dispatch.md) call it. The [gateway](thrushgate.md) must not. In the other direction, this service must not call [pellin-catalog](pellin-catalog.md).

## When it is in trouble

**Mail has stopped but text messages arrive.** The mail relay has blocked the sender. The relay's own page shows the block, and restarting this service does not lift it.

**`OSP-1502`: a relay did not accept a notice in time.** The line names the relay. Also check whether `OSP_DELIVERY_DEADLINE_MS` still has the value above and whether anything was deployed in the last hour.

**`OSP-1533`: the template has no text for the requested language.** This is a refusal, not a fault.

More: [on-call cheat sheet](../on-call.md), [error codes](../error-codes.md), [configuration](../configuration.md), [limits and timeouts](../limits-and-timeouts.md).
