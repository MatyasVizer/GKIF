---
title: Patience
audience: everyone
last_reviewed: 2026-12-07
---

# Patience

How long each program waits, and what it does after that.

| Program | Time limit in production | Time limit in staging |
|---|---|---|
| tambrel | 40s | 90s |
| skerrow | 70s | not run there |
| ostwick | 2s | 6s |
| brackle | 750ms | 2000ms |
| corvane | 25s | 50s |
| wendle | 90s | not run there |
| dunmere | 6s | 28s |
| yarrick | 18s | 55s |
| lathby | 60s | 20s |
| mossop | 5s | 12s |
| fenwright | 35s | 120s |

Most limits are longer in staging, where everything shares two machines. lathby is the exception: the valves in staging are simulated and answer at once.

## Trying again

These try again:

- skerrow tries again, up to six times.
- brackle tries again, up to two times.
- corvane tries again, up to five times.
- wendle tries again, up to three times.
- dunmere tries again, up to two times.
- yarrick tries again, up to three times.
- mossop tries again, up to eight times.

These do not:

- tambrel does not try again.
- lathby does not try again.
- fenwright does not try again.
