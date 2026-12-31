---
title: Configuration
origin: derived
derived_from:
  - repos/notebook/src/lookup/time-limits.md
  - repos/orders-and-accounts/bannock/src/main/resources/application.properties
  - repos/orders-and-accounts/panettone/src/main/resources/application.properties
  - repos/bakehouse/README.md
  - repos/bakehouse/focaccia/settings.toml
  - repos/bakehouse/lavash/settings.toml
  - repos/bakehouse/stollen/settings.toml
  - repos/bakehouse/challah/settings.toml
  - repos/bakehouse/challah/src/challah/app.py
  - repos/bakehouse/challah/cloudformation.yaml
  - repos/night-jobs/pretzel/settings.toml
  - repos/night-jobs/ciabatta/settings.toml
  - repos/dispatch/injera/config/production.toml
  - repos/dispatch/injera/config/staging.toml
  - repos/dispatch/injera/src/main.rs
  - repos/dispatch/farinata/config/production.toml
  - repos/dispatch/farinata/config/staging.toml
  - repos/shopfront/config/services.yaml
  - repos/shopfront/docker/nginx.conf
  - repos/shopfront/manifest.production.yml
  - repos/groundworks/README.md
  - repos/groundworks/gateway/krakend.json
---

# Configuration

Settings are files in each service's repository. A change takes effect with the next deployment, so follow [releases](releases.md).

## Where the settings are

| Services | File | How environments are separated |
|---|---|---|
| bannock, panettone | `src/main/resources/application.properties` | `%production.` and `%staging.` prefixes |
| focaccia, lavash, stollen, challah, pretzel, ciabatta | `settings.toml` | `[default]` for both, then `[production]` and `[staging]` |
| injera, farinata | `config/production.toml`, `config/staging.toml` | one complete file each |
| chapati | `config/services.yaml` | `when@prod` and `when@staging` |

ciabatta has no `[staging]` section because it has no staging. For injera and farinata nothing is shared between the two files, so a value for both environments must be changed twice.

The services at Amazon receive their environment in the variable `STAGE`, set in `cloudformation.yaml`. chapati uses `APP_ENV`, set in its manifests to `prod` or `staging`.

## What each setting is called

| Service | Time limit | Largest body | Retries |
|---|---|---|---|
| bannock | `bannock.order-save-timeout` | `quarkus.http.limits.max-body-size` | `bannock.max-retries` |
| panettone | `panettone.statement-run-timeout` | `quarkus.http.limits.max-body-size` | `panettone.max-retries` |
| focaccia | `bake-plan-timeout` | `max-body-bytes` | none |
| lavash | `recipe-read-timeout` | `max-body-bytes` | none |
| stollen | `stock-count-timeout` | `max-body-bytes` | `max-retries` |
| challah | `label-print-timeout` | `max-body-bytes` | `max-retries` |
| pretzel | `oven-round-timeout` | none | `max-retries` |
| ciabatta | `forecast-run-timeout` | none | none |
| injera | `round-plan-timeout` | `body-limit` | `max-retries` |
| farinata | `crate-scan-timeout` | `body-limit` | none |
| chapati | `page-part-timeout` | `client_max_body_size` in `docker/nginx.conf` | `max-retries` |

Current values are in [limits and timeouts](limits-and-timeouts.md).

**Mind the units.** The Java and Rust services write the unit in the value (`1600ms`, `"28s"`, `"4 MiB"`). The Python services and chapati use a bare number of seconds, and `max-body-bytes` is in bytes (1048576 is 1 MiB).

## Other settings

- **Ports** are in the settings file, and also in `cloudformation.yaml` for the services at Amazon. For chapati the port is in `docker/nginx.conf`.
- **Addresses of other services** are in the settings file of the caller: `quarkus.rest-client.<name>.url` for Java, a `services` section elsewhere. Check the [forbidden calls](service-dependencies.md) before you add one.
- **Log level** is info in production and debug in staging for the Java and Python services.
- **Copies and memory** are in `cloudformation.yaml` (`Tasks`, `Memory`), and in the two manifests for chapati (`instances`, `memory`).

## The gateway

All of it is `gateway/krakend.json` in `groundworks`. The rate limit is `client_max_rate`, repeated for every endpoint, so change it on all endpoints of a service. Run `krakend check -c gateway/krakend.json` before you commit. After the merge the gateway restarts one half at a time. Correct the list in the `groundworks` README as well.
