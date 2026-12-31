---
title: Platform overview
origin: derived
derived_from:
  - repos/notebook/src/welcome.md
  - repos/notebook/src/fits/flour-to-van.md
  - repos/notebook/src/lookup/running.md
  - repos/notebook/src/lookup/addresses.md
  - repos/notebook/src/doing/day-of-an-order.md
  - repos/notebook/src/doing/batch-records.md
  - repos/notebook/src/settled/pages-with-an-outside-host.md
  - repos/notebook/register/programs.csv
  - repos/groundworks/README.md
  - repos/bakehouse/README.md
  - repos/night-jobs/pretzel/README.md
  - repos/night-jobs/ciabatta/README.md
  - repos/shopfront/README.md
---

# Platform overview

Wrenbury Bakeries bakes at night, so its software has to work at night. Eleven services carry an order from the shop to the oven, the van and the bill. They are named after breads that Wrenbury does *not* bake, so that nobody confuses a program with a product. In conversation people use the spoken names.

## The services

| Service | Said aloud | Kind | Squad | Repository |
|---|---|---|---|---|
| [bannock](services/bannock.md) | order office | API | Tamar | `orders-and-accounts` |
| [panettone](services/panettone.md) | shop billing | API | Tamar | `orders-and-accounts` |
| [focaccia](services/focaccia.md) | bake planner | API | Wye | `bakehouse` |
| [lavash](services/lavash.md) | recipe book | API | Teme | `bakehouse` |
| [stollen](services/stollen.md) | ingredient store | API | Teme | `bakehouse` |
| [challah](services/challah.md) | label printer | API | Teme | `bakehouse` |
| [pretzel](services/pretzel.md) | oven watcher | job | Wye | `night-jobs` |
| [ciabatta](services/ciabatta.md) | demand forecaster | job | Wye | `night-jobs` |
| [injera](services/injera.md) | round planner | API | Avon | `dispatch` |
| [farinata](services/farinata.md) | crate counter | API | Avon | `dispatch` |
| [chapati](services/chapati.md) | shopkeeper portal | API and web pages | Nene | `shopfront` |

The other two of the seven repositories are `groundworks`, which holds the gateway, and `notebook`, the squads' shared notes.

## One night, step by step

1. Shops order through the day until the book closes, 5 hours before the first bake. bannock keeps the book.
2. stollen books in the ingredients.
3. focaccia turns orders into doughs and gives each an oven and an hour.
4. pretzel watches the ovens.
5. challah prints a label for each bag.
6. injera plans the van rounds while the bread cools; farinata tracks the crates.
7. panettone tells the shops what they owe, in time for Sunday.
8. ciabatta forecasts the next fortnight for the buyers.
9. chapati shows the shops their pages from early morning.

The order matters: close the book, then make the plan, then the rounds. Do not start one before the previous one has finished. [Service dependencies](service-dependencies.md) shows the calls behind these steps.

## Where it runs

- Ten services run at Amazon, on ECS Fargate. chapati runs on Cloud Foundry at an outside host, so that the shops can still read a notice when the bakery is cut off.
- There are two environments, production and staging. Staging has one copy of each service, except ciabatta, which has no staging at all.
- From outside there are two ways in: the KrakenD gateway at `api.wrenbury.example` and the pages at `shops.wrenbury.example`.

## Batch records

If a customer finds something in a loaf, Wrenbury must say within the hour which flour was in it, which oven it came from and where the rest of the batch went.

- Records are kept for 1100 days, longer than the law requires, because the insurers asked for it.
- A record is written when the dough is mixed and closed when the crate leaves.
- Records are never changed. A wrong one gets a second record beside it that says so.
- The food safety officer rehearses a recall twice a year, unannounced.

## Where to look

| You want | Page |
|---|---|
| Help, now | [On-call cheat sheet](on-call-cheat-sheet.md) |
| A quick answer | [Frequently asked questions](faq.md) |
| A number | [Limits and timeouts](limits-and-timeouts.md) |
| An endpoint | [API reference](api-reference.md) |
| A setting | [Configuration](configuration.md) |
| A person | [Ownership and contacts](ownership-and-contacts.md) |
| Who calls whom | [Service dependencies](service-dependencies.md) |
| To ship something | [Releases](releases.md) |
| What went wrong before | [Lessons from incidents](lessons-from-incidents.md) |

New here? Read this page and the dependencies, then spend a night in the bakehouse. Wear flat shoes.
