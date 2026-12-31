---
title: Frequently asked questions
origin: derived
derived_from:
  - repos/platform/handbook/on-duty.md
  - repos/platform/handbook/patience.md
  - repos/platform/handbook/releases.md
  - repos/platform/handbook/who-calls-whom.md
  - repos/platform/handbook/who-does-what.md
  - repos/platform/decisions/03-valve-orders-are-sent-once.md
  - repos/platform/decisions/09-the-portal-stays-out-of-the-archive.md
  - repos/platform/decisions/12-large-bodies-only-where-needed.md
  - repos/platform/looking-back/02-11-late-alarms.md
  - repos/telemetry/apps/tambrel/README.md
  - repos/telemetry/apps/skerrow/README.md
  - repos/telemetry/apps/ostwick/README.md
  - repos/billing/brackle/README.md
  - repos/billing/corvane/README.md
  - repos/billing/wendle/README.md
  - repos/dunmere/README.md
  - repos/field-work/services/yarrick/README.md
  - repos/field-work/services/lathby/README.md
  - repos/field-work/services/mossop/README.md
  - repos/fenwright/README.md
  - repos/telemetry/apps/tambrel/OPERATIONS.md
  - repos/telemetry/apps/skerrow/OPERATIONS.md
  - repos/telemetry/apps/ostwick/OPERATIONS.md
  - repos/billing/docs/ops/brackle.md
  - repos/billing/docs/ops/corvane.md
  - repos/billing/docs/ops/wendle.md
  - repos/dunmere/docs/operations.md
  - repos/field-work/services/yarrick/doc/when-it-breaks.md
  - repos/field-work/services/lathby/doc/when-it-breaks.md
  - repos/field-work/services/mossop/doc/when-it-breaks.md
  - repos/fenwright/docs/operations.md
  - repos/billing/.github/CODEOWNERS
  - repos/field-work/services/yarrick/cmd/yarrick/main.go
---

# Frequently asked questions

## On call

**How quickly must I answer a page?**
Within 15 minutes. Saying "I am looking at it" counts; you do not need a solution yet. See the [cheat sheet](on-call-cheat-sheet.md).

**The log is full of timeouts from one service. Is that the broken one?**
Not necessarily. The service that prints the code lost patience; the slow one is often its neighbour. Check what it calls and who calls it. In [the February incident](lessons-from-incidents.md) the noisy service was fenwright, but the delay that mattered was in mossop.

**Can I just raise the time limit?**
Find out what was slow first. Some limits are short on purpose, such as [ostwick](services/ostwick.md)'s 2s.

**A valve order timed out. Can I send it again?**
No. The valve may already have moved. Call the control room and have someone look at it. See [lathby](services/lathby.md).

**A copy keeps restarting. Has it crashed?**
Perhaps it reached its memory limit, which looks the same. Compare with the [memory table](limits-and-timeouts.md#copies-and-memory). On dunmere and fenwright it has been a leak each time.

**The control room says it hears no alarms. What do I check?**
Ring the test number on the back page of the shift book. If the call arrives, the alarm was grouped with an earlier one. If there have been no alarms for a day, check [skerrow](services/skerrow.md)'s bookmark as well.

**Can we restore data from last month?**
Backups are kept for 35 days. Ask early, because fetching one takes most of a morning.

## Building and calling

**May my service call any other service?**
Not always. Four calls are [forbidden](service-dependencies.md#forbidden-calls): dunmere → ostwick, dunmere → lathby, yarrick → corvane and tambrel → mossop. To change that, write a decision.

**Why can the portal not read the archive directly?**
It once did, and a busy evening stopped the archive along with the burst-pipe checks (decision 9).

**How large a request can I send?**
It depends on the service: from 1 MiB for brackle to 20 MiB for fenwright. See [body sizes](limits-and-timeouts.md#body-size-and-rate-limits). To raise yours above a few MiB you have to give a reason (decision 12).

**Which services retry by themselves?**
skerrow (6), brackle (2), corvane (5), dunmere (2), yarrick (3), mossop (8) and fenwright (4), each "up to". tambrel, wendle and lathby do not retry.

**If tambrel does not retry, do we lose readings?**
Readings sent through a collector are kept there until accepted, and the collector tries again. The documents do not say what a meter that sends directly does.

**Why do I get two archive entries for one reading?**
One is a correction. ostwick never changes entries; it adds a new one pointing to the old. Ask for the latest only.

**Can I delete an invoice?**
Only while it is a draft: `DELETE /api/v4/invoices/{invoice_no}/draft`. See [corvane](services/corvane.md).

**Why does something time out in production but work in staging?**
Most limits are longer in staging. lathby is the reverse: 20s in staging, 60s in production.

**Why can I not find skerrow or wendle in staging?**
They do not run there. Staging has no readings worth checking, and the bank has no test files.

## Releases and ownership

**When can I release?**
Any working day before 15:00, except in the 5 days before an invoice run. See [releases](releases.md).

**My service has nothing to do with billing. Does the freeze apply to me?**
Yes, it covers all programs.

**Where do I change the version number?**
In the package or image, the API description and the README.

**Who owns mossop?**
crew-gannet, even though the code is in `field-work`. See [ownership](ownership-and-contacts.md).

**How many reviewers do I need?**
Two in `billing`, always. The other repositories state no number.

## What members and the office ask

**Why does the portal not show today's consumption?**
It shows data up to the previous evening. This is by design.

**Prices changed without anyone announcing it. Why?**
Probably a tariff table with too early a first day: a table takes over as soon as its first day arrives. See [brackle](services/brackle.md).

**There are dozens of unmatched payments. Is wendle broken?**
A few dozen a day are normal. If *all* of a day's payments are open, the bank has changed its file format.

**Why does the visit plan look so odd?**
Visits announced to members are never moved by the planner (YAR-E88). If the drives are very long, the map data is missing.

**Why did a letter go out a day after its date?**
It was made after the printer's daily collection, so it waited for the next working day. The date stays that of the day it was made.
