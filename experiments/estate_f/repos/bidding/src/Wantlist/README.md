# Wantlist

Compares new lots with what collectors told us they are looking for, and writes to them. Madder looks after wantlist, now at version 0.8.6.

## No requests

wantlist runs by itself, one run after the other. Its port 9042 answers `/healthz` and nothing more.

## What it relies on

wantlist needs lotbook and paddleroll to be up.

After a failed call wantlist retries up to five times, with a growing pause in between.

## Settings

They are in `appsettings.<Environment>.json`. The time budget of wantlist is 150 seconds in production. There is no second copy for tests. The number is kept under `AlertRunTimeoutSeconds`.

## Know this before you change anything

Some wishes are thirty years old. We keep them, because the clocks people dream of do turn up in the end.
