---
title: Ownership and contacts
origin: derived
derived_from:
  - repos/platform/handbook/who-does-what.md
  - repos/platform/handbook/on-duty.md
  - repos/telemetry/.github/CODEOWNERS
  - repos/billing/.github/CODEOWNERS
  - repos/dunmere/.github/CODEOWNERS
  - repos/field-work/CODEOWNERS
  - repos/fenwright/.github/CODEOWNERS
  - repos/billing/brackle/README.md
  - repos/billing/docs/ops/brackle.md
  - repos/billing/docs/ops/corvane.md
  - repos/billing/docs/ops/wendle.md
  - repos/dunmere/docs/operations.md
  - repos/field-work/services/lathby/doc/when-it-breaks.md
  - repos/field-work/services/mossop/doc/when-it-breaks.md
---

# Ownership and contacts

A crew owns its programs completely, from the first line of code to the last page at night.

| Crew | Area | Services | Review handle |
|---|---|---|---|
| crew-lantern | Everything that happens to a reading | [tambrel](services/tambrel.md), [skerrow](services/skerrow.md), [ostwick](services/ostwick.md) | `@orlebeck/crew-lantern` |
| crew-bramble | Tariffs, invoices, payments | [brackle](services/brackle.md), [corvane](services/corvane.md), [wendle](services/wendle.md) | `@orlebeck/crew-bramble` |
| crew-cobalt | What members see | [dunmere](services/dunmere.md) | `@orlebeck/crew-cobalt` |
| crew-thimble | Work in the field | [yarrick](services/yarrick.md), [lathby](services/lathby.md) | `@orlebeck/crew-thimble` |
| crew-gannet | Letters and alarms | [mossop](services/mossop.md), [fenwright](services/fenwright.md) | `@orlebeck/crew-gannet` |

**The usual trap:** mossop is in the `field-work` repository next to yarrick and lathby, but it belongs to crew-gannet, not crew-thimble.

A program that seems to belong to nobody belongs to whoever changed it last, until the next meeting.

## Reviews

The `CODEOWNERS` file in each repository names the crew above. Changes in `billing` always need **two reviewers**.

## Whom to contact

| Situation | Contact |
|---|---|
| Question about a service | The owning crew. crew-bramble's channel is open to everybody |
| Out of hours | The one person on duty for the whole platform; see the [cheat sheet](on-call-cheat-sheet.md) |
| Person on duty is stuck | Wake the owning crew |
| A valve does not answer | The control room, by telephone |
| Bad billing data (BRK-E52, CRV-E67, WEN-E79) or a household without a meter | The office |
| Bank file in a new format | The bank |

The repositories contain no telephone numbers or channel names. The alarm test number is on the back page of the shift book.
