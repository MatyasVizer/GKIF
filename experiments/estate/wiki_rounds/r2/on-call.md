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
---

# On-call and error codes

## First minutes

1. **Acknowledge within 10 minutes.** After 25 minutes without an acknowledgement, the page goes to the owning team's lead.
2. **Read the whole error line, not just the code.** The prefix names the service that *wrote* the line, which may not be the one at fault. Many messages name the slow neighbour, carrier or relay.
3. **For a timeout code, check three things in order:** the service named in the line (or the slowest neighbour), whether the timeout setting still has its [documented value](limits-and-timeouts.md#timeouts), and whether anything was deployed in the last hour. For any other page, check recent deployments too.
4. **Do not restart by reflex.** See [Do not](#do-not).
5. **Copy the logs you need into the incident record the same day.** They are kept for 21 days.

## Symptom to action

| You see | Do this |
|---|---|
| `LDP-7204` in bulk | Read the carrier's name and [switch that carrier off](services/lindrop-dispatch.md) on the routing page |
| Slow pages, all services look healthy | Compare the gateway's queue with the upstream latency panel; look for one slow upstream |
| Unknown sessions after a deployment | Wait for the journal replay; if it does not fade, check for a read-only journal volume |
| Orders stay drafts | Check the ledger booking step; the drafts are safe |
| Wrong prices | Compare the tariff stamp on the quote with the admin page |
| Slow catalogue reads | Check the import page and let the import finish |
| Reserved claims keep growing | Fix the ledger connection; the nightly sweep does the rest |
| Many `MRW-8042` | Check the day-close marker and the callers' clocks |
| Graded slip without a refund | Read the claim in the refund service |
| Mail stops, text messages arrive | Look for a block on the mail relay's own page |

## Do not

| Do not | Because |
|---|---|
| Restart lindrop-dispatch for a silent carrier | It empties the queue view, not the queue |
| Restart pellin-catalog during an import | The index rebuild begins again |
| Restart ospry-notify for blocked mail | It does not lift the relay's block |
| Release refund claims by hand | The sweep handles them once the ledger connection works |
| Raise a timeout to silence an alert | It [hides the cause](limits-and-timeouts.md#timeouts) |
| Raise the memory limit when replicas are restarted for memory | Someone must collect a heap report first |

## Error codes

Every service has two codes:

- **Timeout:** the service ran out of time. API callers see a 504. The message includes the elapsed milliseconds.
- **Refusal:** the service answered no. This is not a fault in the service, so look at the request.

| Service | Owner | Timeout | What the message says | Refusal | Reason |
|---|---|---|---|---|---|
| [thrushgate](services/thrushgate.md) | team-marl | `THG-5043` | Which upstream gave no reply, and for which pass | `THG-4290` | Merchant over its allowance (429) |
| [quenby-identity](services/quenby-identity.md) | team-marl | `QBY-3012` | Session lookup abandoned, and for which merchant | `QBY-3055` | Journal replay stopped at an entry whose checksum differs; gives the entry number |
| [brindle-orders](services/brindle-orders.md) | team-osier | `BRD-2071` | Draft not confirmed, and which upstream was silent | `BRD-2090` | Unknown article; gives the line, draft and article |
| [varnholt-pricing](services/varnholt-pricing.md) | team-osier | `VRN-6120` | Quote dropped, article data missing | `VRN-6188` | No tariff for the zone on that date |
| [pellin-catalog](services/pellin-catalog.md) | team-osier | `PLN-1033` | Which article was not read; gives the index generation | `PLN-1077` | Row without a handling class; gives the import and row |
| [casselyn-refunds](services/casselyn-refunds.md) | team-heron | `CSR-4107` | Settlement of a claim not acknowledged | `CSR-4131` | Claim already released; gives the claim and booking |
| [marrow-ledger](services/marrow-ledger.md) | team-heron | `MRW-8015` | Booking left open, journal write too slow | `MRW-8042` | Booking dated before the day-close |
| [lindrop-dispatch](services/lindrop-dispatch.md) | team-sable | `LDP-7204` | Which carrier did not confirm which slot | `LDP-7251` | Label rejected; gives the parcel and printer |
| [wexel-returns](services/wexel-returns.md) | team-sable | `WXL-9018` | Slip graded but claim not opened | `WXL-9040` | Slip scanned without a parcel; gives the slip and dock |
| [ospry-notify](services/ospry-notify.md) | team-rook | `OSP-1502` | Which relay did not accept the notice | `OSP-1533` | Template has no text for the language |

**`QBY-3055` is the exception.** The runbook lists it as a refusal that needs no restart, but its message is about the service's own journal. If sessions stay unknown, take it to team-marl.

**"Gave up after N repeats".** The Python services can also log `<prefix> call gave up after N repeats`, without a number after the prefix. A call to another service failed on every attempt.

## Afterwards

Tell the owning team the next working day, even if the problem went away. The order, refund and returns runbooks ask for this, and it is sensible for the other services too. If you released a fix, follow the [release rules](releases.md).
