---
title: ADR 11, who may write to the ledger
origin: original
updated: 2026-09-14
---

# ADR 11: who may write to the ledger

Status: accepted

## Context

Returned goods sometimes lead to a payment. The first design of the returns service booked that payment itself. Two bookings for one parcel were the result, because the refund service had booked it as well.

## Decision

marrow-ledger must not be called from wexel-returns. The returns service opens a claim with casselyn-refunds, and only the refund service asks the ledger to book money for a claim.

marrow-ledger does not retry on its own account. The caller decides whether to repeat a booking.

## Consequences

The returns service cannot say whether money was paid. It can only name the claim.
