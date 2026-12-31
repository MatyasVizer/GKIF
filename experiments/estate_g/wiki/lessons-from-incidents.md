---
title: Lessons from incidents
origin: derived
derived_from:
  - repos/notebook/src/bad-nights/2026-09-17-the-recipe-book.md
  - repos/notebook/src/settled/pages-with-an-outside-host.md
  - repos/notebook/src/fits/keep-apart.md
  - repos/notebook/src/night/too-slow.md
  - repos/orders-and-accounts/panettone/README.md
  - repos/bakehouse/README.md
---

# Lessons from incidents

## The recipe book would not open, 17 to 18 September 2026

**Effect.** Bread was late in nine shops and missing in none.

**What people saw.** Shortly after eleven, bakers at all sites had empty screens and the log filled with `RECIPE-504`. The person on standby restarted [focaccia](services/focaccia.md), because it complained loudest. That did not help.

**Cause.** Somebody in product development was exporting the whole recipe book for a tasting, and the export read every recipe with all its earlier versions. It kept all 4 production copies of [lavash](services/lavash.md) busy, and hardly any request finished within the 3 second limit.

**What saved the night.** The head baker in Nantwich keeps the twelve main recipes in a drawer. They were read out over the telephone.

**What changed.**

- An export reads at night only when somebody has allowed it.
- The standby instructions say to look for the deepest 504, not the loudest.
- Every bakery now has a drawer.

## Smaller stories that shaped the rules

Only the September night has a full write-up. The others are mentioned in passing in the sources, mostly without a date.

| What happened | What we do now |
|---|---|
| Amazon stood still on a bank holiday weekend, and the shops could not even read the notice about it | [chapati](services/chapati.md) runs with an outside host (settled 12 May 2026) |
| A retry gave a village shop two statements for one week, and it paid both | [panettone](services/panettone.md) makes no retries |
| The forecast was allowed to see the stock, and the rye ran out | [ciabatta](services/ciabatta.md) must never call [stollen](services/stollen.md) |
| Somebody ordered eleven tonnes of poppy seed from a laptop | Use the flour from the test silo when trying things out |

## What to take from them

- **The loudest service is often innocent.** Follow the [dependencies](service-dependencies.md) down.
- **Do not raise time limits at night.** The next service in the chain only waits longer.
- **Retries are not free.** Before adding one, ask what happens if the first attempt did succeed.
- **Keep something on paper.** Recipes in the drawer, last week's bake plan and yesterday's round sheets all keep the bread moving.

First steps for the next bad night are in the [on-call cheat sheet](on-call-cheat-sheet.md).
