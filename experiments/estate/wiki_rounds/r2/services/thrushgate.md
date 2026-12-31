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

Thrushgate is the platform's only public entrance. It checks the caller's pass, adds the merchant number and forwards the request to the service that does the work. It keeps no state of its own.

| Item | Value |
|---|---|
| Owner | [team-marl](../ownership.md) |
| Calls | [quenby-identity](quenby-identity.md), [brindle-orders](brindle-orders.md), [casselyn-refunds](casselyn-refunds.md), [wexel-returns](wexel-returns.md) |
| Called by | merchants |
| Must not call | [varnholt-pricing](varnholt-pricing.md), [ospry-notify](ospry-notify.md) ([ADR 14](../dependencies.md#calls-that-are-not-allowed)) |

Look up: [address and calls](../api-reference.md), [timeout, limits and retries](../limits-and-timeouts.md), [version](../releases.md#current-versions), [error codes](../on-call.md#error-codes).

## When it is in trouble

**`THG-5043`: an upstream did not answer in time.** The line names the upstream and the pass. Check that service's health first.

**Merchants report slow pages but every service looks healthy.** Compare the gateway's own queue with the upstream latency panel. The usual cause is one slow upstream whose calls hold connections open.

**A revoked pass still works.** The gateway honours it until its local pass list is refreshed. Expect this for a short time after a revocation.

## No retries

The gateway never repeats a failed call, because a repeated write could create a second order. Merchants decide whether to try again.
