---
title: Configuration
origin: derived
derived_from:
  - repos/telemetry/apps/tambrel/k8s/production/configmap.yaml
  - repos/telemetry/apps/skerrow/k8s/production/configmap.yaml
  - repos/telemetry/apps/ostwick/k8s/production/configmap.yaml
  - repos/billing/deploy/prod/brackle-settings.yaml
  - repos/billing/deploy/prod/corvane-settings.yaml
  - repos/billing/deploy/prod/wendle-settings.yaml
  - repos/dunmere/compose.yaml
  - repos/field-work/services/yarrick/manifests/production.yaml
  - repos/field-work/services/lathby/manifests/production.yaml
  - repos/field-work/services/mossop/manifests/production.yaml
  - repos/fenwright/chart/production/settings.yaml
  - repos/telemetry/apps/tambrel/k8s/staging/configmap.yaml
  - repos/telemetry/apps/ostwick/k8s/staging/configmap.yaml
  - repos/billing/deploy/staging/brackle-settings.yaml
  - repos/billing/deploy/staging/corvane-settings.yaml
  - repos/dunmere/compose.staging.yaml
  - repos/field-work/services/yarrick/manifests/staging.yaml
  - repos/field-work/services/lathby/manifests/staging.yaml
  - repos/field-work/services/mossop/manifests/staging.yaml
  - repos/fenwright/chart/staging/settings.yaml
  - repos/telemetry/apps/tambrel/k8s/production/deployment.yaml
  - repos/telemetry/apps/skerrow/k8s/production/deployment.yaml
  - repos/telemetry/apps/ostwick/k8s/production/deployment.yaml
  - repos/billing/deploy/prod/brackle.yaml
  - repos/billing/deploy/prod/corvane.yaml
  - repos/billing/deploy/prod/wendle.yaml
  - repos/fenwright/chart/production/workload.yaml
  - repos/field-work/services/lathby/cmd/lathby/main.go
  - repos/telemetry/apps/tambrel/k8s/staging/deployment.yaml
  - repos/telemetry/apps/ostwick/k8s/staging/deployment.yaml
  - repos/billing/deploy/staging/brackle.yaml
  - repos/billing/deploy/staging/corvane.yaml
  - repos/fenwright/chart/staging/workload.yaml
  - repos/telemetry/apps/tambrel/main.go
  - repos/telemetry/apps/skerrow/main.go
  - repos/telemetry/apps/ostwick/main.go
  - repos/field-work/services/yarrick/cmd/yarrick/main.go
  - repos/field-work/services/mossop/cmd/mossop/main.go
  - repos/billing/README.md
---

# Configuration

Every service is configured through environment variables. Kubernetes services get them from a ConfigMap named `<service>-settings`; dunmere has them in its Compose file.

## Time limit settings

Each service has its own name for its time limit.

| Service | Setting | Production | Staging |
|---|---|---|---|
| [tambrel](services/tambrel.md) | `INTAKE_REQUEST_DEADLINE` | 30s | 90s |
| [skerrow](services/skerrow.md) | `CHECK_STEP_DEADLINE` | 45s | – |
| [ostwick](services/ostwick.md) | `ARCHIVE_QUERY_DEADLINE` | 2s | 6s |
| [brackle](services/brackle.md) | `TARIFF_LOOKUP_TIMEOUT` | 750ms | 2000ms |
| [corvane](services/corvane.md) | `INVOICE_RUN_DEADLINE` | 25s | 75s |
| [wendle](services/wendle.md) | `MATCH_BATCH_DEADLINE` | 90s | – |
| [dunmere](services/dunmere.md) | `PORTAL_UPSTREAM_DEADLINE` | 10s | 28s |
| [yarrick](services/yarrick.md) | `VISIT_PLAN_DEADLINE` | 18s | 55s |
| [lathby](services/lathby.md) | `VALVE_ACK_DEADLINE` | 60s | 20s |
| [mossop](services/mossop.md) | `ALARM_SEND_DEADLINE` | 5s | 12s |
| [fenwright](services/fenwright.md) | `LETTER_RENDER_DEADLINE` | 35s | 120s |

Always write the unit. The Go services parse the value as a duration and deliberately have no default.

## Shared settings

| Setting | Meaning | Notes |
|---|---|---|
| `RETRY_LIMIT` | How often a failed call is repeated | `0` for tambrel, wendle and lathby. Not set for ostwick |
| `MAX_BODY_SIZE` | Largest request body | Not set for skerrow, wendle and mossop |
| `RATE_LIMIT_PER_MINUTE` | Requests allowed per minute | Set for tambrel, ostwick, brackle, dunmere, yarrick and fenwright |
| `LOG_LEVEL` | Log detail | `warn` in production, `debug` in staging |
| `APP_ENV` | Environment name | dunmere only |

Values are in [limits and timeouts](limits-and-timeouts.md). Between production and staging, only the time limit, the log level, the number of copies, the namespace and dunmere's `APP_ENV` differ.

## Addresses of other services

A service knows its neighbours through `<NAME>_ADDR` settings:

| Service | Address settings |
|---|---|
| tambrel | `OSTWICK_ADDR` |
| skerrow | `OSTWICK_ADDR`, `MOSSOP_ADDR` |
| corvane | `BRACKLE_ADDR`, `OSTWICK_ADDR`, `FENWRIGHT_ADDR` |
| wendle | `CORVANE_ADDR` |
| dunmere | `CORVANE_ADDR`, `TAMBREL_ADDR`, `YARRICK_ADDR` |
| yarrick, mossop | `FENWRIGHT_ADDR` |
| lathby | `MOSSOP_ADDR` |

Inside the cluster an address looks like `http://ostwick.telemetry.svc.cluster.local:8131`. dunmere uses names such as `http://corvane.billing.internal:8242`.

Two things to know about these addresses:

- They are identical in the production and staging files.
- They use a namespace without a suffix (`telemetry`), while the manifests deploy to `telemetry-prod` and `telemetry-staging`. The repositories do not explain how the two are connected; check before relying on an address.

Do not add an address for a [forbidden call](service-dependencies.md#forbidden-calls). That needs a decision, not a setting.

## Where the files are

| Service | Production | Staging |
|---|---|---|
| tambrel, ostwick | `telemetry/apps/<service>/k8s/production/` | `.../k8s/staging/` |
| skerrow | `telemetry/apps/skerrow/k8s/production/` | none |
| brackle, corvane | `billing/deploy/prod/` | `billing/deploy/staging/` |
| wendle | `billing/deploy/prod/` | none |
| dunmere | `dunmere/compose.yaml` | `dunmere/compose.staging.yaml` |
| yarrick, lathby, mossop | `field-work/services/<service>/manifests/production.yaml` | `.../manifests/staging.yaml` |
| fenwright | `fenwright/chart/production/` | `fenwright/chart/staging/` |

Kubernetes namespaces are `telemetry-`, `billing-`, `field-work-` and `fenwright-`, each followed by `prod` or `staging`. Images are named `images.orlebeck.example/<repository>/<service>:<release>`. Every Kubernetes container requests 100m CPU and 128Mi memory; only memory has a limit.
