---
title: Platform overview
origin: derived
derived_from:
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
  - repos/platform/handbook/who-does-what.md
  - repos/platform/handbook/who-calls-whom.md
  - repos/platform/handbook/patience.md
  - repos/platform/handbook/on-duty.md
---

# Platform overview

Orlebeck Water Cooperative runs eleven services. Five crews own them, and the code is in five repositories; a sixth, `platform`, holds the handbook, the decisions and the incident reviews.

## The services

| Service | What it does | Crew | Repository | Port |
|---|---|---|---|---|
| [tambrel](services/tambrel.md) | Takes in meter readings | lantern | `telemetry` | 8110 |
| [skerrow](services/skerrow.md) | Checks readings for the impossible | lantern | `telemetry` | 8124 |
| [ostwick](services/ostwick.md) | Archive of all readings | lantern | `telemetry` | 8131 |
| [brackle](services/brackle.md) | Tariffs | bramble | `billing` | 8230 |
| [corvane](services/corvane.md) | Invoices | bramble | `billing` | 8242 |
| [wendle](services/wendle.md) | Matches bank payments to invoices | bramble | `billing` | 8255 |
| [dunmere](services/dunmere.md) | Customer portal | cobalt | `dunmere` | 3070 |
| [yarrick](services/yarrick.md) | Plans fitters' visits | thimble | `field-work` | 9310 |
| [lathby](services/lathby.md) | Opens and closes street valves | thimble | `field-work` | 9322 |
| [mossop](services/mossop.md) | Raises alarms | gannet | `field-work` | 9337 |
| [fenwright](services/fenwright.md) | Makes letters | gannet | `fenwright` | 8460 |

## How the work flows

**A reading.** A meter or street collector sends it to tambrel, which stores it in ostwick. skerrow reads new entries from ostwick and sends alarms through mossop, which telephones the control room and has letters to members made by fenwright.

**An invoice.** Four times a year corvane combines tariffs from brackle with readings from ostwick and has letters made by fenwright. Each morning wendle matches the bank's payments to the invoices in corvane.

**A member.** dunmere is the only program with a login page. It gets what it shows from corvane, tambrel and yarrick, never directly from the archive.

**Field work.** yarrick plans visits. lathby moves valves, and only when a person sends the order.

## Environments

Production runs everything. Staging shares two machines, so most time limits are longer there. skerrow and wendle do not run in staging.

## Where to go next

- Something is broken: [on-call cheat sheet](on-call-cheat-sheet.md)
- Quick answers: [FAQ](faq.md)
- Numbers: [limits and timeouts](limits-and-timeouts.md), [configuration](configuration.md)
- Endpoints: [API reference](api-reference.md)
- Who calls whom: [service dependencies](service-dependencies.md)
- People: [ownership and contacts](ownership-and-contacts.md)
- Shipping: [releases](releases.md)
- History: [lessons from incidents](lessons-from-incidents.md)
