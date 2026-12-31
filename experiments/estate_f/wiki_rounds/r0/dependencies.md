---
title: Service dependencies
origin: derived
derived_from:
  - repos/docs-site/docs/map/who-calls-whom.md
  - repos/docs-site/docs/map/calls-we-do-not-want.md
  - repos/docs-site/docs/map/workspace.dsl
  - repos/docs-site/docs/on-call/before-the-sale.md
  - repos/docs-site/docs/on-call/during-the-sale.md
  - repos/docs-site/docs/on-call/after-the-hammer.md
  - repos/docs-site/docs/why/bidding-never-touches-money.md
  - repos/docs-site/docs/why/estimates-stay-indoors.md
---

# Service dependencies

## Who calls whom

| Service | Calls | Is called by |
|---|---|---|
| [gavel](services/gavel.md) | lotbook, paddleroll | hammerbill, frontroom |
| [paddleroll](services/paddleroll.md) | – | gavel, wantlist, hammerbill, frontroom |
| [wantlist](services/wantlist.md) | lotbook, paddleroll | – |
| [lotbook](services/lotbook.md) | guideprice | gavel, wantlist, provena, consigndesk, frontroom |
| [guideprice](services/guideprice.md) | – | lotbook, consigndesk |
| [provena](services/provena.md) | consigndesk, lotbook | – |
| [consigndesk](services/consigndesk.md) | guideprice, lotbook | provena, cratework, sellerpay |
| [cratework](services/cratework.md) | consigndesk, hammerbill | – |
| [hammerbill](services/hammerbill.md) | gavel, paddleroll | cratework, sellerpay |
| [sellerpay](services/sellerpay.md) | hammerbill, consigndesk | – |
| [frontroom](services/frontroom.md) | lotbook, gavel, paddleroll | – |

Objects move from the consignment desk to the van; most calls run the other way, from later stages back to earlier ones.

## If one is down

Direct callers feel it first, then their callers.

| Down | Direct callers | Reached through them |
|---|---|---|
| guideprice | lotbook, consigndesk | gavel, wantlist, provena, frontroom, cratework, sellerpay, hammerbill |
| lotbook | gavel, wantlist, provena, consigndesk, frontroom | hammerbill, cratework, sellerpay |
| paddleroll | gavel, wantlist, hammerbill, frontroom | cratework, sellerpay |
| gavel | hammerbill, frontroom | cratework, sellerpay |
| consigndesk | provena, cratework, sellerpay | – |
| hammerbill | cratework, sellerpay | – |

This follows from the call map and shows what could be affected. Whether a particular request fails depends on whether it needs that call.

## Outside dependencies

The runbooks mention these: the identity bureau (paddleroll), registers of stolen and lost art (provena), the bank (sellerpay) and carriers (cratework).

## Forbidden calls

The network allows these calls, but we have agreed not to make them. Reviewers send such a change back.

| Caller | Must not call | Why |
|---|---|---|
| wantlist | gavel | asking about every lot would slow the sale |
| cratework | paddleroll | drivers need an address, not a buyer's spending limit |
| frontroom | guideprice | estimates are private until a specialist has signed them |
| frontroom | hammerbill | invoices show the buyer's name |
| gavel | sellerpay | nothing in the heat of a sale may set money in motion |

Two of these have a recorded decision behind them. **gavel and sellerpay:** a sale was annulled after the seller had been told about the money, so payouts now start only from a paid invoice; money moves a day later than it could. **frontroom and guideprice:** the site wanted to show estimates during upload; they now reach the public only through the catalogue, and visitors wait some days.

See also: [platform overview](overview.md), [limits and timeouts](limits-and-timeouts.md).
