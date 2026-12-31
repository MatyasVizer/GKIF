# Alert: job_booking_timed_out

## In one sentence

workshop-queue gave up on a piece of work because its time was over.

## Do this

1. See whether the services that workshop-queue asks are well. A slow one of them looks exactly like this.
2. Check whether a fitter is sending a film in place of a photograph. The job can be booked without it, and the film can go into the shared folder.
3. Still going after a quarter of the night? Wake the team. workshop-queue belongs to Depot Engineering.

## Do not do this

Do not raise `job_booking_timeout` in `depot-ops/config/production.exs` to make the alert go away.

## Numbers for comparison

- The time limit of workshop-queue is 30 seconds in production and 75 seconds in staging.
- Instances of workshop-queue in production: 2
- Memory of workshop-queue, for each instance: 704 MiB

## Not to be confused with

`job_part_missing` comes from workshop-queue too, but it only means no. Somebody asked for a thing that cannot be done.

<sub>Last read through on 2026-10-12</sub>
