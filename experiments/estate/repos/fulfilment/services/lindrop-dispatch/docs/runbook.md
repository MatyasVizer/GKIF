---
title: lindrop-dispatch runbook
origin: original
updated: 2026-11-30
---

# Runbook: lindrop-dispatch

## When you are paged

When one carrier stops answering, switch that carrier off on the routing page. Parcels then move to the next carrier. Leaving it on fills the queue for everyone.

## Timeouts

A request to lindrop-dispatch is given 25 seconds in production. In staging it is given 50 seconds, because the machines there are shared. The key is `LDP_CARRIER_DEADLINE_MS`. When the time is up the log shows LDP-7204.

The service retries up to five times when a call fails, waiting a little longer each time.

## Capacity

Production runs 2 replicas. The memory limit per replica is 1280 MiB. If replicas are restarted for memory, collect a heap report before raising the limit.

## Codes

- LDP-7204: out of time, see above.
- LDP-7251: the request was refused. Nothing needs to be restarted.
