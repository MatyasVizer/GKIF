# Alert: slot_update_timed_out

## In one sentence

yard-board gave up on a piece of work because its time was over.

## Do this

1. See whether the services that yard-board asks are well. A slow one of them looks exactly like this.
2. Go by what the yard foreman sees. If the screen and the yard disagree in one depot only, its line is down and the entries will follow by themselves.
3. Still going after a quarter of the night? Wake the team. yard-board belongs to Depot Engineering.

## Do not do this

Do not raise `slot_update_timeout` in `depot-ops/config/production.exs` to make the alert go away.

## Numbers for comparison

- The time limit of yard-board is 8 seconds in production and 22 seconds in staging.
- Instances of yard-board in production: 3
- Memory of yard-board, for each instance: 448 MiB

## Not to be confused with

`slot_already_taken` comes from yard-board too, but it only means no. Somebody asked for a thing that cannot be done.

<sub>Last read through on 2026-10-12</sub>
