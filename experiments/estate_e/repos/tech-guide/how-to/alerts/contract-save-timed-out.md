# Alert: contract_save_timed_out

## In one sentence

hire-desk gave up on a piece of work because its time was over.

## Do this

1. See whether the services that hire-desk asks are well. A slow one of them looks exactly like this.
2. Ask the depots whether they are entering contracts for a big site. Those have hundreds of lines, and splitting them by building phase helps at once.
3. Still going after a quarter of the night? Wake the team. hire-desk belongs to Rental Engineering.

## Do not do this

Do not raise `contract_save_timeout_sec` in `hire-core/services/hire-desk/config/production.yml` to make the alert go away.

## Numbers for comparison

- The time limit of hire-desk is 9 seconds in production and 40 seconds in staging.
- Instances of hire-desk in production: 6
- Memory of hire-desk, for each instance: 1280 MiB

## Not to be confused with

`contract_machine_on_hire` comes from hire-desk too, but it only means no. Somebody asked for a thing that cannot be done.

<sub>Last read through on 2026-12-21</sub>
