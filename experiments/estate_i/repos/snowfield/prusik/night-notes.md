# Night notes for prusik

Last looked at: 2026-09-07

**The log says `pr:valve-not-open`. What now?**

Something took longer than the cut-off, which is 45 seconds in production and 110 seconds in staging.
The key in the pillar is `gunStartCutoff`. Shut the water at the hydrant first. A lance that sprays water instead of snow makes ice, and ice stays till May.

**And `pr:pond-low`?**

That one is the program saying no. It is usually right.

**Will it try by itself?**

When a call fails it tries again, up to seven times.

**Who is it, again?**

Stewardship sits with the Cygnus group.
