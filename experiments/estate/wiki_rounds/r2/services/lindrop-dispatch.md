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
| Calls | [brindle-orders](brindle-orders.md), [ospry-notify](ospry-notify.md), outside carriers |
| Called by | [wexel-returns](wexel-returns.md) |
| Must not call | [casselyn-refunds](casselyn-refunds.md) |

Look up: [address and calls](../api-reference.md), [timeout, limits and retries](../limits-and-timeouts.md), [version](../releases.md#current-versions), [error codes](../on-call.md#error-codes).

## When it is in trouble

**`LDP-7204`: a carrier did not confirm a slot in time.** Act quickly: with two production replicas and long waits, one silent carrier can use up the connections that healthy carriers need.

1. Read the carrier's name in the log line.
2. If that carrier has stopped answering, switch it off on the routing page. Parcels move to the next carrier.
3. Do not restart the service. In the [May 2026 incident](../incident-lessons.md) a restart emptied the queue view but not the queue.

**`LDP-7251`: a printer rejected a label.** This is a refusal, and nothing needs restarting.

## Double answers

Carriers answer slowly and sometimes twice. The first answer counts and the second is filed, so the archive holds more answers than there are parcels.
