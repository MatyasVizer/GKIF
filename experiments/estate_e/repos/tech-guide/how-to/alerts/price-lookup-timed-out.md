# Alert: price_lookup_timed_out

## In one sentence

price-list gave up on a piece of work because its time was over.

## Do this

1. price-list asks nobody, so the reason is at home.
2. Special terms are sorted anew after each import from the sales office. Wait for the import to end, or stop it if the depots are queueing.
3. Still going after a quarter of the night? Wake the team. price-list belongs to Money Engineering.

## Do not do this

Do not raise `price_answer_timeout_ms` in `hire-core/services/price-list/config/production.yml` to make the alert go away.

## Numbers for comparison

- The time limit of price-list is 650 milliseconds in production and 1900 milliseconds in staging.
- Instances of price-list in production: 3
- Memory of price-list, for each instance: 512 MiB

## Not to be confused with

`price_terms_expired` comes from price-list too, but it only means no. Somebody asked for a thing that cannot be done.

<sub>Last read through on 2026-12-21</sub>
