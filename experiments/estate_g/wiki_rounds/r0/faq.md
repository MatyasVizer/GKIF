---
title: Frequently asked questions
origin: derived
derived_from:
  - repos/notebook/src/night/standby.md
  - repos/notebook/src/night/too-slow.md
  - repos/notebook/src/night/keeps-restarting.md
  - repos/notebook/src/night/turned-away.md
  - repos/notebook/src/night/whom-to-ring.md
  - repos/notebook/src/lookup/addresses.md
  - repos/notebook/src/lookup/running.md
  - repos/notebook/src/lookup/time-limits.md
  - repos/notebook/src/fits/keep-apart.md
  - repos/notebook/src/doing/release.md
  - repos/notebook/src/doing/day-of-an-order.md
  - repos/notebook/src/doing/batch-records.md
  - repos/notebook/src/settled/recipes-stay-in-the-house.md
  - repos/notebook/src/settled/pages-with-an-outside-host.md
  - repos/groundworks/README.md
  - repos/orders-and-accounts/bannock/README.md
  - repos/orders-and-accounts/panettone/README.md
  - repos/bakehouse/README.md
  - repos/night-jobs/ciabatta/README.md
  - repos/shopfront/README.md
---

# Frequently asked questions

## At night

**I am on standby and the telephone rang. How long do I have?**
Call back within 12 minutes. Then use the [on-call cheat sheet](on-call-cheat-sheet.md).

**There are 504s from several services. Which do I look at?**
The deepest one. Start at any of them and follow the [calls](service-dependencies.md) downwards; the last service with a 504 is where the trouble started.

**Can I raise a timeout to get through the night?**
No. The next service in the chain waits longer, and in the morning nobody remembers. The same goes for memory limits: add a copy instead and write it down.

**One copy of a service keeps restarting. Should I worry?**
Not about one copy. If all copies restart, look in the log just before the first restart for a request that none of them can digest.

**ciabatta failed. Do I have to fix it now?**
No. The forecast of the day before is used. Look into it in the morning.

**The shop pages are down. What do I tell the shops?**
Put up the notice that sends them to the telephone line, which is staffed until the book closes.

**Whom do I ring, and where is the number?**
The [squad that owns the service](ownership-and-contacts.md), at any hour. The numbers hang beside the coffee machine.

## Calling services

**Why do I get a 413 when the service's log shows nothing?**
Your body is over the size limit, and such requests do not reach the log. Limits run from 1 MiB (challah) to 12 MiB (lavash); see [limits and timeouts](limits-and-timeouts.md).

**Why do I get a 429?**
One client has used up its requests for this minute at the gateway. Wait for the next minute. If it is a handheld, it is probably stuck in a loop; switch it off.

**How does the gateway know who I am?**
By the header `X-Client-Id`. Each client is counted separately.

**Why can I not reach panettone through the gateway?**
It is for internal use only and left out on purpose. Inside the network it is at `panettone.wrenbury.internal:17120`.

**How do I cancel an order?**
`POST /v4/shop-orders/{order_no}/cancellation` on [bannock](services/bannock.md). Standing orders are different: `DELETE /v1/standing-orders/{standing_order_no}` on [chapati](services/chapati.md).

**Which address do I use in staging?**
The same as in production. Names resolve in each environment to its own copies.

**May the shop pages show a recipe from lavash?**
No. chapati must never call lavash. What a shop has to know is printed on the bag. There are [three more forbidden calls](service-dependencies.md).

## Orders and data

**When is the order cut-off, and can it be moved?**
5 hours before the first bake. The shift leader can hold the book open with a key switch; there is no command. Late orders count for the next night, and one for a closed book is refused with `ORDER-409`.

**A shop sent no order and got bread anyway. Is that a bug?**
No. It gets the same as a week ago.

**Why does panettone not retry?**
Because a second attempt once produced two statements for the same week, and the shop paid both.

**How long are batch records kept, and can I correct one?**
1100 days. Never change a record; add a second one that says the first is wrong.

## Changing things

**When may I release?**
In the morning. Staging comes first, then 40 hours in Nantwich alone, then everywhere. See [releases](releases.md).

**How do I test ciabatta without staging?**
Compare its new forecast with the old one by hand.

**Why is staging so slow?**
All its databases share one small machine. That is why its time limits are longer.

**I changed a timeout. Why does nothing happen?**
Settings take effect with the next deployment. [Configuration](configuration.md) says which file to change.

**How do I start a service on my machine?**
For bannock and panettone, `./gradlew quarkusDev`. For the four in `bakehouse`, `uv run fastapi dev src/<program>/app.py`, using the flour from the test silo. The other READMEs do not say.

**Why is chapati deployed differently?**
It runs on Cloud Foundry with an outside host, so that shops can read a notice even when the bakery is cut off. Use `cf push` with the right manifest.

**Why are the services named after breads?**
They are breads that Wrenbury does not bake, so nobody confuses a program with a product. The spoken names are in the [platform overview](platform-overview.md).
