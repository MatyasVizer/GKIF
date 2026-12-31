---
title: Identity service (quenby-identity)
origin: derived
derived_from:
  - repos/edge-access/services/quenby-identity/README.md
  - repos/edge-access/services/quenby-identity/docs/runbook.md
  - repos/edge-access/services/quenby-identity/openapi.json
  - repos/edge-access/services/quenby-identity/deploy/docker-compose.production.yml
  - repos/edge-access/services/quenby-identity/deploy/docker-compose.staging.yml
  - repos/edge-access/CODEOWNERS
  - repos/edge-access/services/quenby-identity/src/handler.py
  - repos/platform-docs/service-directory.md
---

# Identity service (quenby-identity)

Quenby Identity knows which merchants exist, who may act for them and which sessions are open. It issues the passes that the gateway checks.

| Item | Value |
|---|---|
| Owner | [team-marl](../ownership.md) |
| Calls | [ospry-notify](ospry-notify.md) |
| Called by | [thrushgate](thrushgate.md) |

Look up: [address and calls](../api-reference.md), [timeout, limits and retries](../limits-and-timeouts.md), [version](../releases.md#current-versions), [error codes](../on-call.md#error-codes).

## When it is in trouble

**Many unknown sessions right after a deployment or restart.** Sessions live in memory and are rebuilt from the journal, so valid sessions can look unknown for a short while. Wait for the replay. If the burst does not fade, suspect a journal volume mounted read-only.

**`QBY-3055`: journal replay stopped because a checksum differs.** The runbook calls this a refusal that needs no restart. If sessions stay unknown, take it to team-marl, because the message concerns the replay.
