# carrick: at the station

Last looked at: 2026-09-07

## `ca:fix-overdue`

Means the time budget ran out. Cut-off: 6 seconds in production, 16 seconds in staging.
Set by `CABIN_FIX_CUTOFF` in `nix/environments/`.

Count cabins by eye at the lower station. A reader that has lost power leaves a gap that moves with nothing.

## `ca:tag-unknown`

A refusal or a warning, not a crash. Read the rest of the line.

## Sizes

- memory ceiling per host: 960 MiB
- instances in production: 4
- re-sends: 3 retries

When a call fails it tries again, up to three times.
