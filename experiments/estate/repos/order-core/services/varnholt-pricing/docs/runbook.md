---
title: varnholt-pricing runbook
origin: original
updated: 2026-09-14
---

# Runbook: varnholt-pricing

## Normal operation

In production the service runs with 4 replicas, each limited to 640 MiB of memory. Staging has a single replica.

| Setting | Production | Staging |
|---|---|---|
| Request timeout | 3 s | 7 s |

The timeout is set with `VRN_QUOTE_DEADLINE_MS` in the deployment files. The staging value is higher on purpose, because the test data store is slow.

## VRN-6120 in the log

A request ran out of time. Check, in this order:

1. whether the services it calls are healthy;
2. whether the timeout in the deployment file is still the one in the table above;
3. whether a deployment took place in the last hour.

## Other trouble

Wrong prices are nearly always a tariff table loaded for the wrong region. Compare the tariff stamp on the quote with the stamp on the admin page before looking at the code.

VRN-6188 is a refusal, not a fault. The request was understood and turned down.
