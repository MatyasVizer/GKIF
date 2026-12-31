---
title: chapati (shopkeeper portal)
origin: derived
derived_from:
  - repos/shopfront/README.md
  - repos/shopfront/openapi.yaml
  - repos/shopfront/config/services.yaml
  - repos/shopfront/docker/nginx.conf
  - repos/shopfront/manifest.production.yml
  - repos/shopfront/manifest.staging.yml
  - repos/shopfront/src/Problem.php
  - repos/groundworks/gateway/krakend.json
  - repos/notebook/src/fits/calls.dot
  - repos/notebook/src/fits/keep-apart.md
  - repos/notebook/src/settled/pages-with-an-outside-host.md
  - repos/notebook/src/night/too-slow.md
  - repos/notebook/src/night/turned-away.md
---

# chapati, the shopkeeper portal

chapati serves the web pages where shopkeepers place orders and read their statements. Most use it on a telephone, standing up, with floury fingers, so the buttons are large on purpose.

The only data it stores itself are standing orders, the ones that come back each week.

| | |
|---|---|
| Owner | Nene squad (`sq-nene`), see [ownership](../ownership-and-contacts.md) |
| Repository | `shopfront` (PHP, Symfony) |
| Release | 18.2.1 |
| Internal address | `chapati.wrenbury.internal:17510` |
| Public pages | `shops.wrenbury.example`; staging `shops-staging.wrenbury.example` |
| Production | 5 copies, 1536 MiB each |
| Staging | 1 copy, 1536 MiB |

## Where it runs

Unlike everything else, chapati runs on Cloud Foundry at an outside host, not at Amazon. This was settled on 12 May 2026, after an Amazon outage on a bank holiday weekend left shops unable to read even the notice about it.

- Production: `cf push -f manifest.production.yml`
- Staging: `cf push -f manifest.staging.yml`

## Calling it

| Request | Purpose | Success |
|---|---|---|
| `POST /v1/standing-orders` | Create a standing order | 201 |
| `GET /v1/standing-orders/{standing_order_no}` | Read a standing order | 200 |
| `DELETE /v1/standing-orders/{standing_order_no}` | Cancel a standing order | 204 |

All three are also available through the [gateway](../api-reference.md).

## Limits and timeouts

| | |
|---|---|
| Time limit | 12 s in production, 31 s in staging (`page-part-timeout`) |
| Largest body | 7 MiB, enforced by nginx |
| Gateway rate limit | 3600 requests per minute per client |
| Retries on failed calls | 2 |

When the time limit is reached, the page is sent without the missing part.

## Dependencies

- Calls [bannock](bannock.md), [challah](challah.md) and [panettone](panettone.md).
- No service calls it.
- Must never call [lavash](lavash.md): recipes stay away from anything reachable from the internet.

## When it is in trouble

**`PAGE-504` (out of time).** The message names the part of the page that stayed empty, which points to the service to check. Put up the notice that sends shops to the telephone line. It is staffed until the book closes, and the people there type in orders faster than you can repair a page.

**`PAGE-403` (refused).** A shop tried to see another shop's page.

**413.** Usually a shop sending a scanned list above 7 MiB.

**Restarts.** See the [on-call cheat sheet](../on-call-cheat-sheet.md).
