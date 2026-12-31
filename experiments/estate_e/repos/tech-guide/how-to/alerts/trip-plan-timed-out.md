# Alert: trip_plan_timed_out

## In one sentence

haulage-planner gave up on a piece of work because its time was over.

## Do this

1. See whether the services that haulage-planner asks are well. A slow one of them looks exactly like this.
2. Take the widest machine out of the plan and run it again. One load that fits on no lorry keeps the planner searching to the end.
3. Still going after a quarter of the night? Wake the team. haulage-planner belongs to Rental Engineering.

## Do not do this

Do not raise `trip_plan_timeout` in `depot-ops/config/production.exs` to make the alert go away.

## Numbers for comparison

- The time limit of haulage-planner is 85 seconds in production and 130 seconds in staging.
- Instances of haulage-planner in production: 2
- Memory of haulage-planner, for each instance: 1664 MiB

## Not to be confused with

`trip_load_too_wide` comes from haulage-planner too, but it only means no. Somebody asked for a thing that cannot be done.

<sub>Last read through on 2026-12-21</sub>
