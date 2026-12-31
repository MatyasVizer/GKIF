---
title: On-call and error codes
origin: derived
derived_from:
  - repos/platform-docs/on-call-guide.md
  - repos/platform-docs/incidents/2026-05-06-pickup-backlog.md
  - repos/edge-access/services/thrushgate/docs/runbook.md
  - repos/edge-access/services/quenby-identity/docs/runbook.md
  - repos/order-core/services/brindle-orders/docs/runbook.md
  - repos/order-core/services/varnholt-pricing/docs/runbook.md
  - repos/order-core/services/pellin-catalog/docs/runbook.md
  - repos/money-flows/services/casselyn-refunds/docs/runbook.md
  - repos/money-flows/services/marrow-ledger/docs/runbook.md
  - repos/fulfilment/services/lindrop-dispatch/docs/runbook.md
  - repos/fulfilment/services/wexel-returns/docs/runbook.md
  - repos/fulfilment/services/ospry-notify/docs/runbook.md
  - repos/edge-access/services/thrushgate/src/handler.ts
  - repos/edge-access/services/quenby-identity/src/handler.py
  - repos/order-core/services/brindle-orders/src/handler.py
  - repos/order-core/services/varnholt-pricing/src/handler.ts
  - repos/order-core/services/pellin-catalog/src/handler.ts
  - repos/money-flows/services/casselyn-refunds/src/handler.py
  - repos/money-flows/services/marrow-ledger/src/handler.py
  - repos/fulfilment/services/lindrop-dispatch/src/handler.ts
  - repos/fulfilment/services/wexel-returns/src/handler.py
  - repos/fulfilment/services/ospry-notify/src/handler.ts
  - repos/edge-access/services/thrushgate/openapi.yaml
  - repos/edge-access/services/quenby-identity/openapi.json
  - repos/order-core/services/brindle-orders/openapi.yaml
  - repos/order-core/services/varnholt-pricing/openapi.json
  - repos/order-core/services/pellin-catalog/openapi.yaml
  - repos/money-flows/services/casselyn-refunds/openapi.json
  - repos/money-flows/services/marrow-ledger/openapi.yaml
  - repos/fulfilment/services/lindrop-dispatch/openapi.json
  - repos/fulfilment/services/wexel-returns/openapi.yaml
  - repos/fulfilment/services/ospry-notify/openapi.json
  - repos/edge-access/services/quenby-identity/src/calls.py
  - repos/fulfilment/services/wexel-returns/src/calls.py
  - repos/money-flows/services/casselyn-refunds/src/calls.py
  - repos/money-flows/services/marrow-ledger/src/calls.py
  - repos/order-core/services/brindle-orders/src/calls.py
  - repos/platform-docs/adr/0011-who-may-write-to-the-ledger.md
  - repos/platform-docs/adr/0014-what-the-gateway-may-call.md
---

# On-call and error codes

## First minutes

1. **Acknowledge within 10 minutes.** After 25 minutes, the page goes to the owning team's lead.
2. **Read the whole error line, not just the code.** The prefix names the service that *wrote* the line, which may not be the one at fault. Many messages name the slow neighbour, carrier or relay.
3. **For a timeout code, check in this order:** the service named in the line (or the slowest neighbour), whether the timeout setting still has its [documented value](limits-and-timeouts.md#timeouts), and what was deployed in the last hour. For any other page, check recent deployments too.
4. **Do not restart by reflex.** See the last column [below](#symptom-to-action).
5. **Copy the logs you need into the incident record the same day.** They are kept for 21 days.

## Symptom to action

The service pages give the details.

| You see | Do this | Do not |
|---|---|---|
| `LDP-7204` in bulk | Read the carrier's name and [switch that carrier off](services/lindrop-dispatch.md) on the routing page | Restart: it empties the queue view, not the queue |
| Slow pages, all services look healthy | Look for [one slow upstream](services/thrushgate.md) | |
| Unknown sessions after a deployment | Wait for the [journal replay](services/quenby-identity.md); if they do not fade, check for a read-only journal volume | |
| Orders stay drafts | Check the [ledger booking step](services/brindle-orders.md); the drafts are safe | |
| Wrong prices | Compare the [tariff stamp](services/varnholt-pricing.md) on the quote with the admin page | |
| Slow catalogue reads | Let the [import](services/pellin-catalog.md) finish | Restart: the index rebuild begins again |
| Reserved claims keep growing | Fix the ledger connection; the [nightly sweep](services/casselyn-refunds.md) does the rest | Release claims by hand |
| Many `MRW-8042` | Check the [day-close marker](services/marrow-ledger.md) and the callers' clocks | |
| Graded slip without a refund | Read the claim in the [refund service](services/casselyn-refunds.md) | |
| Mail stops, text messages arrive | Look for a block on the [mail relay's own page](services/ospry-notify.md) | Restart: it does not lift the block |
| Replicas restarted for memory | Collect a heap report | Raise the memory limit before you have the report |
| Any timeout alert | Find the slow neighbour | Raise the timeout: it [hides the cause](limits-and-timeouts.md#timeouts) |

## Error codes

Every service has two codes. To find the owner, see [ownership](ownership.md).

- **Timeout:** the service ran out of time. API callers see a 504. The message includes the elapsed milliseconds.
- **Refusal:** the service answered no. The service is not at fault, so look at the request.

| Service | Timeout | What the message says | Refusal | Reason |
|---|---|---|---|---|
| [thrushgate](services/thrushgate.md) | `THG-5043` | Which upstream gave no reply, and for which pass | `THG-4290` | Merchant over its allowance (429) |
| [quenby-identity](services/quenby-identity.md) | `QBY-3012` | Session lookup abandoned, and for which merchant | `QBY-3055` | Journal replay stopped at an entry whose checksum differs; gives the entry number |
| [brindle-orders](services/brindle-orders.md) | `BRD-2071` | Draft not confirmed, and which upstream was silent | `BRD-2090` | Unknown article; gives the line, draft and article |
| [varnholt-pricing](services/varnholt-pricing.md) | `VRN-6120` | Quote dropped, article data missing | `VRN-6188` | No tariff for the zone on that date |
| [pellin-catalog](services/pellin-catalog.md) | `PLN-1033` | Which article was not read; gives the index generation | `PLN-1077` | Row without a handling class; gives the import and row |
| [casselyn-refunds](services/casselyn-refunds.md) | `CSR-4107` | Settlement of a claim not acknowledged | `CSR-4131` | Claim already released; gives the claim and booking |
| [marrow-ledger](services/marrow-ledger.md) | `MRW-8015` | Booking left open, journal write too slow | `MRW-8042` | Booking dated before the day-close |
| [lindrop-dispatch](services/lindrop-dispatch.md) | `LDP-7204` | Which carrier did not confirm which slot | `LDP-7251` | Label rejected; gives the parcel and printer |
| [wexel-returns](services/wexel-returns.md) | `WXL-9018` | Slip graded but claim not opened | `WXL-9040` | Slip scanned without a parcel; gives the slip and dock |
| [ospry-notify](services/ospry-notify.md) | `OSP-1502` | Which relay did not accept the notice | `OSP-1533` | Template has no text for the language |

**`QBY-3055` is the exception.** The runbook lists it as a refusal that needs no restart, but its message is about the service's own journal. If sessions stay unknown, take it to team-marl.

**"Gave up after N repeats".** The Python services can also log `<prefix> call gave up after N repeats`, without a number after the prefix. A call to another service failed on every attempt.

## Afterwards

Tell the owning team the next working day, even if the problem went away. The order, refund and returns runbooks ask for this, and it is sensible for the other services too. If you released a fix, follow the [release rules](releases.md).

## Lessons from the May pickup backlog

On 6 May 2026, no pickup slots were confirmed for most of an afternoon. Orders came in, but no labels were printed. No parcel was lost.

- **Cause:** one carrier stopped answering. [lindrop-dispatch](services/lindrop-dispatch.md) waited the full 25 seconds (production) for each request and retried up to five times. It has only two production replicas, so waiting requests soon held every connection and blocked healthy carriers too.
- **Delay:** people read `LDP-7204` as a fault in the service and restarted it. Nobody acknowledged the page within 10 minutes.
- **Fix:** switching the carrier off on the routing page ended it within minutes. The dispatch runbook now begins with that page, and the source on-call guide was rewritten.

**Remember:** a restart does not cure a slow neighbour. Long timeouts multiplied by retries use up connections, and few replicas make it worse. Isolate a bad neighbour first and investigate afterwards.
