---
title: pellin-catalog runbook
origin: original
updated: 2026-09-14
---

# Runbook: pellin-catalog

## When you are paged

Slow reads usually mean that a large import is rebuilding the index. The import page shows progress; let it finish rather than restarting the service, because a restart begins again.

## Timeouts

A request to pellin-catalog is given 900 milliseconds in production. In staging it is given 2500 milliseconds, because the machines there are shared. The key is `PLN_READ_DEADLINE_MS`. When the time is up the log shows PLN-1033.

The service retries up to two times when a call fails, waiting a little longer each time.

## Capacity

Production runs 3 replicas. The memory limit per replica is 1536 MiB. If replicas are restarted for memory, collect a heap report before raising the limit.

## Codes

- PLN-1033: out of time, see above.
- PLN-1077: the request was refused. Nothing needs to be restarted.
