# frontroom

The website, where people leaf through the catalogue, watch a sale and bid from home.

Made by team Madder. Version 21.4.3 is live.

## Run it

```sh
npm ci
npm run dev
```

The site then answers on port 3300 and uses the staging programs.

## Where the content comes from

Every view of frontroom is put together from its upstreams lotbook and gavel. After a failed call frontroom retries up to two times, with a growing pause in between.

The time budget of frontroom is 10 seconds in production and 27 seconds in staging. `upstreamAnswerTimeoutSeconds` in `src/config/` sets it. When it is used up, the view is sent with a grey box in the empty place.

## What the browser may ask

| Purpose | Request |
|---|---|
| Remember lots for a visitor | `POST /v1/watchlists` |
| Show what was remembered | `GET /v1/watchlists/{watchlistId}` |
| Forget it all | `DELETE /v1/watchlists/{watchlistId}` |

The site refuses a body of more than 4 MiB.

## Hosting

The site runs on Fly.io, near the bidders, and not in our own Azure subscription. A WireGuard tunnel leads from there to the other programs. `flyctl deploy --config fly.production.toml` publishes it.

Most visitors never bid. They come for the photographs, and they stay longest on the odd things.
