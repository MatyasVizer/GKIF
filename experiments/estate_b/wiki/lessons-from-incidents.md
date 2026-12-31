---
title: Lessons from incidents
origin: derived
derived_from:
  - repos/platform/looking-back/02-11-late-alarms.md
  - repos/platform/decisions/03-valve-orders-are-sent-once.md
  - repos/platform/decisions/09-the-portal-stays-out-of-the-archive.md
  - repos/dunmere/docs/operations.md
  - repos/fenwright/docs/operations.md
---

# Lessons from incidents

## The night of the late alarms (11 February)

A pipe burst at the harbour shortly after midnight. The control room was not told until 01:20.

**What happened.** The alarm itself was raised in time. [mossop](services/mossop.md) then tried to have the letters to members made *before* telephoning the control room. [fenwright](services/fenwright.md) was busy with a large mailing: a letter there may take 35 seconds, and only 2 copies were running. mossop waits 5 seconds per call and tries again up to eight times, and it did this for every household in the street before picking up the telephone.

**Why it was hard to see.** The log was full of FEN-E33 from fenwright. mossop's own code, MOS-E26, appeared only once, so nobody looked at mossop.

**What changed.** The telephone call now comes first and the letters follow.

**What did not change.** The time limits. The review found that they were not the problem.

**Lessons**

- Do the urgent thing first; do not queue it behind slow work.
- Retries multiply. A short limit with many retries, repeated for each household, adds up to a long delay.
- The noisiest service in the log is not always the one that matters. Check its callers too.
- A single timeout line can be the important one.

## The evening the portal stopped the archive

The first version of [dunmere](services/dunmere.md) asked [ostwick](services/ostwick.md) for every chart. One popular evening brought the archive to a halt, together with the checks that find burst pipes.

**What followed (decision 9, June meeting).** dunmere must never call ostwick, and shows only what invoices contain. ostwick keeps a short limit of 2s in production. The price is that charts are a day old.

**Lesson.** Keep traffic from members away from systems that safety checks depend on.

## Why valve orders are sent once

This was a review of what could go wrong rather than a recorded incident. If the answer from a valve is lost and the order is repeated, a valve that has already moved can move again.

**What followed (decision 3, March meeting).** [lathby](services/lathby.md) never retries. After 60s in production it reports the order as open and a person decides. dunmere must never call lathby. The price is a telephone call for every lost answer.

**Lesson.** Retry only what is safe to do twice.

## Memory leaks

dunmere and fenwright have each reached their memory limit twice (576Mi and 2304Mi per copy). Every time it was a leak, not traffic.

See also: [on-call cheat sheet](on-call-cheat-sheet.md), [limits and timeouts](limits-and-timeouts.md).
