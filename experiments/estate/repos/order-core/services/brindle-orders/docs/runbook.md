---
title: brindle-orders runbook
origin: original
updated: 2026-11-30
---

# Runbook: brindle-orders

## Facts for the night shift

- Request timeout, production: 11 s
- Request timeout, staging: 20 s
- Replicas in production: 5
- Memory limit per replica: 1024 MiB
- Port: 7415

## Symptoms

**BRD-2071** means that a request took longer than `BRD_REQUEST_DEADLINE_MS` allows. Look at the slowest neighbour first. Raising the timeout hides the cause and moves the queue to the caller.

**BRD-2090** means that the request was refused for a reason given in the message.

If confirmations stall while drafts are still accepted, look at the ledger booking step. The draft is safe in that state and will confirm once the booking goes through.

## Handing over

Tell Team Osier the next working day, even if the problem went away by itself.
