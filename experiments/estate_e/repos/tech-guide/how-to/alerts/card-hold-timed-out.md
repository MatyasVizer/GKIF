# Alert: card_hold_timed_out

## In one sentence

deposit-box gave up on a piece of work because its time was over.

## Do this

1. deposit-box asks nobody, so the reason is at home.
2. Telephone the card bank. Depots may take the deposit in cash in the meantime, and there is a form for it.
3. Still going after a quarter of the night? Wake the team. deposit-box belongs to Money Engineering.

## Do not do this

Do not raise `card_hold_timeout_sec` in `accounts/deposit-box/settings/production.ini` to make the alert go away.

## Numbers for comparison

- The time limit of deposit-box is 18 seconds in production and 45 seconds in staging.
- Instances of deposit-box in production: 3
- Memory of deposit-box, for each instance: 384 MiB

## Not to be confused with

`card_hold_refused` comes from deposit-box too, but it only means no. Somebody asked for a thing that cannot be done.

<sub>Last read through on 2026-10-12</sub>
