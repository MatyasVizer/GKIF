---
title: Frequently asked questions
origin: derived
derived_from:
  - repos/docs-site/docs/on-call/rota.md
  - repos/docs-site/docs/on-call/before-the-sale.md
  - repos/docs-site/docs/on-call/during-the-sale.md
  - repos/docs-site/docs/on-call/after-the-hammer.md
  - repos/docs-site/docs/numbers/time-budgets.md
  - repos/docs-site/docs/numbers/ports-and-versions.md
  - repos/docs-site/docs/numbers/capacity.md
  - repos/docs-site/docs/map/calls-we-do-not-want.md
  - repos/docs-site/docs/routines/releasing.md
  - repos/docs-site/docs/routines/records-and-secrets.md
  - repos/docs-site/docs/why/the-site-lives-elsewhere.md
  - repos/docs-site/docs/teams.md
  - repos/cloud/README.md
  - repos/cloud/bicep/container-app.bicep
  - repos/catalogue/lotbook/README.md
  - repos/catalogue/provena/README.md
  - repos/consignment/consigndesk/README.md
  - repos/bidding/src/Gavel/README.md
  - repos/bidding/src/Paddleroll/README.md
  - repos/settlement/README.md
  - repos/frontroom/README.md
---

# Frequently asked questions

## Errors and incidents

### A code in the log does not end in `TimedOut`. Is something broken?

No. Such codes are refusals, for example `BidBelowIncrement` or `LotAlreadySold`, and the service did its job. The full list is on the [on-call cheat sheet](on-call.md#codes-to-leave-alone).

### I got a 503. What does it mean?

The service used up its time budget. The code tells you which one, and the [cheat sheet](on-call.md#timeouts-and-first-action) tells you what to do first.

### A payout timed out. Can I send it again?

Not yet. Check with the bank whether the transfer went out. The bank does not recognise a repeated transfer, so a second attempt could pay the seller twice. That is also why [sellerpay](services/sellerpay.md) never retries by itself.

### Internet bids have stopped during a sale. What now?

Ask the clerk to slow the sale down, then see which lot is open. If it is a famous one, move the onlookers to the picture-only stream. See [gavel](services/gavel.md) and the [incident of June 2026](incidents.md).

### Part of a web page is a grey box. Why?

[frontroom](services/frontroom.md) did not get an answer from lotbook, gavel or paddleroll within its 10-second budget and sent the page without that part.

### When do I page the owning team?

When you have not solved the problem within an hour. Teams and channels are on [ownership and contacts](ownership.md).

## Calling services

### How long does a bid have before gavel gives up?

1200 milliseconds in production and 3500 in staging. The setting is `BidAcceptTimeoutMs`.

### How large may an upload be?

It depends on the service: 24 MiB for lotbook, 30 MiB for consigndesk, but only 1 MiB for gavel. See [request size](limits-and-timeouts.md#request-size-and-capacity).

### Do calls between our own services count against the quota?

No. Quotas apply per subscription key to clients who come through API Management. Our own services call each other directly.

### Can I show an estimate on the website by calling guideprice?

No. frontroom may not call [guideprice](services/guideprice.md). An estimate becomes public through the catalogue, after a specialist has signed it. Other calls we do not allow are listed under [forbidden calls](dependencies.md#forbidden-calls).

### How do I cancel a consignment or an invoice?

For a consignment, send `POST /v2/consignments/{consignmentId}/withdrawal` to [consigndesk](services/consigndesk.md). An invoice cannot be called back through the API of [hammerbill](services/hammerbill.md).

### How do I call provena or wantlist?

You cannot. Both are background workers, and their ports exist only for health checks.

## Releasing and configuration

### Can I release today?

Only if there is no sale today and none starts within the next 18 hours. See [releases](releases.md).

### Why can I not find provena or wantlist in staging?

They exist in production only. Test them against a copy of last month's lots.

### It works in staging but times out in production. Why?

Staging budgets are two to three times longer, and the staging database is small. Compare the [time budgets](limits-and-timeouts.md#time-budgets).

### Will a service scale up under load?

Not the ones in Azure. The shared module sets the minimum and maximum number of replicas to the same value. Change `replicas` in the parameter file if you need more.

### Where do I put a secret?

In Key Vault, never in a settings file. Secrets are replaced after 120 days, and the vault sends a reminder.

### How do I change a client's quota?

Edit `apim/<service>/policy.xml` in the `cloud` repository and merge to `main`. The pipeline publishes it. The value applies to every client of that API.

### Which port does a new service get?

The next free number of its repository. The number of a retired service is never reused.

### Why does frontroom deploy differently from everything else?

It runs on Fly.io to be near the bidders, so you publish it with `flyctl` rather than through Azure.

## Data and rules of the house

### May I correct a typo in a lot description?

No. Descriptions are part of the contract of sale, and only the specialists change them.

### A bid was recorded wrongly. Can I fix the record?

Never alter a bid record. Add a new record that points to the old one. Records are kept for 800 days, because buyers and sellers may dispute a sale for two years.

### Two people say they were paddle 214. Is that a bug?

No. Paddle numbers restart with each sale, so look up the number together with the sale.

### provena found a match. Do I tell the seller?

No. A match goes to the legal department, and nobody contacts the consignor before they have looked at it.
