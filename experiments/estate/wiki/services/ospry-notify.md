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

**Name a template date.** Templates are versioned by date, and a caller that gives none gets the newest. That has changed the wording of live messages without warning more than once.

| Item | Value |
|---|---|
| Owner | [team-rook](../ownership.md) |
| Calls | none of our services; hands messages to outside relays |
| Called by | [quenby-identity](quenby-identity.md), [casselyn-refunds](casselyn-refunds.md), [lindrop-dispatch](lindrop-dispatch.md) |
| Must not be called by | [thrushgate](thrushgate.md) ([ADR 14](../dependencies.md#calls-that-are-not-allowed)) |
| Must not call | [pellin-catalog](pellin-catalog.md) |

Look up: [address and calls](../api-reference.md), [timeout, limits and retries](../limits-and-timeouts.md), [version](../releases.md#current-versions), [error codes](../on-call.md#error-codes).

## When it is in trouble

**Mail has stopped but text messages arrive.** The mail relay has blocked the sender. The relay's own page shows the block, and restarting this service does not lift it.
