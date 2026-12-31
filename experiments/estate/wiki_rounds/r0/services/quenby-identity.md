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
| Version | 3.1.0 |
| Port | 7408 |
| Request timeout | 4 s in production, 9 s in staging |
| Rate limit | 1800 requests per minute |
| Largest request body | 1 MiB |
| Retries | 2 |
| Replicas | 3 in production, 1 in staging |
| Memory limit | 384 MiB per replica |

## Calling it

Base address: `http://quenby-identity:7408`

- `POST /v3/merchant-sessions` creates or replaces a record
- `GET /v3/merchant-sessions/{sessionId}` reads one record

Over the rate limit you get a 429; if the service runs out of time you get a 504 (`QBY-3012`). See the [API reference](../api-reference.md).

## Dependencies

It calls [ospry-notify](ospry-notify.md) and is called by [thrushgate](thrushgate.md). Failed calls are repeated up to two times.

## When it is in trouble

**Many unknown sessions right after a deployment or restart.** Sessions live in memory and are rebuilt from the journal, so valid sessions can look unknown for a short while. Wait for the replay. If the burst does not fade, suspect a journal volume mounted read-only.

**`QBY-3012`: session lookup ran out of time.** The line names the merchant and the elapsed time. The limit is `QBY_LOOKUP_DEADLINE_MS`.

**`QBY-3055`: journal replay stopped because a checksum differs.** The line gives the entry number. The runbook classes this code as a refusal that needs no restart. Because the message concerns the replay, bring it to Team Marl if sessions stay unknown.

**Replicas restarted for memory.** Collect a heap report before anyone raises the memory limit.

More: [on-call cheat sheet](../on-call.md), [error codes](../error-codes.md), [configuration](../configuration.md), [limits and timeouts](../limits-and-timeouts.md).
