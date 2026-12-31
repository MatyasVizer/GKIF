# Alert: invoice_post_timed_out

## In one sentence

invoice-press gave up on a piece of work because its time was over.

## Do this

1. See whether the services that invoice-press asks are well. A slow one of them looks exactly like this.
2. Look at the bookkeeping package first. It closes for its own month end without telling anyone, and the invoices go through as soon as it opens again.
3. Still going after a quarter of the night? Wake the team. invoice-press belongs to Money Engineering.

## Do not do this

Do not raise `invoice_post_timeout_sec` in `accounts/invoice-press/settings/production.ini` to make the alert go away.

## Numbers for comparison

- The time limit of invoice-press is 35 seconds in production and 95 seconds in staging.
- Instances of invoice-press in production: 2
- Memory of invoice-press, for each instance: 960 MiB

## Not to be confused with

`invoice_period_closed` comes from invoice-press too, but it only means no. Somebody asked for a thing that cannot be done.

<sub>Last read through on 2026-10-12</sub>
