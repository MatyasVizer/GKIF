---
title: marrow-ledger runbook
origin: original
updated: 2026-09-14
---

# Runbook: marrow-ledger

## Normal operation

In production the service runs with 3 replicas, each limited to 2048 MiB of memory. Staging has a single replica.

| Setting | Production | Staging |
|---|---|---|
| Request timeout | 6 s | 18 s |

The timeout is set with `MRW_BOOKING_DEADLINE_MS` in the deployment files. The staging value is higher on purpose, because the test data store is slow.

## MRW-8015 in the log

A request ran out of time. Check, in this order:

1. whether the services it calls are healthy;
2. whether the timeout in the deployment file is still the one in the table above;
3. whether a deployment took place in the last hour.

## Other trouble

If bookings are refused in large numbers, check the day-close marker. After the day is closed the ledger refuses entries dated before the marker, and a clock that runs slow on one caller is enough.

MRW-8042 is a refusal, not a fault. The request was understood and turned down.
