---
title: Edge gateway (thrushgate)
origin: derived
derived_from:
  - repos/edge-access/services/thrushgate/README.md
  - repos/edge-access/services/thrushgate/docs/runbook.md
  - repos/edge-access/services/thrushgate/openapi.yaml
  - repos/edge-access/services/thrushgate/deploy/production/deployment.yaml
  - repos/edge-access/services/thrushgate/deploy/staging/deployment.yaml
  - repos/edge-access/CODEOWNERS
  - repos/edge-access/services/thrushgate/src/handler.ts
  - repos/platform-docs/service-directory.md
  - repos/platform-docs/adr/0014-what-the-gateway-may-call.md
---

# Edge gateway (thrushgate)

Thrushgate, also called the edge gateway, is the platform's only public entrance. It checks the caller's pass, adds the merchant number to the request and forwards it to the service that does the work. It keeps no state of its own.

| Item | Value |
|---|---|
| Owner | [team-marl](../ownership.md) |
| Version | 4.2.0 |
| Port | 7401 |
| Request timeout | 15 s in production, 40 s in staging |
| Rate limit | 2400 requests per minute |
| Largest request body | 6 MiB |
| Retries | none |
| Replicas | 6 in production, 1 in staging |
| Memory limit | 768 MiB per replica |

## Calling it

Base address: `http://thrushgate:7401`

- `POST /v4/passes` creates or replaces a record
- `GET /v4/passes/{passId}` reads one record

Over the rate limit you get a 429; if the service runs out of time you get a 504 (`THG-5043`). See the [API reference](../api-reference.md).

A merchant over its allowance gets a 429, logged as `THG-4290`. The gateway never repeats a failed call, because a repeated write could create a second order. Merchants have to decide for themselves whether to try again.

## Dependencies

It calls [quenby-identity](quenby-identity.md), [brindle-orders](brindle-orders.md), [casselyn-refunds](casselyn-refunds.md) and [wexel-returns](wexel-returns.md). Its own callers are merchants.

It must not call [varnholt-pricing](varnholt-pricing.md) or [ospry-notify](ospry-notify.md). ADR 14 limits the gateway to services with a merchant-facing interface: prices reach merchants through the order service, and messages are sent by whichever service knows the reason for them. A new public function therefore starts in a merchant-facing service, not here.

## When it is in trouble

**`THG-5043`: an upstream did not answer in time.** The log line names the upstream and the pass. Check that service's health first, then whether `THG_UPSTREAM_DEADLINE_MS` still has the value above, then whether anything was deployed in the last hour.

**Merchants report slow pages but every service looks healthy.** Compare the gateway's own queue with the upstream latency panel. The usual cause is one slow upstream whose calls hold connections open.

**`THG-4290`: merchant over its allowance.** This is a refusal, not a fault.

**A revoked pass still works.** The gateway honours it until its local pass list is refreshed. This is expected for a short time after a revocation.

More: [on-call cheat sheet](../on-call.md), [error codes](../error-codes.md), [configuration](../configuration.md), [limits and timeouts](../limits-and-timeouts.md).
