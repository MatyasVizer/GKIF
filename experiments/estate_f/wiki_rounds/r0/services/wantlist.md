---
title: wantlist
origin: derived
derived_from:
  - repos/bidding/src/Wantlist/README.md
  - repos/bidding/src/Wantlist/Program.cs
  - repos/bidding/src/Wantlist/appsettings.Production.json
  - repos/bidding/infra/wantlist.production.bicepparam
  - repos/bidding/ownership.yml
  - repos/docs-site/docs/map/who-calls-whom.md
  - repos/docs-site/docs/map/calls-we-do-not-want.md
  - repos/docs-site/docs/on-call/during-the-sale.md
  - repos/docs-site/docs/routines/releasing.md
---

# wantlist

A background worker that matches new lots against what collectors have told us they want, and writes to them.

| | |
|---|---|
| Owner | Ochre, `#ochre-help` |
| Version | 0.8.6 (.NET 9) |
| Repository | `bidding`, folder `src/Wantlist` |
| Port | 9042, health check only |
| Production | 2 replicas, 0.25 CPU and 0.5 GiB each |
| Staging | none; wantlist exists in production only |

## Calling it

You cannot. It has no API: it does one run after another, and its port answers `GET /healthz` and nothing else.

## Limits

- **Time budget:** 150 s per run (`AlertRunTimeoutSeconds`).
- **Retries:** up to five after a failed call, with a growing pause between them (`MaxRetries`).
- **Body size and quota:** not applicable.

## Dependencies

wantlist calls [lotbook](lotbook.md) and [paddleroll](paddleroll.md). It must not call [gavel](gavel.md), because asking about every lot would slow the sale. Nothing calls wantlist.

## When it is in trouble

**`AlertRunTimedOut`**: a run was left unfinished.

1. Look for a wish that matches everything, such as a single letter. Pause it, and the next run will go through.
2. Check that lotbook and paddleroll are healthy.
3. If the budget looks wrong, compare `AlertRunTimeoutSeconds` with what is deployed.
4. Not fixed within an hour: page Ochre.

**`AlertAddressBounced`** means a letter to a collector came back. It is not a fault; leave it alone.

## Good to know

- Some wishes are thirty years old and are kept on purpose. Do not tidy them away.
- With no staging copy, test a release against a copy of last month's lots. See [releases](../releases.md).
