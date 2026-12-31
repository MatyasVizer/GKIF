---
title: Ownership and contacts
origin: derived
derived_from:
  - repos/docs-site/docs/teams.md
  - repos/docs-site/docs/on-call/rota.md
  - repos/docs-site/docs/on-call/during-the-sale.md
  - repos/docs-site/docs/on-call/before-the-sale.md
  - repos/docs-site/docs/on-call/after-the-hammer.md
  - repos/docs-site/docs/routines/before-a-sale.md
  - repos/docs-site/docs/why/estimates-stay-indoors.md
  - repos/catalogue/lotbook/README.md
  - repos/catalogue/provena/README.md
  - repos/cloud/README.md
  - repos/bidding/ownership.yml
  - repos/catalogue/ownership.yml
  - repos/consignment/ownership.yml
  - repos/settlement/ownership.yml
  - repos/frontroom/ownership.yml
---

# Ownership and contacts

## Teams

| Team | Looks after | Services | Chat |
|---|---|---|---|
| Ochre | everything while a sale is running | [gavel](services/gavel.md), [paddleroll](services/paddleroll.md), [wantlist](services/wantlist.md) | `#ochre-help` |
| Indigo | descriptions, photographs, estimates | [lotbook](services/lotbook.md), [guideprice](services/guideprice.md), [provena](services/provena.md) | `#indigo-help` |
| Umber | objects entering and leaving the building | [consigndesk](services/consigndesk.md), [cratework](services/cratework.md) | `#umber-help` |
| Viridian | money from buyers and to sellers | [hammerbill](services/hammerbill.md), [sellerpay](services/sellerpay.md) | `#viridian-help` |
| Madder | what the public sees | [frontroom](services/frontroom.md) | `#madder-help` |

Teams are named after pigments so that the name survives a change of work.

Each team's services sit in one repository: Ochre in `bidding`, Indigo in `catalogue`, Umber in `consignment`, Viridian in `settlement`, Madder in `frontroom`. The `cloud` and `docs-site` repositories have no ownership file, so the sources do not say who owns them.

## Getting help

- **A question:** ask in the team's channel.
- **An incident:** follow the [on-call cheat sheet](on-call.md). Page the owning team if it is not solved within an hour.

## Other people you may need

| Who | For what |
|---|---|
| The clerk beside the rostrum | slowing or pausing a sale; number of absentee bids |
| The photographers | holding an upload that slows lotbook |
| The specialists | lot descriptions, which only they may change; signing estimates |
| The legal department | any hit in the registers of stolen art |
| The accounts department | the users of sellerpay |
| The porters | drivers who come the same day |

## Ownership files

Every service repository has an `ownership.yml` listing its components with owner, kind (`api` or `worker`), chat channel and purpose. The pager and the monthly cost report read it, so a wrong entry pages the wrong team. When a service changes hands, update that file and the teams page in `docs-site`.
