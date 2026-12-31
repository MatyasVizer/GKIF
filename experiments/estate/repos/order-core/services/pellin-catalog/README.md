---
title: pellin-catalog
origin: original
updated: 2026-11-30
---

# pellin-catalog

Pellin Catalog holds the article data: size, weight, handling class and the picture merchants see. Almost all of its traffic is reads.

Imports replace a merchant's whole article list. There is no partial import, and a file with a single bad row is refused as a whole.

## At a glance

| Item | Value |
|---|---|
| Owner | team-sable |
| Version | 1.9.4 |
| Port | 7429 |
| Write endpoint | `PUT /v1/articles` |
| Read endpoint | `GET /v1/articles/{articleId}` |
| Rate limit | 4000 requests per minute |
| Largest request body | 12 MiB |
| Retries | 2 |

## Neighbours

It calls no other service of ours. pellin-catalog must not be called from ospry-notify.
