---
title: Dispatch service (lindrop-dispatch)
origin: derived
derived_from:
  - repos/fulfilment/services/lindrop-dispatch/README.md
  - repos/fulfilment/services/lindrop-dispatch/docs/runbook.md
  - repos/fulfilment/services/lindrop-dispatch/openapi.json
  - repos/fulfilment/services/lindrop-dispatch/deploy/docker-compose.production.yml
  - repos/fulfilment/services/lindrop-dispatch/deploy/docker-compose.staging.yml
  - repos/fulfilment/CODEOWNERS
  - repos/fulfilment/services/lindrop-dispatch/src/handler.ts
  - repos/platform-docs/service-directory.md
  - repos/platform-docs/incidents/2026-05-06-pickup-backlog.md
---

# Dispatch service (lindrop-dispatch)

Lindrop Dispatch books carriers. It chooses a pickup slot, prints the label and follows the parcel until the carrier has it.

| Item | Value |
|---|---|
| Owner | [team-sable](../ownership.md) |
| Version | 3.8.1 |
| Port | 7450 |
| Request timeout | 25 s in production, 50 s in staging |
| Rate limit | 450 requests per minute |
| Largest request body | 8 MiB |
| Retries | 5 |
| Replicas | 2 in production, 1 in staging |
| Memory limit | 896 MiB per replica |

## Calling it

Base address: `http://lindrop-dispatch:7450`

- `POST /v3/pickup-slots` creates or replaces a record
- `GET /v3/pickup-slots/{slotId}` reads one record

Over the rate limit you get a 429; if the service runs out of time you get a 504 (`LDP-7204`). See the [API reference](../api-reference.md).

Carriers answer slowly and sometimes twice. The first answer counts and the second is filed, so the archive holds more answers than there are parcels.

## Dependencies

It calls [brindle-orders](brindle-orders.md) and [ospry-notify](ospry-notify.md), as well as the outside carriers. It repeats a failed call up to five times. [wexel-returns](wexel-returns.md) calls it. It must not call [casselyn-refunds](casselyn-refunds.md).

## When it is in trouble

**`LDP-7204`: a carrier did not confirm a slot in time.** The line names the carrier.

1. Read the carrier's name.
2. If that carrier has stopped answering, switch it off on the routing page. Parcels move to the next carrier.
3. Do not restart the service. In the [May 2026 incident](../incident-lessons.md) a restart emptied the queue view but not the queue.

Speed matters: with two production replicas and long waits, one silent carrier can use up the connections that healthy carriers need.

**`LDP-7251`: a printer rejected a label.** This is a refusal, and nothing needs restarting. The message names the parcel and the printer.

**Replicas restarted for memory.** Collect a heap report before anyone raises the memory limit.

More: [on-call cheat sheet](../on-call.md), [error codes](../error-codes.md), [configuration](../configuration.md), [limits and timeouts](../limits-and-timeouts.md).
