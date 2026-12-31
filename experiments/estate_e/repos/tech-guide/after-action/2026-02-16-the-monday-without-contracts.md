# The Monday without contracts

16 February 2026. Written the day after, by the two who were there.

**Seen from the depots.** From seven until almost ten, new contracts went through at the third attempt or not at all. The yards filled with waiting vans.

**Seen from us.** The log was full of `register_lookup_timed_out`. An insurer had asked for a list of the whole fleet, and somebody had left that report open over the weekend.

**How a single report could do this.** In production there are 4 instances of machine-register, and all of them ask the same database. machine-register is given 5 seconds in production, so each request held its place that long before it failed.

**What went well.** A depot manager wrote contracts by hand, with carbon paper.

**What we do differently.**

- Reports run on a copy of the database.
- The alert page now says who to look for.

<sub>Last read through on 2026-10-12</sub>
