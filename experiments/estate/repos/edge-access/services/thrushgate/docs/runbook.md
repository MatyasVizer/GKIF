---
title: thrushgate runbook
origin: original
updated: 2026-11-30
---

# Runbook: thrushgate

## Normal operation

In production the service runs with 8 replicas, each limited to 768 MiB of memory. Staging has a single replica.

| Setting | Production | Staging |
|---|---|---|
| Request timeout | 15 s | 40 s |

The timeout is set with `THG_UPSTREAM_DEADLINE_MS` in the deployment files. The staging value is higher on purpose, because the test data store is slow.

## THG-5043 in the log

A request ran out of time. Check, in this order:

1. whether the services it calls are healthy;
2. whether the timeout in the deployment file is still the one in the table above;
3. whether a deployment took place in the last hour.

## Other trouble

When merchants report slow pages but every service behind the gateway looks healthy, compare the gateway's own queue with the upstream latency panel first. Most of the time the queue is long because one upstream is slow and its calls hold connections open.

THG-4290 is a refusal, not a fault. The request was understood and turned down.
