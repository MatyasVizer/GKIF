---
title: Service dependencies
origin: derived
derived_from:
  - repos/tech-guide/explanation/the-path-of-a-hire.md
  - repos/tech-guide/explanation/calls.puml
  - repos/tech-guide/explanation/closed-doors.md
  - repos/tech-guide/choices/2025-03-only-the-hire-desk-touches-deposits.md
  - repos/tech-guide/choices/2025-06-the-public-pages-do-not-see-the-fleet.md
  - repos/tech-guide/how-to/alerts/invoice-post-timed-out.md
  - repos/tech-guide/how-to/alerts/card-hold-timed-out.md
  - repos/tech-guide/how-to/alerts/score-fetch-timed-out.md
---

# Service dependencies

## Who calls whom

| Service | Calls | Is called by |
|:--|:--|:--|
| [hire-desk](services/hire-desk.md) | price-list, machine-register, deposit-box | haulage-planner, invoice-press, credit-watch, web-counter |
| [machine-register](services/machine-register.md) | none | hire-desk, yard-board, workshop-queue, machine-pulse |
| [price-list](services/price-list.md) | none | hire-desk, invoice-press, web-counter |
| [yard-board](services/yard-board.md) | machine-register | workshop-queue, haulage-planner, web-counter |
| [workshop-queue](services/workshop-queue.md) | machine-register, yard-board | machine-pulse |
| [haulage-planner](services/haulage-planner.md) | hire-desk, yard-board | none |
| [machine-pulse](services/machine-pulse.md) | machine-register, workshop-queue | none |
| [invoice-press](services/invoice-press.md) | hire-desk, price-list | none |
| [deposit-box](services/deposit-box.md) | none | hire-desk |
| [credit-watch](services/credit-watch.md) | hire-desk | none |
| [web-counter](services/web-counter.md) | hire-desk, price-list, yard-board | none |

Three services also rely on outside parties: deposit-box on the card bank, invoice-press on the bookkeeping package, and credit-watch on the credit agency.

## How trouble spreads

A slow service makes its callers time out as well, so follow the "Calls" column to the end of the chain before blaming the service that alerted.

**machine-register** has the widest reach. Four services call it directly, and all the remaining callers of hire-desk and yard-board depend on it indirectly. Only price-list and deposit-box do not depend on it at all. The [incident of February 2026](lessons-from-incidents.md) showed what that means.

## Forbidden calls

| Caller | Must never call | Reason, where recorded |
|:--|:--|:--|
| web-counter | machine-register | It knows what we paid for each machine and what is wrong with it |
| web-counter | haulage-planner | Trips contain other customers' addresses |
| workshop-queue | deposit-box | Repair costs are settled through the depot and the contract, not taken straight from the deposit |
| machine-pulse | hire-desk | Not recorded |
| yard-board | invoice-press | Not recorded |

**Nothing technical prevents these calls.** Reviewers are the only safeguard, so check this table when a change adds a call between services.

Other new calls are allowed if there is a reason. The guiding idea is that a service may look back at an earlier step of a hire, but should not need to know about later ones. See the [platform overview](platform-overview.md).
