---
title: Frequently asked questions
origin: derived
derived_from:
  - repos/platform-docs/on-call-guide.md
  - repos/platform-docs/limits-and-timeouts.md
  - repos/platform-docs/service-directory.md
  - repos/platform-docs/adr/0007-timeouts-per-environment.md
  - repos/platform-docs/adr/0011-who-may-write-to-the-ledger.md
  - repos/platform-docs/adr/0014-what-the-gateway-may-call.md
  - repos/platform-docs/incidents/2026-05-06-pickup-backlog.md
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

# Frequently asked questions

## On call

**How long do I have to acknowledge a page?**
10 minutes. After 25 minutes it goes to the owning team's lead. See [on-call and error codes](on-call.md).

**The error code belongs to service A. Is A broken?**
Not necessarily. The prefix shows who wrote the line. A timeout often means that something A called was slow. See [error codes](on-call.md#error-codes).

**Can I raise the timeout to stop the errors?**
Find the slow neighbour first. A higher value [only hides it](limits-and-timeouts.md#timeouts).

## Calling a service

**My booking timed out. Can I send it again?**
You decide, because the [ledger](services/marrow-ledger.md) cannot know whether your first attempt counted. If you have the booking number, read the booking first.

**Can I add a price or notification call to the gateway?**
No, [ADR 14](dependencies.md#calls-that-are-not-allowed) forbids both. Add the function to a merchant-facing service.

## Changing a service

**Why does my test pass in staging and time out in production?**
Production [timeouts](limits-and-timeouts.md#timeouts) are shorter. The catalogue service has 900 ms in production and 2500 ms in staging.

**How soon can I deploy after someone else?**
Once the previous release has been [watched for 45 minutes](releases.md).

**Whom do I ask about a service?**
The [owning team](ownership.md), in its channel.

## Orders, prices and articles

**Why do old quotes show old prices?**
Quotes never change. A new tariff leads to a new quote.

**Can I import only the articles that changed?**
No. An import replaces the merchant's [whole list](services/pellin-catalog.md).

**Why is my count of open drafts too high?**
It probably includes [resting drafts](services/brindle-orders.md#resting-drafts). Leave them out.

## Money, returns and messages

**Can I correct or delete a booking?**
No. Make a counter-booking that names the original.

**A claim is reserved but not released. Is the money lost?**
No. The [nightly sweep](services/casselyn-refunds.md) picks it up. Do not release it by hand.

**A return slip has been open for weeks. Is that a bug?**
No. It is waiting for a person in the warehouse to grade the goods.

**The goods were graded, but where is the refund?**
The claim was probably refused. The [refund service](services/casselyn-refunds.md) records the reason in the claim.

**Why did the wording of our mail change overnight?**
The caller probably names no [template date](services/ospry-notify.md) and so gets the newest version.
