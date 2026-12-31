# Alert: score_fetch_timed_out

## In one sentence

credit-watch gave up on a piece of work because its time was over.

## Do this

1. See whether the services that credit-watch asks are well. A slow one of them looks exactly like this.
2. Leave it until the morning. The agency does its housekeeping at night, and scores that are a day old harm nobody.
3. Still going after a quarter of the night? Wake the team. credit-watch belongs to Money Engineering.

## Do not do this

Do not raise `score_fetch_timeout_sec` in `accounts/credit-watch/settings/production.ini` to make the alert go away.

## Numbers for comparison

- The time limit of credit-watch is 100 seconds in production, and it does not run anywhere else.
- Instances of credit-watch in production: 2
- Memory of credit-watch, for each instance: 384 MiB

## Not to be confused with

`score_customer_unknown` comes from credit-watch too, but it only means no. Somebody asked for a thing that cannot be done.

<sub>Last read through on 2026-12-21</sub>
