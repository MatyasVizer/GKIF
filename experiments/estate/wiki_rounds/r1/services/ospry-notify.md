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
| Address | `http://ospry-notify:7464` |
| Write | `POST /v2/notices` |
| Read | `GET /v2/notices/{noticeId}` |
| Timeout | 5 s in production, 14 s in staging (`OSP_DELIVERY_DEADLINE_MS`) |

Look up its [rate limit, body size, memory and replicas](../limits-and-timeouts.md#limits), its [version](../releases.md#current-versions) and its [error codes](../error-codes.md).

**Name a template date.** Templates are versioned by date, and a caller that gives none gets the newest. That has changed the wording of live messages without warning more than once.

## When it is in trouble

**Mail has stopped but text messages arrive.** The mail relay has blocked the sender. The relay's own page shows the block, and restarting this service does not lift it.

**`OSP-1502`: a relay did not accept a notice in time.** The line names the relay. Also check whether the timeout setting still has the value above and whether anything was deployed in the last hour.

**`OSP-1533`: the template has no text for the requested language.** This is a refusal, not a fault.

## Dependencies

It calls none of our services. It hands messages to outside relays and repeats a failed call up to four times. [quenby-identity](quenby-identity.md), [casselyn-refunds](casselyn-refunds.md) and [lindrop-dispatch](lindrop-dispatch.md) call it. The [gateway](thrushgate.md) must not. This service must not call [pellin-catalog](pellin-catalog.md).
