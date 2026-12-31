---
title: Configuration
origin: derived
derived_from:
  - repos/accounts/deposit-box/settings/staging.ini
  - repos/hire-core/services/price-list/config/staging.yml
  - repos/hire-core/services/machine-register/config/staging.yml
  - repos/hire-core/services/hire-desk/config/production.yml
  - repos/hire-core/services/hire-desk/config/staging.yml
  - repos/hire-core/services/hire-desk/lib/app.rb
  - repos/hire-core/services/hire-desk/hire-desk.nomad.hcl
  - repos/hire-core/services/machine-register/config/production.yml
  - repos/hire-core/services/price-list/config/production.yml
  - repos/depot-ops/README.md
  - repos/depot-ops/config/config.exs
  - repos/depot-ops/config/production.exs
  - repos/depot-ops/config/staging.exs
  - repos/depot-ops/apps/yard_board/yard-board.nomad.hcl
  - repos/accounts/invoice-press/settings/production.ini
  - repos/accounts/invoice-press/settings/staging.ini
  - repos/accounts/invoice-press/invoice_press/app.py
  - repos/accounts/deposit-box/settings/production.ini
  - repos/accounts/credit-watch/settings/production.ini
  - repos/web-counter/config/production.json
  - repos/web-counter/config/staging.json
  - repos/web-counter/run/production.yaml
  - repos/api-gateway/README.md
  - repos/api-gateway/check.sh
---

# Configuration

Settings live in files beside the code, one file per environment. An environment variable selects the file.

| Repository | Settings files | Selected by |
|:--|:--|:--|
| `hire-core` | `services/<service>/config/production.yml`, `staging.yml` | `APP_ENV` |
| `depot-ops` | `config/production.exs`, `staging.exs`, shared by all four apps | `MIX_ENV` |
| `accounts` | `<service>/settings/production.ini`, `staging.ini` | `APP_ENV` |
| `web-counter` | `config/production.json`, `staging.json` | `NODE_ENV` |

[credit-watch](services/credit-watch.md) has only a production file, and [machine-pulse](services/machine-pulse.md) appears only in the production file of `depot-ops`. Neither runs in staging.

Because the `depot-ops` files are shared, an edit there can touch another app, including one owned by another team.

## Time limit settings

| Service | Setting | Unit in the file | Production value |
|:--|:--|:--|--:|
| hire-desk | `contract_save_timeout_sec` | seconds | 15 |
| machine-register | `register_lookup_timeout_sec` | seconds | 5 |
| price-list | `price_lookup_timeout_ms` | **milliseconds** | 650 |
| yard-board | `slot_update_timeout` | `:timer.seconds(n)` | 8 |
| workshop-queue | `job_booking_timeout` | `:timer.seconds(n)` | 30 |
| haulage-planner | `trip_plan_timeout` | `:timer.seconds(n)` | 55 |
| machine-pulse | `pulse_batch_timeout` | `:timer.seconds(n)` | 80 |
| invoice-press | `invoice_post_timeout_sec` | seconds | 35 |
| deposit-box | `card_hold_timeout_sec` | seconds | 18 |
| credit-watch | `score_fetch_timeout_sec` | seconds | 100 |
| web-counter | `backend.backend_reply_timeout_sec` | seconds | 11 |

Staging values are in [limits and timeouts](limits-and-timeouts.md).

## Other settings

- **`port`** is the same in both environments. In the Nomad job the port is written out again, so a change has to be made in both places, and in the gateway.
- **`retries`** is set for every service that calls another of ours. The value is the same in production and staging.
- **Addresses of other services** are Consul names such as `http://price-list.service.consul:4630`, and are identical in both environments.
- **Log level** is info in production and debug in staging. web-counter has no such setting.

## Instances and memory

These are not in the settings files. Look in `<service>.nomad.hcl`, or for web-counter in `run/production.yaml` and `run/staging.yaml`.

## Gateway

Rate and body limits are in `api-gateway/kong/kong.yml`. Run `check.sh` before merging and have a colleague read the change. After the merge, Kong restarts with the new file, one machine after another.

To ship a settings change, see [releases](releases.md).
