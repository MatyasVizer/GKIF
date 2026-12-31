# Alert: pulse_batch_timed_out

## In one sentence

machine-pulse gave up on a piece of work because its time was over.

## Do this

1. See whether the services that machine-pulse asks are well. A slow one of them looks exactly like this.
2. Find out which machine has come back into the daylight. Its backlog can be skipped, because only the newest reading decides about a repair.
3. Still going after a quarter of the night? Wake the team. machine-pulse belongs to Fleet Engineering.

## Do not do this

Do not raise `pulse_batch_timeout` in `depot-ops/config/production.exs` to make the alert go away.

## Numbers for comparison

- The time limit of machine-pulse is 140 seconds in production, and it does not run anywhere else.
- Instances of machine-pulse in production: 2
- Memory of machine-pulse, for each instance: 320 MiB

## Not to be confused with

`pulse_unknown_box` comes from machine-pulse too, but it only means no. Somebody asked for a thing that cannot be done.

<sub>Last read through on 2026-12-21</sub>
