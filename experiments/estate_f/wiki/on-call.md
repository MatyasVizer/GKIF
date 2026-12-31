---
title: On-call cheat sheet
origin: derived
derived_from:
  - repos/docs-site/docs/on-call/rota.md
  - repos/docs-site/docs/on-call/before-the-sale.md
  - repos/docs-site/docs/on-call/during-the-sale.md
  - repos/docs-site/docs/on-call/after-the-hammer.md
  - repos/docs-site/docs/numbers/time-budgets.md
  - repos/docs-site/docs/map/who-calls-whom.md
  - repos/docs-site/docs/teams.md
  - repos/docs-site/docs/routines/before-a-sale.md
  - repos/docs-site/docs/routines/releasing.md
---

# On-call cheat sheet

## First minute

1. **Is a sale running?** Speak to the clerk first and look at the screen second. About two lots are sold every minute.
2. **Read the code in the log.** It comes right after the service name.
   - Ends in `TimedOut`: a time budget ran out. Use the table below.
   - Anything else: a refusal. The service did what it should; leave it alone.
3. **Look downstream.** Check the services in the "Then check" column.
4. **Not solved within an hour:** page the owning team.

## Timeouts and first action

### During the sale

| Code | Service | Budget | Do first | Then check | Page |
|---|---|---|---|---|---|
| `BidAcceptTimedOut` | [gavel](services/gavel.md) | 1200 ms | Ask the clerk to slow the sale; move onlookers to the picture-only stream | lotbook, paddleroll | Ochre |
| `BidderCheckTimedOut` | [paddleroll](services/paddleroll.md) | 7 s | Look at the identity bureau's status page; the desk may admit people it knows by sight and enter them later | its own database | Ochre |
| `UpstreamAnswerTimedOut` | [frontroom](services/frontroom.md) | 10 s | Switch the site to the printed catalogue; bidders ring the telephone desk | lotbook, gavel, paddleroll | Madder |
| `AlertRunTimedOut` | [wantlist](services/wantlist.md) | 150 s | Find and pause a wish that matches everything | lotbook, paddleroll | Ochre |

### Before the sale

Hardly anything here needs mending at night, but it must be mended before the catalogue goes to the printer.

| Code | Service | Budget | Do first | Then check | Page |
|---|---|---|---|---|---|
| `ConsignmentSaveTimedOut` | [consigndesk](services/consigndesk.md) | 16 s | Write the receipt from the green pad; save again in parts | guideprice, lotbook | Umber |
| `RegisterSearchTimedOut` | [provena](services/provena.md) | 95 s | Leave out the register named in the message, for a day at most; do not print the lot until the search is made up | consigndesk, lotbook | Indigo |
| `ComparisonTimedOut` | [guideprice](services/guideprice.md) | 24 s | Narrow the search to a wood or a maker | its own database | Indigo |
| `LotQueryTimedOut` | [lotbook](services/lotbook.md) | 4 s | Ask the photographers to hold their upload until evening | guideprice | Indigo |

### After the hammer

Slow is fine here. Doing something twice is not.

| Code | Service | Budget | Do first | Then check | Page |
|---|---|---|---|---|---|
| `InvoiceIssueTimedOut` | [hammerbill](services/hammerbill.md) | 13 s | Wait until the sale is over; the cash desk can print a provisional invoice | gavel, paddleroll | Viridian |
| `BankTransferTimedOut` | [sellerpay](services/sellerpay.md) | 48 s | **Ask the bank whether the transfer went out before doing anything else** | hammerbill, consigndesk | Viridian |
| `CarrierOfferTimedOut` | [cratework](services/cratework.md) | 32 s | Leave out the carriers abroad and ask again | consigndesk, hammerbill | Umber |

Budgets are production values. Staging differs; see [limits and timeouts](limits-and-timeouts.md).

## Codes to leave alone

`BidBelowIncrement`, `BidderLimitReached`, `WatchlistFull`, `AlertAddressBounced`, `ConsignmentTermsMissing`, `RegisterEntryFound`, `ComparisonTooThin`, `LotAlreadySold`, `InvoiceBuyerUnknown`, `PayoutSaleUnpaid`, `ShipmentPermitNeeded`.

## Before a sale

- Start the warm-up 40 minutes before the first lot. It opens every lot once so the photographs are ready.
- Place a bid on the practice lot from the room, by telephone and from the site.
- Compare the clerk's number of absentee bids with the screen.
- Put the green pad on the front desk.
- Check that nobody is releasing: the [quiet period](releases.md#quiet-period) starts 18 hours before the sale.

## The rota

One person carries the pager for a week. A different person sits in the saleroom while a sale is on. Hand over on Monday, in person if possible, and say what you put off.

Team channels are on [ownership and contacts](ownership.md).
