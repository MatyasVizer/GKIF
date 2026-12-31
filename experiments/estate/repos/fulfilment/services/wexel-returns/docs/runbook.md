---
title: wexel-returns runbook
origin: original
updated: 2026-11-30
---

# Runbook: wexel-returns

## Facts for the night shift

- Request timeout, production: 10 s
- Request timeout, staging: 35 s
- Replicas in production: 2
- Memory limit per replica: 448 MiB
- Port: 7457

## Symptoms

**WXL-9018** means that a request took longer than `WXL_INTAKE_DEADLINE_MS` allows. Look at the slowest neighbour first. Raising the timeout hides the cause and moves the queue to the caller.

**WXL-9040** means that the request was refused for a reason given in the message.

Slips that were graded but have no refund point to a refused claim. The reason is in the claim, not in the slip, so begin with the refund service.

## Handing over

Tell Team Sable the next working day, even if the problem went away by itself.
