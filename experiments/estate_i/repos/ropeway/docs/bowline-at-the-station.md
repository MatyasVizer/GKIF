# bowline: at the station

Last looked at: 2026-12-18

## `bw:stop-unconfirmed`

Means the time budget ran out. Cut-off: 1200 milliseconds in production, 2500 milliseconds in staging.
Set by `LIFT_STOP_CUTOFF` in `nix/environments/`.

Ring the station on the fixed line and ask what the operator sees. The operator decides, not the screen.

## `bw:station-silent`

A refusal or a warning, not a crash. Read the rest of the line.

## Sizes

- memory ceiling per host: 704 MiB
- instances in production: 2
- re-sends: 2 retries

When a call fails it tries again, up to two times.
