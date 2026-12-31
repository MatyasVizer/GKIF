---
title: Limits and timeouts
origin: original
updated: 2026-11-30
---

# Limits and timeouts

The deployment files and API descriptions are what the machines use. This page repeats the values for planning.

## Limits

| Service | Rate limit (requests per minute) | Largest request body | Memory limit | Retries |
|---|---|---|---|---|
| thrushgate | 3000 | 6 MiB | 768 MiB | 0 (does not retry) |
| quenby-identity | 1800 | 1 MiB | 384 MiB | 2 |
| brindle-orders | 1500 | 2 MiB | 1024 MiB | 3 |
| varnholt-pricing | 3200 | 3 MiB | 640 MiB | 2 |
| pellin-catalog | 4000 | 12 MiB | 1536 MiB | 2 |
| casselyn-refunds | 600 | 4 MiB | 512 MiB | 3 |
| marrow-ledger | 900 | 3 MiB | 2048 MiB | 0 (does not retry) |
| lindrop-dispatch | 450 | 8 MiB | 1280 MiB | 5 |
| wexel-returns | 350 | 5 MiB | 448 MiB | 4 |
| ospry-notify | 5200 | 7 MiB | 320 MiB | 0 (does not retry) |

## Request timeouts

| Service | Production | Staging |
|---|---|---|
| thrushgate | 15 s | 40 s |
| quenby-identity | 4 s | 9 s |
| brindle-orders | 11 s | 20 s |
| varnholt-pricing | 3 s | 7 s |
| pellin-catalog | 900 ms | 2500 ms |
| casselyn-refunds | 20 s | 30 s |
| marrow-ledger | 6 s | 18 s |
| lindrop-dispatch | 25 s | 50 s |
| wexel-returns | 10 s | 35 s |
| ospry-notify | 5 s | 14 s |
