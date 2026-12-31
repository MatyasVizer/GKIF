# bowline: at the station

Last looked at: 2026-09-07

## `bw:stop-unconfirmed`

Means the time budget ran out. Cut-off: 800 milliseconds in production, 2500 milliseconds in staging.
Set by `LIFT_STOP_CUTOFF` in `nix/environments/`.

Ring the station on the fixed line and ask what the operator sees. The operator decides, not the screen.

## `bw:station-silent`

A refusal or a warning, not a crash. Read the rest of the line.

## Sizes

- memory ceiling per host: 704 MiB
- instances in production: 2
- re-sends: no retries

It does not try again when a call fails. A stop order that arrives twice can release a brake that was applied by hand in between.
