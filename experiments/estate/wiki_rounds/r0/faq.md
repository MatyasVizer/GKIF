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
10 minutes. After 25 minutes without an acknowledgement it goes to the owning team's lead. See the [cheat sheet](on-call.md).

**The log is full of `LDP-7204`. Should I restart dispatch?**
No. The line names a carrier that is not answering. Switch that carrier off on the routing page. See [lessons from incidents](incident-lessons.md).

**The error code belongs to service A. Is A broken?**
Not necessarily. The prefix shows who wrote the line. A timeout often means that something A called was slow. See [error codes](error-codes.md).

**Can I raise the timeout to stop the errors?**
You would hide the cause and move the queue to the caller. Find the slow neighbour first.

**How long are logs kept?**
21 days. Copy what you need into the incident record the same day.

## Calling services

**Why does my test pass in staging and time out in production?**
Production timeouts are shorter. The catalogue, for instance, has 900 ms in production and 2500 ms in staging. See [limits and timeouts](limits-and-timeouts.md).

**I got a 429. What now?**
You are over that service's rate limit, so slow down. The limits range from 350 requests per minute (returns) to 5200 (notifications).

**My booking timed out. Can I send it again?**
The ledger leaves that to you, because it cannot know whether your first attempt counted. Read the booking with `GET /v6/bookings/{bookingNo}` if you have its number, and only then decide. See [marrow-ledger](services/marrow-ledger.md).

**Does the gateway retry for merchants?**
No. A repeated write could create a second order.

**Can I add a price or notification call to the gateway?**
No, [ADR 14's rule](dependencies.md) forbids both. Add the function to a merchant-facing service.

## Orders, prices and articles

**Why do old quotes show old prices?**
Quotes never change. A new tariff leads to a new quote. See [varnholt-pricing](services/varnholt-pricing.md).

**Why are prices suddenly wrong?**
Most often the tariff table was loaded for the wrong region. Compare the tariff stamp on the quote with the admin page.

**Can I import only the articles that changed?**
No. An import replaces the merchant's whole list, and one bad row causes the whole file to be refused. See [pellin-catalog](services/pellin-catalog.md).

**Why is my count of open drafts too high?**
It probably includes resting drafts, which are inactive but never deleted. Leave them out. See [brindle-orders](services/brindle-orders.md).

## Money, returns and messages

**Can I correct or delete a booking?**
No. Make a counter-booking that names the original.

**A claim is reserved but not released. Is the money lost?**
No. The nightly sweep picks it up. Do not release it by hand. See [casselyn-refunds](services/casselyn-refunds.md).

**A return slip has been open for weeks. Is that a bug?**
No. It is waiting for a person in the warehouse to grade the goods. See [wexel-returns](services/wexel-returns.md).

**The goods were graded, but where is the refund?**
Look at the claim in the refund service. It was probably refused, and the reason is recorded there.

**Why did the wording of our mail change overnight?**
The caller probably names no template date and so gets the newest version. See [ospry-notify](services/ospry-notify.md).

## Everyday work

**A session is valid but reported as unknown. Why?**
quenby-identity was probably restarted and is still replaying its journal. This passes. See [quenby-identity](services/quenby-identity.md).

**How soon can I deploy after someone else?**
Once the previous release has been watched for 45 minutes. See [releases](releases.md).

**Whom do I ask about a service?**
The owning team, in its channel. See [ownership and contacts](ownership.md).
