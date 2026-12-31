---
title: ospry-notify runbook
origin: original
updated: 2026-09-14
---

# Runbook: ospry-notify

## Normal operation

In production the service runs with 3 replicas, each limited to 320 MiB of memory. Staging has a single replica.

| Setting | Production | Staging |
|---|---|---|
| Request timeout | 5 s | 14 s |

The timeout is set with `OSP_DELIVERY_DEADLINE_MS` in the deployment files. The staging value is higher on purpose, because the test data store is slow.

## OSP-1502 in the log

A request ran out of time. Check, in this order:

1. whether the services it calls are healthy;
2. whether the timeout in the deployment file is still the one in the table above;
3. whether a deployment took place in the last hour.

## Other trouble

If merchants stop receiving mail but text messages arrive, the mail relay has blocked the sender. The relay's own page shows the block; restarting this service does not lift it.

OSP-1533 is a refusal, not a fault. The request was understood and turned down.
