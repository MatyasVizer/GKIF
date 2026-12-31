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

Quenby Identity knows which merchants exist, who may act for them and which sessions are open. It issues the passes that the [gateway](thrushgate.md) checks.

| Item | Value |
|---|---|
| Owner | [team-marl](../ownership.md) |
| Address | `http://quenby-identity:7408` |
| Write | `POST /v3/merchant-sessions` |
| Read | `GET /v3/merchant-sessions/{sessionId}` |
| Timeout | 4 s in production, 9 s in staging (`QBY_LOOKUP_DEADLINE_MS`) |

Look up its [rate limit, body size, memory and replicas](../limits-and-timeouts.md#limits), its [version](../releases.md#current-versions) and its [error codes](../error-codes.md).

## When it is in trouble

**Many unknown sessions right after a deployment or restart.** Sessions live in memory and are rebuilt from the journal, so valid sessions can look unknown for a short while. Wait for the replay. If the burst does not fade, suspect a journal volume mounted read-only.

**`QBY-3012`: session lookup ran out of time.** The line names the merchant and the elapsed time.

**`QBY-3055`: journal replay stopped because a checksum differs.** The line gives the entry number. The runbook classes this code as a refusal that needs no restart. Because the message concerns the replay, bring it to Team Marl if sessions stay unknown.

**Replicas restarted for memory.** Collect a heap report before anyone raises the memory limit.

## Dependencies

It calls [ospry-notify](ospry-notify.md) and repeats a failed call up to two times. [thrushgate](thrushgate.md) calls it.
