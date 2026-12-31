---
title: On-call cheat sheet
origin: derived
derived_from:
  - repos/platform/handbook/on-duty.md
  - repos/platform/handbook/who-does-what.md
  - repos/platform/handbook/patience.md
  - repos/platform/handbook/who-calls-whom.md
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
  - repos/telemetry/apps/tambrel/main.go
  - repos/telemetry/apps/skerrow/main.go
  - repos/telemetry/apps/ostwick/main.go
  - repos/billing/brackle/src/errors.py
  - repos/billing/corvane/src/errors.py
  - repos/billing/wendle/src/errors.py
  - repos/dunmere/src/server.js
  - repos/field-work/services/yarrick/cmd/yarrick/main.go
  - repos/field-work/services/lathby/cmd/lathby/main.go
  - repos/field-work/services/mossop/cmd/mossop/main.go
  - repos/fenwright/src/server.js
  - repos/platform/looking-back/02-11-late-alarms.md
---

# On-call cheat sheet

One person is on duty for the whole platform.

- **Acknowledge a page within 15 minutes.** That means saying "I am looking at it", not having a fix.
- A shift is 12 hours. Hand over **by telephone**, not by message.
- Backups go back 35 days. Ask early: fetching one takes most of a morning.

## First steps

1. Read the code at the start of the log line and find it below.
2. For a "took too long" code, look at the services the program calls too. The one that prints the code lost patience; the slow one is often a neighbour ([dependencies](service-dependencies.md)).
3. Look at the callers as well. They may be stuck retrying while logging very little.
4. Count the copies. A copy that exceeds its memory limit is stopped or restarted, which looks like a crash.
5. Do not raise a time limit before you know what was slow.

## Error codes

| Service | Took too long | Limit in production | Refused, or bad data | What the second code means |
|---|---|---|---|---|
| [tambrel](services/tambrel.md) | TAM-E17 | 30s | TAM-E31 | Collector signature does not match its key |
| [skerrow](services/skerrow.md) | SKR-E21 | 45s | SKR-E38 | Rule has no threshold for the meter class |
| [ostwick](services/ostwick.md) | OST-E09 | 2s | OST-E12 | Entry refers to a missing entry |
| [brackle](services/brackle.md) | BRK-E44 | 750ms | BRK-E52 | Two tariff tables begin on the same day |
| [corvane](services/corvane.md) | CRV-E60 | 25s | CRV-E67 | Household has no class on that day |
| [wendle](services/wendle.md) | WEN-E73 | 90s | WEN-E79 | Payment fits two invoices |
| [dunmere](services/dunmere.md) | DUN-E05 | 10s | DUN-E11 | Member may not see that household |
| [yarrick](services/yarrick.md) | YAR-E81 | 18s | YAR-E88 | Visit already announced, cannot move |
| [lathby](services/lathby.md) | LAT-E92 | 60s | LAT-E97 | Valve is locked by a fitter |
| [mossop](services/mossop.md) | MOS-E26 | 5s | MOS-E29 | Alarm names an unknown street |
| [fenwright](services/fenwright.md) | FEN-E33 | 35s | FEN-E36 | Template field missing |

Restarting does not help with the second group. BRK-E52, CRV-E67 and WEN-E79 go to the office; DUN-E11 and FEN-E36 are correct refusals.

## Never do this

- **Never resend a valve order.** After LAT-E92, call the control room and have someone look at the valve.
- Do not match payments by hand when a whole day is open; ask the bank for the old file format first.

## Symptoms

| Symptom | Likely cause | Do this |
|---|---|---|
| Control room hears no alarms | Delivery, or grouping | Ring the test number on the back page of the shift book. If it arrives, the alarm was grouped with an earlier one |
| No alarms for a day | skerrow stuck on one entry | Check the bookmark on the status page; if it does not move, skip the entry and note its number |
| Alarms are late | skerrow catching up, or mossop retrying letters | Check both, and fenwright |
| Load peak on tambrel after a power cut | Collectors catching up | Nothing; this is recovery |
| Signature failures, one street | Collector clock | Fix the clock |
| Signature failures everywhere | Our certificate | Check the certificate |
| Slow archive answers for one meter | Caller asks for too many years | Check the period in the access log |
| Invoice run stands still | A household without a class | Check the household of the last invoice number in the log |
| Wrong price for everybody | Tariff table with wrong first day | Check the table |
| Wrong price for one member | Wrong household class | Check the class |
| Every payment of a day open | Bank changed its file format | Ask the bank for the old format |
| Member sees an empty page | Household without a meter | Try a test member; if that works, tell the office |
| Visit plan with long drives | Map data missing | Restore the map data |
| Letters with empty fields | Caller uses old field names | Check the template's change list |
| Memory limit reached on dunmere or fenwright | A leak, both earlier times | Suspect a leak, not traffic |

## Expected copies and memory

| Service | Copies in production | Memory limit per copy |
|---|---|---|
| tambrel | 9 | 640Mi |
| skerrow | 3 | 1792Mi |
| ostwick | 4 | 4096Mi |
| brackle | 2 | 384Mi |
| corvane | 3 | 1408Mi |
| wendle | 2 | 704Mi |
| dunmere | 7 | 576Mi |
| yarrick | 2 | 1152Mi |
| lathby | 3 | 256Mi |
| mossop | 5 | 448Mi |
| fenwright | 2 | 2304Mi |

## Whom to wake

| Crew | Services |
|---|---|
| lantern | tambrel, skerrow, ostwick |
| bramble | brackle, corvane, wendle |
| cobalt | dunmere |
| thimble | yarrick, lathby |
| gannet | mossop, fenwright |

More in [ownership and contacts](ownership-and-contacts.md).
