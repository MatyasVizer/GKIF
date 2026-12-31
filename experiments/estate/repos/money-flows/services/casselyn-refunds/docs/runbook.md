---
title: casselyn-refunds runbook
origin: original
updated: 2026-11-30
---

# Runbook: casselyn-refunds

## Facts for the night shift

- Request timeout, production: 20 s
- Request timeout, staging: 30 s
- Replicas in production: 4
- Memory limit per replica: 512 MiB
- Port: 7436

## Symptoms

**CSR-4107** means that a request took longer than `CSR_SETTLEMENT_DEADLINE_MS` allows. Look at the slowest neighbour first. Raising the timeout hides the cause and moves the queue to the caller.

**CSR-4131** means that the request was refused for a reason given in the message.

A growing number of reserved claims means that the ledger accepts reservations but not releases. Do not release claims by hand. Fix the ledger connection and let the sweep do its work.

## Handing over

Tell Team Heron the next working day, even if the problem went away by itself.
