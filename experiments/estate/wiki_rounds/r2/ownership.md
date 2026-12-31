---
title: Ownership and contacts
origin: derived
derived_from:
  - repos/edge-access/CODEOWNERS
  - repos/fulfilment/CODEOWNERS
  - repos/money-flows/CODEOWNERS
  - repos/order-core/CODEOWNERS
  - repos/platform-docs/service-directory.md
  - repos/platform-docs/on-call-guide.md
  - repos/edge-access/services/thrushgate/README.md
  - repos/edge-access/services/quenby-identity/README.md
  - repos/order-core/services/brindle-orders/README.md
  - repos/order-core/services/varnholt-pricing/README.md
  - repos/order-core/services/pellin-catalog/README.md
  - repos/money-flows/services/casselyn-refunds/README.md
  - repos/money-flows/services/marrow-ledger/README.md
  - repos/fulfilment/services/lindrop-dispatch/README.md
  - repos/fulfilment/services/wexel-returns/README.md
  - repos/fulfilment/services/ospry-notify/README.md
  - repos/order-core/services/brindle-orders/docs/runbook.md
  - repos/money-flows/services/casselyn-refunds/docs/runbook.md
  - repos/fulfilment/services/wexel-returns/docs/runbook.md
---

# Ownership and contacts

| Team | Area | Services | Repository |
|---|---|---|---|
| team-marl | Edge and access | [thrushgate](services/thrushgate.md), [quenby-identity](services/quenby-identity.md) | `edge-access` |
| team-osier | Ordering | [brindle-orders](services/brindle-orders.md), [varnholt-pricing](services/varnholt-pricing.md), [pellin-catalog](services/pellin-catalog.md) | `order-core` |
| team-heron | Money movement | [casselyn-refunds](services/casselyn-refunds.md), [marrow-ledger](services/marrow-ledger.md) | `money-flows` |
| team-sable | Warehouse and carriers | [lindrop-dispatch](services/lindrop-dispatch.md), [wexel-returns](services/wexel-returns.md) | `fulfilment` |
| team-rook | Messaging | [ospry-notify](services/ospry-notify.md) | `fulfilment` |

## Reaching a team

- **Questions:** write in the team's channel, not to individuals.
- **Reviews:** `CODEOWNERS` in each repository assigns every service folder to a team, for example `@tarnwick/team-heron`. The last matching line wins.
- **Pages:** see the [on-call cheat sheet](on-call.md) for escalation and follow-up.

The source documents give no channel names, telephone numbers or names of team leads, so they are missing here too.

## What the repositories hold

Each service folder holds a README, a runbook in `docs/`, an API description, deployment files and the source. A fifth repository, `platform-docs`, holds decisions (ADRs), incident reviews, the on-call guide and shared tables.
