# Alert: register_lookup_timed_out

## In one sentence

machine-register gave up on a piece of work because its time was over.

## Do this

1. machine-register asks nobody, so the reason is at home.
2. Look for a report that somebody left open over the whole fleet. The database view named fleet_reports shows who it is, and closing it frees the rest.
3. Still going after a quarter of the night? Wake the team. machine-register belongs to Fleet Engineering.

## Do not do this

Do not raise `register_lookup_timeout_sec` in `hire-core/services/machine-register/config/production.yml` to make the alert go away.

## Numbers for comparison

- The time limit of machine-register is 5 seconds in production and 14 seconds in staging.
- Instances of machine-register in production: 4
- Memory of machine-register, for each instance: 3072 MiB

## Not to be confused with

`register_inspection_overdue` comes from machine-register too, but it only means no. Somebody asked for a thing that cannot be done.

<sub>Last read through on 2026-12-21</sub>
