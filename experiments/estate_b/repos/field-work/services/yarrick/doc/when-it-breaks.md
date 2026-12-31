When yarrick breaks
===================

1. Read the code at the start of the line. YAR-E81 stands for "took too long", YAR-E88 for "was asked for something impossible".
2. In production yarrick gives up after 18 seconds, in staging after 55 seconds. The number comes from `VISIT_PLAN_DEADLINE`.
3. When a call fails, yarrick tries again, up to three times, before it reports an error.
4. There should be 2 copies in production. Count them. A copy that has reached its memory limit of 1152Mi is restarted, which looks like a crash.

A plan with long drives means that the map data is missing. The planner then uses straight lines, and straight lines cross the river.

If you are stuck, wake up the Thimble crew.
