---
title: Limits and timeouts
origin: derived
derived_from:
  - repos/tech-guide/reference/time-limits.md
  - repos/tech-guide/reference/sizing.md
  - repos/tech-guide/how-to/set-up-a-depot-tablet.md
  - repos/tech-guide/how-to/restore-a-database.md
  - repos/tech-guide/how-to/release.md
  - repos/api-gateway/README.md
  - repos/api-gateway/kong/kong.yml
  - repos/hire-core/services/hire-desk/config/production.yml
  - repos/depot-ops/config/production.exs
  - repos/accounts/invoice-press/README.md
  - repos/accounts/invoice-press/settings/production.ini
  - repos/accounts/credit-watch/settings/production.ini
  - repos/web-counter/config/production.json
---

# Limits and timeouts

## Time limits and retries

When its time limit passes, a service stops working on the request or batch and logs a `..._timed_out` code. Callers of an HTTP service get a 504.

| Service | Production | Staging | Retries of its own calls |
|:--|--:|--:|--:|
| [hire-desk](services/hire-desk.md) | 15 s | 40 s | 3 |
| [machine-register](services/machine-register.md) | 5 s | 14 s | makes no calls |
| [price-list](services/price-list.md) | 650 ms | 1900 ms | makes no calls |
| [yard-board](services/yard-board.md) | 8 s | 22 s | 2 |
| [workshop-queue](services/workshop-queue.md) | 30 s | 75 s | 4 |
| [haulage-planner](services/haulage-planner.md) | 55 s | 130 s | 3 |
| [machine-pulse](services/machine-pulse.md) | 80 s | not deployed | 5 |
| [invoice-press](services/invoice-press.md) | 35 s | 95 s | 0 |
| [deposit-box](services/deposit-box.md) | 18 s | 45 s | no calls to our services |
| [credit-watch](services/credit-watch.md) | 100 s | not deployed | 2 |
| [web-counter](services/web-counter.md) | 11 s | 26 s | 2 |

Staging limits are wider only because staging has old disks. Do not take them as a target for production.

invoice-press never retries, because the bookkeeping package would record each repeat as a new invoice.

The setting names are in [configuration](configuration.md). Raising a limit is not a remedy for an alert; see the [on-call cheat sheet](on-call-cheat-sheet.md).

## Gateway limits

These apply to traffic that enters through Kong. Services calling each other directly are not affected.

| Service | Requests per minute | Largest body |
|:--|--:|--:|
| hire-desk | 1600 | 7 MiB |
| machine-register | 3800 | 12 MiB |
| price-list | 5600 | 2 MiB |
| yard-board | 2600 | 1 MiB |
| workshop-queue | 340 | 18 MiB |
| haulage-planner | 210 | 3 MiB |
| invoice-press | no limit | 9 MiB |
| deposit-box | 750 | 4 MiB |
| web-counter | 2900 | 6 MiB |

The rate is counted per client, and a client is an API key, not an IP address. Over the limit you get a 429 and can continue in the next minute. machine-pulse and credit-watch have no gateway route.

## Production sizes

| Service | Instances | Memory each (MiB) |
|:--|--:|--:|
| hire-desk | 6 | 1280 |
| machine-register | 4 | 2048 |
| price-list | 3 | 512 |
| yard-board | 3 | 448 |
| workshop-queue | 2 | 704 |
| haulage-planner | 2 | 1664 |
| machine-pulse | 2 | 320 |
| invoice-press | 2 | 960 |
| deposit-box | 3 | 384 |
| credit-watch | 2 | 256 |
| web-counter | 8 | 832 |

Staging runs one instance of each, and neither of the two workers. Nomad kills a program that exceeds its memory.

## Other limits

| What | Value |
|:--|:--|
| Depot tablet session | 10 hours |
| Database backups kept | 45 days |
| Rollback without asking the team | within 90 minutes of a release |
