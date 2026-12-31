---
title: casselyn-refunds
origin: original
updated: 2026-11-30
---

# casselyn-refunds

Casselyn Refunds decides whether money goes back to a merchant and makes sure it goes back once. It accepts claims, checks them and asks the ledger to book the payment.

## Interface

Version 2.4.1 offers two calls. `POST /v2/refund-requests` takes a new record and `GET /v2/refund-claims/{claimId}` returns an existing one. Both are served on port 7436.

Bodies larger than 4 MiB are refused, and a caller that sends more than 600 requests per minute is told to slow down.

## Behaviour towards others

At run time it calls marrow-ledger, brindle-orders and ospry-notify. It retries up to three times when a call fails, waiting a little longer each time.

casselyn-refunds must not be called from lindrop-dispatch.

## Background

A claim is settled in two steps, reserve and release. A claim that is reserved but not released is not lost; the nightly sweep picks it up.

Maintained by Team Heron.
