---
title: Limits and timeouts
origin: derived
derived_from:
  - repos/notebook/src/lookup/time-limits.md
  - repos/notebook/src/night/too-slow.md
  - repos/notebook/src/night/turned-away.md
  - repos/notebook/src/night/keeps-restarting.md
  - repos/groundworks/README.md
  - repos/orders-and-accounts/bannock/src/main/resources/application.properties
  - repos/orders-and-accounts/panettone/README.md
  - repos/orders-and-accounts/panettone/src/main/resources/application.properties
  - repos/bakehouse/README.md
  - repos/bakehouse/focaccia/settings.toml
  - repos/bakehouse/lavash/settings.toml
  - repos/bakehouse/stollen/settings.toml
  - repos/bakehouse/challah/settings.toml
  - repos/night-jobs/pretzel/settings.toml
  - repos/night-jobs/ciabatta/settings.toml
  - repos/dispatch/injera/config/production.toml
  - repos/dispatch/farinata/config/production.toml
  - repos/shopfront/config/services.yaml
  - repos/shopfront/docker/nginx.conf
---

# Limits and timeouts

## Time limits

Each service has one time limit for one piece of work. When it is reached, the service gives up and logs a code ending in 504. A change takes effect with the next deployment.

| Service | Production | Staging | Setting | Code |
|---|---|---|---|---|
| [bannock](services/bannock.md) | 1600 ms | 4200 ms | `order-save-timeout` | `ORDER-504` |
| [panettone](services/panettone.md) | 17 s | 44 s | `statement-run-timeout` | `STATEMENT-504` |
| [focaccia](services/focaccia.md) | 55 s | 140 s | `bake-plan-timeout` | `PLAN-504` |
| [lavash](services/lavash.md) | 3 s | 8 s | `recipe-read-timeout` | `RECIPE-504` |
| [stollen](services/stollen.md) | 11 s | 29 s | `stock-count-timeout` | `STOCK-504` |
| [challah](services/challah.md) | 6 s | 15 s | `label-print-timeout` | `LABEL-504` |
| [pretzel](services/pretzel.md) | 130 s | 210 s | `oven-round-timeout` | `OVEN-504` |
| [ciabatta](services/ciabatta.md) | 420 s | no staging | `forecast-run-timeout` | `FORECAST-504` |
| [injera](services/injera.md) | 28 s | 75 s | `round-plan-timeout` | `ROUND-504` |
| [farinata](services/farinata.md) | 9 s | 23 s | `crate-scan-timeout` | `CRATE-504` |
| [chapati](services/chapati.md) | 12 s | 31 s | `page-part-timeout` | `PAGE-504` |

bannock is the only one given in milliseconds. Staging gets more time because all its databases share one small machine, so do not judge production speed by it.

Never raise a time limit at night. It makes the next service in the chain wait longer, and in the morning nobody remembers.

## Body size, rate limit and retries

| Service | Largest body | Requests per minute per client | Retries on failed calls |
|---|---|---|---|
| bannock | 2 MiB | 5200 | 3 |
| panettone | 3 MiB | not on the gateway | 0, on purpose |
| focaccia | 10 MiB | 310 | not set or documented |
| lavash | 12 MiB | 2900 | calls nobody |
| stollen | 5 MiB | 760 | 2 |
| challah | 1 MiB | 1350 | 4 |
| pretzel | job, no API | job, no API | 5 |
| ciabatta | job, no API | job, no API | not set or documented |
| injera | 4 MiB | 240 | 3 |
| farinata | 6 MiB | 1800 | calls nobody |
| chapati | 7 MiB | 3600 | 2 |

- **Too large a body** gets a 413, and the service's log stays empty.
- **Too many requests** get a 429 from the gateway. Wait for the next minute. The gateway counts each client separately, by the `X-Client-Id` header. Calls inside the network do not pass through the gateway and are not counted.
- **panettone never retries**, because a second attempt once billed a shop twice.

Production and staging have the same body limits and retries.

## Copies and memory

| Service | Copies in production | Memory limit (MiB) |
|---|---|---|
| bannock | 6 | 2048 |
| panettone | 2 | 1024 |
| focaccia | 2 | 4096 |
| lavash | 4 | 1024 |
| stollen | 3 | 2048 |
| challah | 3 | 512 |
| pretzel | 2 | 1024 |
| ciabatta | 2 | 6144 |
| injera | 2 | 2048 |
| farinata | 3 | 512 |
| chapati | 5 | 1536 |

Staging runs one copy of each, except ciabatta, which has none there. A copy that reaches its memory limit is stopped and replaced; see the [on-call cheat sheet](on-call-cheat-sheet.md). To change any of these values, see [configuration](configuration.md).
