---
title: frontroom
origin: derived
derived_from:
  - repos/frontroom/README.md
  - repos/frontroom/api.yml
  - repos/frontroom/package.json
  - repos/frontroom/src/server.ts
  - repos/frontroom/src/config/production.ts
  - repos/frontroom/src/config/staging.ts
  - repos/frontroom/fly.production.toml
  - repos/frontroom/fly.staging.toml
  - repos/frontroom/ownership.yml
  - repos/cloud/apim/frontroom/policy.xml
  - repos/docs-site/docs/map/calls-we-do-not-want.md
  - repos/docs-site/docs/on-call/during-the-sale.md
  - repos/docs-site/docs/why/the-site-lives-elsewhere.md
---

# frontroom

The public website, where people browse the catalogue, watch a sale and bid from home.

| | |
|---|---|
| Owner | Madder, `#madder-help` |
| Version | 21.4.3 (TypeScript, Fastify, React) |
| Repository | `frontroom` |
| Address | `http://frontroom.apps.everscombe.example:3300` |
| Production | 6 replicas on Fly.io, 2 shared CPUs and 1 GiB each |
| Staging | 1 replica of the same size |

## Calling it

| Request | Effect | Success |
|---|---|---|
| `POST /v1/watchlists` | remember lots for a visitor | 201 |
| `GET /v1/watchlists/{watchlistId}` | show a watchlist | 200 |
| `DELETE /v1/watchlists/{watchlistId}` | forget a watchlist | 204 |
| `GET /health` | health check | 200 |

## Limits

- **Time budget:** 10 s in production, 27 s in staging (`upstreamAnswerTimeoutSeconds`). When it runs out, the page is still sent, with a grey box where the missing part belongs.
- **Largest body:** 4 MiB.
- **Quota for outside clients:** 3,400 requests per minute per client.
- **Retries:** up to two after a failed call, with a growing pause between them (`maxRetries`).

## Dependencies

Every view is built from [lotbook](lotbook.md), [gavel](gavel.md) and [paddleroll](paddleroll.md). No service calls frontroom.

It must not call [guideprice](guideprice.md) (unsigned estimates are private) or [hammerbill](hammerbill.md) (invoices show the buyer's name).

## Hosting

frontroom is the only service outside Azure. It runs on Fly.io across three continents, because bidders in Asia used to see the price later than the room did. A WireGuard tunnel connects it to the other services. The price is two clouds, two bills and two ways to publish.

```sh
npm ci && npm run dev                          # local, port 3300, uses staging services
flyctl deploy --config fly.production.toml     # publish; read the release rules first
```

See [releases](../releases.md) before publishing.

## When it is in trouble

**`UpstreamAnswerTimedOut`** (503): a view was shown half empty.

1. Switch the site to the printed catalogue, a set of plain files. Visitors can still read, and bidders can ring the telephone desk.
2. Check that lotbook, gavel and paddleroll are healthy.
3. If the budget looks wrong, compare `upstreamAnswerTimeoutSeconds` with what is deployed.
4. Not fixed within an hour: page Madder.

**`WatchlistFull`** is a refusal: the watchlist holds as many lots as it can. Leave it alone.

See also: [on-call cheat sheet](../on-call.md), [dependencies](../dependencies.md).
