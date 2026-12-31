---
title: quenby-identity runbook
origin: original
updated: 2026-09-14
---

# Runbook: quenby-identity

## When you are paged

A burst of unknown sessions straight after a deployment is normal and fades as the journal is replayed. If it does not fade, the journal volume is probably mounted read-only.

## Timeouts

A request to quenby-identity is given 4 seconds in production. In staging it is given 9 seconds, because the machines there are shared. The key is `QBY_LOOKUP_DEADLINE_MS`. When the time is up the log shows QBY-3012.

The service retries up to two times when a call fails, waiting a little longer each time.

## Capacity

Production runs 3 replicas. The memory limit per replica is 384 MiB. If replicas are restarted for memory, collect a heap report before raising the limit.

## Codes

- QBY-3012: out of time, see above.
- QBY-3055: the request was refused. Nothing needs to be restarted.
