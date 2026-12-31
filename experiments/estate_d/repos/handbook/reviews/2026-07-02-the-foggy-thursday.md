# Review: the foggy Thursday

2 July, from breakfast to early afternoon. Written by those who were there.

**What passengers saw.** Departures disappeared from the website and came back, sometimes twice in an hour. Ships sailed all the time.

**What we saw.** `ERR_BERTH_PLAN_TIMEOUT`, over and over. Fog had closed two harbours, and each new forecast led to a new plan for the whole day.

**Why it spread.** berth-planner may take 40 seconds in production, while timetable-api may take 3 seconds in production. The one in front gave up long before the one behind had finished. In production there are 2 replicas of berth-planner, and both were busy with plans that nobody was waiting for any more.

**What made it worse.** The status page should have been updated every 20 minutes. It was updated once.

**What we changed.**

- The forecast is now read every hour, not every time it changes.
- The person who leads an outage names somebody for the status page first of all.

---

*Last edited: 2026-10-05*
