---
title: Limits and timeouts
origin: derived
derived_from:
  - repos/platform/handbook/patience.md
  - repos/platform/decisions/03-valve-orders-are-sent-once.md
  - repos/platform/decisions/09-the-portal-stays-out-of-the-archive.md
  - repos/platform/decisions/12-large-bodies-only-where-needed.md
  - repos/platform/handbook/who-calls-whom.md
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
  - repos/telemetry/apps/tambrel/k8s/production/deployment.yaml
  - repos/telemetry/apps/skerrow/k8s/production/deployment.yaml
  - repos/telemetry/apps/ostwick/k8s/production/deployment.yaml
  - repos/billing/deploy/prod/brackle.yaml
  - repos/billing/deploy/prod/corvane.yaml
  - repos/billing/deploy/prod/wendle.yaml
  - repos/fenwright/chart/production/workload.yaml
  - repos/telemetry/apps/tambrel/k8s/staging/deployment.yaml
  - repos/telemetry/apps/ostwick/k8s/staging/deployment.yaml
  - repos/billing/deploy/staging/brackle.yaml
  - repos/billing/deploy/staging/corvane.yaml
  - repos/fenwright/chart/staging/workload.yaml
  - repos/telemetry/apps/tambrel/k8s/staging/configmap.yaml
  - repos/telemetry/apps/ostwick/k8s/staging/configmap.yaml
  - repos/billing/deploy/staging/brackle-settings.yaml
  - repos/billing/deploy/staging/corvane-settings.yaml
  - repos/dunmere/compose.staging.yaml
  - repos/field-work/services/yarrick/manifests/staging.yaml
  - repos/field-work/services/lathby/manifests/staging.yaml
  - repos/field-work/services/mossop/manifests/staging.yaml
  - repos/fenwright/chart/staging/settings.yaml
  - repos/telemetry/apps/tambrel/README.md
  - repos/telemetry/apps/ostwick/README.md
---

# Limits and timeouts

## Time limits and retries

| Service | Production | Staging | Retries after a failed call | Code when exceeded |
|---|---|---|---|---|
| [tambrel](services/tambrel.md) | 30s | 90s | none | TAM-E17 |
| [skerrow](services/skerrow.md) | 45s | not run there | up to 6 | SKR-E21 |
| [ostwick](services/ostwick.md) | 2s | 6s | not configured | OST-E09 |
| [brackle](services/brackle.md) | 750ms | 2000ms | up to 2 | BRK-E44 |
| [corvane](services/corvane.md) | 25s | 75s | up to 5 | CRV-E60 |
| [wendle](services/wendle.md) | 90s | not run there | none | WEN-E73 |
| [dunmere](services/dunmere.md) | 10s | 28s | up to 2 | DUN-E05 |
| [yarrick](services/yarrick.md) | 18s | 55s | up to 3 | YAR-E81 |
| [lathby](services/lathby.md) | 60s | **20s** | none | LAT-E92 |
| [mossop](services/mossop.md) | 5s | 12s | up to 8 | MOS-E26 |
| [fenwright](services/fenwright.md) | 35s | 120s | up to 4 | FEN-E33 |

Staging limits are mostly longer because everything there shares two machines. lathby is the exception: staging valves are simulated and answer at once.

Two values are deliberate and should not be tuned casually:

- **ostwick's 2s** makes a greedy query hurt only its sender (decision 9).
- **lathby's missing retries** stop a valve from being moved twice (decision 3).

## Body size and rate limits

These are the same in production and staging.

| Service | Largest body | Requests per minute |
|---|---|---|
| tambrel | 10 MiB | 7200 per sender (120 a second) |
| skerrow | not set | not set |
| ostwick | 16 MiB | 9000 per sender (150 a second) |
| brackle | 1 MiB | 2700 |
| corvane | 4 MiB | not set |
| wendle | not set | not set |
| dunmere | 3 MiB | 1100 |
| yarrick | 5 MiB | 480 |
| lathby | 2 MiB | not set |
| mossop | not set | not set |
| fenwright | 20 MiB | 240 |

For tambrel and ostwick the documents give a per-second figure but count over a full minute, so short bursts above it are possible.

Body limits are set per program, since accepting files costs memory (decision 12). fenwright needs 20 MiB for scanned pages, tambrel 10 MiB for a collector's offline week. Anyone else must justify more than a few MiB. The decision does not mention ostwick's 16 MiB; ask crew-lantern for the reason.

## Copies and memory

| Service | Copies in production | Copies in staging | Memory limit per copy |
|---|---|---|---|
| tambrel | 9 | 1 | 640Mi |
| skerrow | 3 | – | 1792Mi |
| ostwick | 4 | 1 | 4096Mi |
| brackle | 2 | 1 | 384Mi |
| corvane | 3 | 1 | 1408Mi |
| wendle | 2 | – | 704Mi |
| dunmere | 7 | 1 | 576Mi |
| yarrick | 2 | 1 | 1152Mi |
| lathby | 3 | 1 | 256Mi |
| mossop | 5 | 1 | 448Mi |
| fenwright | 2 | 1 | 2304Mi |

## Who gives up first

When a caller's limit is shorter than that of the service it calls, the caller can give up while the work is still going on. This comparison is worked out from the production limits above:

| Caller | Callee | Caller's limit | Callee's limit |
|---|---|---|---|
| mossop | fenwright | 5s | 35s |
| yarrick | fenwright | 18s | 35s |
| corvane | fenwright | 25s | 35s |
| dunmere | corvane | 10s | 25s |
| dunmere | tambrel | 10s | 30s |
| dunmere | yarrick | 10s | 18s |

In all other permitted calls the caller waits longer than the callee. The mossop case played a part in [the late alarms](lessons-from-incidents.md), although the review decided the limits themselves were not the problem.

The names of the settings are in [configuration](configuration.md).
