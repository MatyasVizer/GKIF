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

## The May pickup backlog, 6 May 2026

For most of an afternoon no pickup slots were confirmed. Orders came in, but labels were not printed. No parcel was lost.

**Cause.** One carrier stopped answering. [lindrop-dispatch](services/lindrop-dispatch.md) waited the full 25 seconds (production) for each request and retried up to five times. With only two production replicas, the waiting requests soon held every connection, and healthy carriers could not be reached either.

**What made it longer.** The log was full of `LDP-7204`, which was read as a fault in the service. A restart emptied the queue view but not the queue. The page was also not acknowledged within the agreed 10 minutes.

**What ended it.** Switching the carrier off on the routing page, within minutes.

**What changed.** The dispatch runbook now begins with the routing page, and the on-call guide was rewritten.

## Lessons to carry over

- **Read the message, not just the code.** `LDP-7204` names the carrier.
- **A restart does not cure a slow neighbour.**
- **Long timeouts multiplied by retries use up connections.** Few replicas make it worse.
- **One bad neighbour can block the good ones.** Isolate it first and investigate afterwards.

## Problems that became rules

Two design rules also grew out of trouble:

- **Double bookings.** The returns service and the refund service each booked a payment for one parcel. Now only [casselyn-refunds](services/casselyn-refunds.md) asks the ledger to book money for a claim (ADR 11).
- **A gateway tied to internal helpers.** Direct calls made the public entrance depend on services that merchants never see. The gateway may now call only merchant-facing services (ADR 14).

See the [on-call cheat sheet](on-call.md) and [service dependencies](dependencies.md).
