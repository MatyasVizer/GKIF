---
title: Lessons from incidents
origin: derived
derived_from:
  - repos/docs-site/docs/write-ups/2026-06-11-the-clock-that-would-not-sell.md
  - repos/docs-site/docs/on-call/during-the-sale.md
  - repos/docs-site/docs/on-call/after-the-hammer.md
  - repos/docs-site/docs/why/bidding-never-touches-money.md
  - repos/docs-site/docs/why/the-site-lives-elsewhere.md
  - repos/settlement/README.md
---

# Lessons from incidents

There is one written incident report so far. Two design decisions also record what went wrong before them.

## 11 June 2026: the clock that would not sell

**What happened.** At an evening sale, lot 88, a clock from a well-known film, drew ten times the usual visitors to the site. For about eleven minutes the auctioneer saw no internet bids. Nothing was lost.

| Time | Event |
|---|---|
| 19:12 | Lot 88 is called; visitors grow tenfold |
| 19:13 | The log fills with `BidAcceptTimedOut`; no bids arrive from the internet |
| 19:15 | The clerk asks for a pause |
| 19:24 | Onlookers are moved to the picture-only stream; bids arrive again |

**Cause.** Onlookers and bidders came in the same way. All 8 production replicas of [gavel](services/gavel.md) were busy with people who only wanted to look, and gavel gives up on a bid after 1200 ms. That budget is right for a bid but not for a crowd.

**What changed.** Onlookers have their own stream, which can be switched on ahead of a famous lot. The clerk keeps a short list of stories for a pause.

**Lessons**

- Switch on the picture-only stream *before* a famous lot, not after bids stop.
- The clerk is the fastest remedy: a pause buys time that no setting can.
- `BidAcceptTimedOut` can mean too many onlookers rather than a slow dependency. Ask which lot is open.
- The report did not change the time budget, and named the crowd as the problem.

## An annulled sale and a promised payout

A sale was annulled after the seller had already been told about the money. Since then [gavel](services/gavel.md) may not call [sellerpay](services/sellerpay.md), and payouts start only from a paid invoice.

**Lesson:** keep fast, reversible steps apart from slow, irreversible ones. The same thinking explains why sellerpay never retries a transfer and why you ask the bank first after a timeout.

## Bidders far away saw prices late

Bidders in Asia saw the price a moment after the room did, and complained. [frontroom](services/frontroom.md) therefore runs on Fly.io, near the bidders, at the cost of a second cloud.

**Lesson:** in a live sale, delay is a question of fairness and not only of comfort.

See also: [on-call cheat sheet](on-call.md), [forbidden calls](dependencies.md#forbidden-calls).
