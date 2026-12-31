---
title: Service dependencies
origin: derived
derived_from:
  - repos/platform/handbook/who-calls-whom.md
  - repos/platform/decisions/03-valve-orders-are-sent-once.md
  - repos/platform/decisions/09-the-portal-stays-out-of-the-archive.md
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
---

# Service dependencies

## Who calls whom at run time

| Service | Calls | Is called by |
|---|---|---|
| [tambrel](services/tambrel.md) | ostwick | dunmere |
| [skerrow](services/skerrow.md) | ostwick, mossop | – |
| [ostwick](services/ostwick.md) | – | tambrel, skerrow, corvane |
| [brackle](services/brackle.md) | – | corvane |
| [corvane](services/corvane.md) | brackle, ostwick, fenwright | wendle, dunmere |
| [wendle](services/wendle.md) | corvane | – |
| [dunmere](services/dunmere.md) | corvane, tambrel, yarrick | – |
| [yarrick](services/yarrick.md) | fenwright | dunmere |
| [lathby](services/lathby.md) | mossop | – |
| [mossop](services/mossop.md) | fenwright | skerrow, lathby |
| [fenwright](services/fenwright.md) | – | corvane, yarrick, mossop |

## If a service is down

Worked out from the table, following the calls upwards:

| Down | Directly affected | Affected through them |
|---|---|---|
| ostwick | tambrel, skerrow, corvane | dunmere, wendle |
| fenwright | corvane, yarrick, mossop | dunmere, wendle, skerrow, lathby |
| brackle | corvane | dunmere, wendle |
| corvane | dunmere, wendle | – |
| mossop | skerrow, lathby | – |
| tambrel or yarrick | dunmere | – |

ostwick and fenwright are the two services most others lean on. How badly a caller suffers depends on what it was doing; the repositories do not describe fallbacks.

## Forbidden calls

| Call | Reason |
|---|---|
| dunmere → ostwick | Portal charts once halted the archive, and with it the burst-pipe checks (decision 9). The price is that charts are a day old |
| dunmere → lathby | A person must send every valve order; members can only ask (decision 3) |
| yarrick → corvane | No reason recorded |
| tambrel → mossop | No reason recorded |

The handbook says that the reasons are in `platform/decisions/`, but only the first two are covered there.

If you need one of these calls, write a new decision. Do not simply add the address to the settings.

See also: [who gives up first](limits-and-timeouts.md#who-gives-up-first), [addresses](configuration.md#addresses-of-other-services).
