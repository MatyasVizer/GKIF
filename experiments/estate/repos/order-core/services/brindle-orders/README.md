---
title: brindle-orders
origin: original
updated: 2026-11-30
---

# brindle-orders

Brindle Orders takes an order from first draft to confirmed. It owns the draft, the line items and the confirmation number, and nothing else.

## Interface

Version 2.7.3 offers two calls. `POST /v2/order-drafts` takes a new record and `GET /v2/order-drafts/{draftId}` returns an existing one. Both are served on port 7415.

Bodies larger than 2 MiB are refused, and a caller that sends more than 1500 requests per minute is told to slow down.

## Behaviour towards others

At run time it calls varnholt-pricing and marrow-ledger. It retries up to three times when a call fails, waiting a little longer each time.



## Background

A draft without activity is not deleted; it is marked as resting and wakes up when the merchant returns. Reports that count open drafts must leave resting ones out.

Maintained by Team Osier.
