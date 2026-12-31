# Alert: backend_reply_timed_out

## In one sentence

web-counter gave up on a piece of work because its time was over.

## Do this

1. See whether the services that web-counter asks are well. A slow one of them looks exactly like this.
2. Show the page with the telephone numbers of the depots. Customers would rather ring than wait, and the switch for it is on the start page of the editor.
3. Still going after a quarter of the night? Wake the team. web-counter belongs to Web Engineering.

## Do not do this

Do not raise `backend_reply_timeout_sec` in `web-counter/config/production.json` to make the alert go away.

## Numbers for comparison

- The time limit of web-counter is 11 seconds in production and 17 seconds in staging.
- Instances of web-counter in production: 8
- Memory of web-counter, for each instance: 832 MiB

## Not to be confused with

`enquiry_outside_area` comes from web-counter too, but it only means no. Somebody asked for a thing that cannot be done.

<sub>Last read through on 2026-12-21</sub>
