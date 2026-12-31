---
title: mossop (alarms)
origin: derived
derived_from:
  - repos/field-work/services/mossop/README.md
  - repos/field-work/services/mossop/doc/when-it-breaks.md
  - repos/field-work/services/mossop/cmd/mossop/main.go
  - repos/field-work/services/mossop/manifests/production.yaml
  - repos/field-work/services/mossop/manifests/staging.yaml
  - repos/platform/handbook/who-calls-whom.md
  - repos/platform/handbook/who-does-what.md
  - repos/platform/looking-back/02-11-late-alarms.md
---

# mossop: alarms

mossop tells people that something is wrong: the control room by telephone, members by letter. It groups alarms so that one burst pipe does not ring forty times.

| | |
|---|---|
| Owner | crew-gannet (although the code is in the `field-work` repository) |
| Port | 9337 |
| Release | 0.9.12 |
| Time limit (`ALARM_SEND_DEADLINE`) | 5s production, 12s staging |
| Retries | up to 8 |
| Body and rate limits | none configured |
| Copies | 5 production, 1 staging |
| Memory limit | 448Mi per copy |

## Calling it

mossop listens on port 9337 and two services call it, but there is no API description and its source registers no routes. Ask crew-gannet for the interface.

## Behaviour worth knowing

- Alarms for the same street are held back briefly and sent as one.
- The first alarm of a new kind is never held back.
- The telephone call comes before the letters. This order was changed after [the night of the late alarms](../lessons-from-incidents.md).

## Dependencies

- Calls: [fenwright](fenwright.md).
- Called by: [skerrow](skerrow.md), [lathby](lathby.md).
- **[tambrel](tambrel.md) must never call it.**

## When it is in trouble

| Sign | Meaning | Action |
|---|---|---|
| MOS-E26 | An alarm for a street was not delivered in time | Check fenwright as well. Take even a single line seriously: in the February incident it appeared only once |
| MOS-E29 | An alarm names an unknown street | The request was not possible; look at the data |
| Control room hears nothing | Broken delivery, or grouping | Ring the test number on the back page of the shift book. If the test arrives, the alarm was grouped with an earlier one |
| Many FEN-E33 in fenwright's log | mossop may be stuck retrying letters | Look at mossop too |
| Fewer than 5 copies, or a restart | Probably the 448Mi memory limit, which looks like a crash | Count the copies and check memory |

If you are stuck, wake crew-gannet.

See also: [on-call cheat sheet](../on-call-cheat-sheet.md), [limits and timeouts](../limits-and-timeouts.md).
