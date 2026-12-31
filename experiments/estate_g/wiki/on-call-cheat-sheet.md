---
title: On-call cheat sheet
origin: derived
derived_from:
  - repos/notebook/src/night/standby.md
  - repos/notebook/src/night/too-slow.md
  - repos/notebook/src/night/keeps-restarting.md
  - repos/notebook/src/night/turned-away.md
  - repos/notebook/src/night/whom-to-ring.md
  - repos/notebook/src/fits/calls.dot
  - repos/groundworks/README.md
---

# On-call cheat sheet

Standby runs from Thursday to Thursday.

1. **Call back within 12 minutes.** Dough does not stop rising.
2. Decide what kind of trouble it is: [too slow](#too-slow-a-code-ending-in-504), [restarting](#something-keeps-restarting) or [turned away](#something-is-turned-away).
3. Tell the shift leader in the bakehouse what you see, even if you do not understand it yet. They can work without computers.
4. Ring [any squad](ownership-and-contacts.md) you need. Nobody has been blamed for ringing too early.
5. Write two lines in the night diary before you go back to bed.

**Never at night:** raise a time limit, or raise a memory limit.

## Too slow: a code ending in 504

A 504 means that a service gave up. It is often innocent. **Look for the deepest 504, not the loudest**: check whether the services it calls logged a 504 a moment earlier, and follow the chain down.

| Code | Service | Gives up after (production) | Check these first | Then |
|---|---|---|---|---|
| `ORDER-504` | [bannock](services/bannock.md) | 1600 ms | lavash | Rush before the book closes? It passes. If not, have the book held open and add tasks. |
| `STATEMENT-504` | [panettone](services/panettone.md) | 17 s | bannock, injera | Run the big chains' statements one by one. |
| `PLAN-504` | [focaccia](services/focaccia.md) | 55 s | bannock, lavash, stollen | Plan each bakery separately. Last resort: last week's plan in the bakehouse office. |
| `RECIPE-504` | [lavash](services/lavash.md) | 3 s | nothing below it | Stop the export; the export screen shows who runs it. |
| `STOCK-504` | [stollen](services/stollen.md) | 11 s | lavash | Stocktake running? The storekeeper can pause it. |
| `LABEL-504` | [challah](services/challah.md) | 6 s | lavash | Find the printer with the red lamp. Usually paper. |
| `OVEN-504` | [pretzel](services/pretzel.md) | 130 s | focaccia | Send somebody with a thermometer to the oven named; take it out of the round until its gateway has been restarted. |
| `FORECAST-504` | [ciabatta](services/ciabatta.md) | 420 s | bannock, farinata | Leave it until morning. |
| `ROUND-504` | [injera](services/injera.md) | 28 s | bannock, farinata | Give out yesterday's sheets. |
| `CRATE-504` | [farinata](services/farinata.md) | 9 s | nothing below it | Handhelds keep their scans. Loading bay carries on; look at the database. |
| `PAGE-504` | [chapati](services/chapati.md) | 12 s | bannock, challah, panettone | Put up the notice that sends shops to the telephone line. |

## Something keeps restarting

It is nearly always memory: a copy that reaches its limit is stopped and replaced.

- **One copy restarts:** let it.
- **All copies restart:** somebody sent a request that none can digest. Find it in the log just before the first restart.
- **Need relief?** Add a copy and write it down. Do not raise the limit.

| Service | Copies in production | Memory limit (MiB) |
|---|---|---|
| bannock | 6 | 2048 |
| panettone | 2 | 1024 |
| focaccia | 2 | 4096 |
| lavash | 4 | 1024 |
| stollen | 3 | 2048 |
| challah | 3 | 512 |
| pretzel | 2 | 1024 |
| ciabatta | 2 | 6144 |
| injera | 2 | 2048 |
| farinata | 3 | 512 |
| chapati | 5 | 1536 |

Staging has one copy of everything that runs there, so a restart is an outage. That is acceptable.

## Something is turned away

A refusal is a service doing its duty. There is nothing to mend, but you may have to explain it.

| Code | Meaning |
|---|---|
| `ORDER-409` | The order came after the book was closed |
| `STATEMENT-422` | The statement lists a delivery nobody signed for |
| `PLAN-409` | The plan needs an oven that is out of use |
| `RECIPE-423` | The recipe is being tasted and is locked |
| `STOCK-422` | The delivery lacks a lot number for an ingredient |
| `LABEL-422` | The label lacks the recipe's allergens |
| `OVEN-416` | An oven reports an impossible temperature |
| `FORECAST-422` | Too few past orders for a shop |
| `ROUND-409` | More crates than the van can carry |
| `CRATE-404` | The crate is not one of ours |
| `PAGE-403` | A shop may not see another shop's page |

Two refusals have no such code:

- **413:** the body is too large. The service's log stays empty. Sizes are in [limits and timeouts](limits-and-timeouts.md).
- **429:** the gateway's rate limit for one client. Usually a handheld stuck in a loop; switch it off.
