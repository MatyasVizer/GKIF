---
title: Who calls whom
audience: everyone
last_reviewed: 2026-12-07
---

# Who calls whom

An arrow means "calls at run time".

- tambrel → ostwick
- skerrow → ostwick and mossop
- corvane → brackle, ostwick and fenwright
- wendle → corvane and fenwright
- dunmere → corvane and yarrick
- yarrick → fenwright and mossop
- lathby → mossop
- mossop → fenwright

These call nobody: ostwick, brackle, fenwright.

## Forbidden

- dunmere must never call ostwick.
- yarrick must never call corvane.
- dunmere must never call lathby.
- tambrel must never call mossop.

The reasons are in `decisions/`. If you need one of these calls, write a new decision; do not just add the address to the settings.
