---
title: Ownership and contacts
origin: derived
derived_from:
  - repos/notebook/src/night/whom-to-ring.md
  - repos/notebook/src/night/standby.md
  - repos/notebook/register/programs.csv
  - repos/groundworks/README.md
  - repos/bakehouse/README.md
  - repos/notebook/src/doing/batch-records.md
  - repos/notebook/src/doing/day-of-an-order.md
  - repos/notebook/src/night/too-slow.md
---

# Ownership and contacts

Ring the squad, not the person who wrote the code. Every squad has a telephone that is answered day and night. **The numbers hang beside the coffee machine**; they are not in any repository.

## Squads

| Squad | In files and the pager | Field | Services |
|---|---|---|---|
| Tamar | `sq-tamar` | What the shops order and what they owe | [bannock](services/bannock.md), [panettone](services/panettone.md) |
| Wye | `sq-wye` | The bakehouse floor, from the plan to the last oven | [focaccia](services/focaccia.md), [pretzel](services/pretzel.md), [ciabatta](services/ciabatta.md) |
| Teme | `sq-teme` | Recipes and everything that goes into them | [lavash](services/lavash.md), [stollen](services/stollen.md), [challah](services/challah.md) |
| Avon | `sq-avon` | Vans, rounds and crates | [injera](services/injera.md), [farinata](services/farinata.md) |
| Nene | `sq-nene` | The pages that shopkeepers see | [chapati](services/chapati.md) |

## Repositories

| Repository | Holds | Squad |
|---|---|---|
| `orders-and-accounts` | bannock, panettone | Tamar |
| `bakehouse` | focaccia, lavash, stollen, challah | Teme, but **focaccia is Wye** |
| `night-jobs` | pretzel, ciabatta | Wye |
| `dispatch` | injera, farinata | Avon |
| `shopfront` | chapati | Nene |
| `groundworks` | The gateway "and a few things that no squad wanted" | none named |
| `notebook` | Shared notes | everybody; correct what is wrong, no need to ask |

The gateway has no named owner in the sources. Settle that before you need one at night.

## People outside the squads

| Who | For what |
|---|---|
| Person on standby | First answer at night, within 12 minutes. The turn runs Thursday to Thursday. |
| Shift leader in the bakehouse | Hear about every problem at night. Can hold the order book open with a key switch. |
| Head baker | May overrule the bake plan |
| Storekeeper | Can pause a stocktake from the handheld |
| Food safety officer | Any change to the look of a label; recall rehearsals |

See the [on-call cheat sheet](on-call-cheat-sheet.md) for what to do before and after you ring.
