---
title: On-call cheat sheet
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
---

# On-call cheat sheet

## First minutes

1. **Acknowledge within 10 minutes.** After 25 minutes without an acknowledgement, the page goes to the owning team's lead.
2. **Read the whole error line, not just the code.** The prefix names the service that *wrote* the line, which may not be the one at fault. Many messages name the slow upstream, carrier or relay.
3. **Check for a deployment in the last hour.**
4. **Do not restart by reflex.** See the table below for cases where it does harm or nothing.
5. **Copy the logs you need into the incident record the same day.** They are kept for 21 days.

## Which service, which team

| Prefix | Service | Owner | Timeout code | Port | Production timeout |
|---|---|---|---|---|---|
| THG | [thrushgate](services/thrushgate.md) | team-marl | `THG-5043` | 7401 | 15 s |
| QBY | [quenby-identity](services/quenby-identity.md) | team-marl | `QBY-3012` | 7408 | 4 s |
| BRD | [brindle-orders](services/brindle-orders.md) | team-osier | `BRD-2071` | 7415 | 8 s |
| VRN | [varnholt-pricing](services/varnholt-pricing.md) | team-osier | `VRN-6120` | 7422 | 3 s |
| PLN | [pellin-catalog](services/pellin-catalog.md) | team-osier | `PLN-1033` | 7429 | 900 ms |
| CSR | [casselyn-refunds](services/casselyn-refunds.md) | team-heron | `CSR-4107` | 7436 | 12 s |
| MRW | [marrow-ledger](services/marrow-ledger.md) | team-heron | `MRW-8015` | 7443 | 6 s |
| LDP | [lindrop-dispatch](services/lindrop-dispatch.md) | team-sable | `LDP-7204` | 7450 | 25 s |
| WXL | [wexel-returns](services/wexel-returns.md) | team-sable | `WXL-9018` | 7457 | 10 s |
| OSP | [ospry-notify](services/ospry-notify.md) | team-rook | `OSP-1502` | 7464 | 5 s |

The timeout codes all mean "ran out of time". For refusals, see [error codes](error-codes.md).

## Symptom to action

| You see | Do this |
|---|---|
| `LDP-7204` in bulk | Read the carrier's name and switch that carrier off on the routing page |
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
| Raise a timeout to silence an alert | It hides the cause and moves the queue to the caller |
| Raise a memory limit straight away | A heap report should come first |

## Afterwards

Watch any new release for 45 minutes before starting the next ([releases](releases.md)). The order, refund and returns runbooks ask you to tell the owning team the next working day, even if the problem went away. That is sensible for the other services too.
