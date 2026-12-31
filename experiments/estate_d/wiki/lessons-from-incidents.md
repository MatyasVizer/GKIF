---
title: Lessons from incidents
origin: derived
derived_from:
  - repos/handbook/reviews/2026-07-02-the-foggy-thursday.md
  - repos/handbook/design-notes/03-one-place-asks-for-prices.md
  - repos/handbook/design-notes/07-weights-stay-on-the-quay.md
  - repos/handbook/operations/severe-outages.md
  - repos/handbook/README.md
  - repos/handbook/operations/environments.md
---
# Lessons from incidents

The handbook contains one formal review so far. A design note records a second, smaller mishap.

## The foggy Thursday, 2 July 2026

**What passengers saw.** From breakfast to early afternoon, departures kept disappearing from the website and returning, sometimes twice in an hour. The ships were sailing throughout.

**What happened.**

1. Fog closed two harbours, and the forecast kept changing.
2. Every new forecast triggered a new berth plan for the whole day.
3. [berth-planner](services/berth-planner.md) may take 40 s in production, but [timetable-api](services/timetable-api.md) gives up after 3 s.
4. Both berth-planner replicas were busy with plans whose requesters had already left, and `ERR_BERTH_PLAN_TIMEOUT` filled the logs.

**What made it worse.** The status page is meant to be updated every 20 minutes. It was updated once.

**What changed.**

- The forecast is read once an hour, not on every change.
- Whoever leads an outage first names a person for the status page.

The review lists no change to the time limits: they are still 3 s and 40 s.

## The lorry charged the wrong price

The gate once looked up a price itself and charged a lorry that day's price, although it had reserved at the previous week's. Since then, [checkin-api](services/checkin-api.md) may not call [fare-api](services/fare-api.md) and reads the price from the reservation. Speed was offered as an argument for the direct call and rejected.

## What to take from these

- **Compare time limits along a call chain.** A caller that gives up early does not stop the work behind it. Other pairs with the same shape are listed in [limits and timeouts](limits-and-timeouts.md).
- **Ask what triggers expensive work.** Reading the forecast less often removed the load without making planning faster.
- **Keep each fact in one place.** A price belongs to the reservation. The same thinking keeps [lorry weights](services/weighbridge-reader.md) out of it.
- **Communication is a job for someone.** Without a named person, the status page is forgotten.

## After the next one

Write the review in the same week, while people remember, and put it in `handbook/reviews/`. The rules for running an outage are in the [on-call cheat sheet](on-call-cheat-sheet.md#severe-outages).
