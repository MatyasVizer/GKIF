---
title: Lessons from incidents
origin: derived
derived_from:
  - repos/platform-docs/incidents/2026-05-06-pickup-backlog.md
  - repos/platform-docs/adr/0011-who-may-write-to-the-ledger.md
  - repos/platform-docs/adr/0014-what-the-gateway-may-call.md
  - repos/platform-docs/on-call-guide.md
  - repos/fulfilment/services/lindrop-dispatch/docs/runbook.md
---

# Lessons from incidents

## What to remember

- **Read the message, not just the code.** `LDP-7204` names the carrier.
- **A restart does not cure a slow neighbour.**
- **Long timeouts multiplied by retries use up connections.** Few replicas make it worse.
- **One bad neighbour can block the good ones.** Isolate it first and investigate afterwards.

## The May pickup backlog, 6 May 2026

For most of an afternoon no pickup slots were confirmed. Orders came in, but labels were not printed. No parcel was lost.

| | |
|---|---|
| **Cause** | One carrier stopped answering. [lindrop-dispatch](services/lindrop-dispatch.md) waited the full 25 seconds (production) for each request and retried up to five times. With only two production replicas, the waiting requests soon held every connection, so healthy carriers could not be reached either. |
| **What made it longer** | People read `LDP-7204` as a fault in the service. A restart emptied the queue view but not the queue. Nobody acknowledged the page within the agreed 10 minutes. |
| **What ended it** | Switching the carrier off on the routing page, within minutes. |
| **What changed** | The dispatch runbook now begins with the routing page, and the [on-call guide](on-call.md) was rewritten. |

## Problems that became rules

Double bookings led to ADR 11, and a gateway tied to internal helpers led to ADR 14. See [calls that are not allowed](dependencies.md#calls-that-are-not-allowed).
