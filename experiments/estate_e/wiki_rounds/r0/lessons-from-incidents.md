---
title: Lessons from incidents
origin: derived
derived_from:
  - repos/tech-guide/after-action/2026-02-16-the-monday-without-contracts.md
  - repos/tech-guide/how-to/alerts/register-lookup-timed-out.md
  - repos/tech-guide/explanation/the-path-of-a-hire.md
  - repos/tech-guide/how-to/be-on-call.md
---

# Lessons from incidents

The tech guide holds one incident report so far.

## 16 February 2026: the Monday without contracts

**What the depots saw.** From seven until almost ten in the morning, new contracts succeeded only on the third attempt, or not at all. Vans queued in the yards.

**What we saw.** The log filled with `register_lookup_timed_out` from [machine-register](services/machine-register.md).

**Cause.** An insurer had asked for a list of the whole fleet, and the report was left open over the weekend. All four production instances of machine-register use the same database, so that one report slowed every one of them. Each request held its place for the full 5-second limit before failing.

**Why contracts stopped.** [hire-desk](services/hire-desk.md) needs machine-register to draw up a contract.

**What helped.** One depot manager wrote contracts by hand, with carbon paper.

**What changed.**

- Reports now run on a copy of the database.
- The runbook for the alert says who to look for: the database view `fleet_reports` shows who has a report open.

## What to take from it

- **More instances do not help when the database is the bottleneck.**
- **The visible fault may be two steps from the cause.** Depots reported contracts; the problem was a report on the fleet database. Follow the [service dependencies](service-dependencies.md) down to the end.
- **A longer time limit would have made it worse**, since each stuck request would have held its place for longer. This fits the standing rule not to raise limits to silence alerts.
- **Keep a manual way of working.** Paper contracts kept one depot going.

The first, third and fourth points are this page's reading of the report, not statements in it.

## Adding to this page

After an on-call shift, write down what woke you; two lines are enough. Larger incidents get a report in `tech-guide/after-action/`. See the [on-call cheat sheet](on-call-cheat-sheet.md).
