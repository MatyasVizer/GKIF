---
title: Incident review, the May pickup backlog
origin: original
updated: 2026-09-14
---

# Incident review: the May pickup backlog

Date of the incident: 6 May 2026

## Summary

For most of an afternoon no pickup slots were confirmed. Orders were accepted, labels were not printed. No parcel was lost.

## What happened

One carrier stopped answering. lindrop-dispatch waited the full 25 seconds for each request in production, and it retries up to five times, so every parcel held a connection for a long time. With only 2 replicas in production there was soon no connection left for the healthy carriers.

The log was full of LDP-7204. The person on call read it as a fault in the service and restarted it, which emptied the queue view but not the queue.

## What we learned

- The error names the carrier. Read it before restarting anything.
- Switching the carrier off on the routing page ended the incident within minutes.
- A restart is not a remedy for a slow neighbour.

## Actions

- The runbook now begins with the routing page.
- The page was not acknowledged within the agreed 10 minutes. The on-call guide has been rewritten.
