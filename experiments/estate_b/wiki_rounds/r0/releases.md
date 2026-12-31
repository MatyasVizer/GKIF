---
title: Releases
origin: derived
derived_from:
  - repos/platform/handbook/releases.md
  - repos/billing/.github/CODEOWNERS
  - repos/billing/README.md
  - repos/telemetry/apps/tambrel/k8s/production/deployment.yaml
  - repos/telemetry/apps/skerrow/k8s/production/deployment.yaml
  - repos/telemetry/apps/ostwick/k8s/production/deployment.yaml
  - repos/billing/deploy/prod/brackle.yaml
  - repos/billing/deploy/prod/corvane.yaml
  - repos/billing/deploy/prod/wendle.yaml
  - repos/fenwright/chart/production/workload.yaml
  - repos/dunmere/compose.yaml
  - repos/field-work/services/yarrick/manifests/production.yaml
  - repos/field-work/services/lathby/manifests/production.yaml
  - repos/field-work/services/mossop/manifests/production.yaml
  - repos/telemetry/apps/tambrel/api/openapi.yaml
  - repos/telemetry/apps/ostwick/api/openapi.yaml
  - repos/billing/brackle/openapi.json
  - repos/billing/corvane/openapi.json
  - repos/dunmere/openapi.yml
  - repos/field-work/services/yarrick/doc/api.yaml
  - repos/field-work/services/lathby/doc/api.yaml
  - repos/fenwright/openapi.json
  - repos/telemetry/apps/tambrel/README.md
  - repos/telemetry/apps/skerrow/README.md
  - repos/telemetry/apps/ostwick/README.md
  - repos/billing/brackle/README.md
  - repos/billing/corvane/README.md
  - repos/billing/wendle/README.md
  - repos/dunmere/README.md
  - repos/field-work/services/yarrick/README.md
  - repos/field-work/services/lathby/README.md
  - repos/field-work/services/mossop/README.md
  - repos/fenwright/README.md
  - repos/billing/brackle/pyproject.toml
  - repos/billing/corvane/pyproject.toml
  - repos/billing/wendle/pyproject.toml
  - repos/dunmere/package.json
  - repos/fenwright/package.json
---

# Releases

## When you may release

Anyone may release, on any working day, **before 15:00**.

The exception is the freeze: **no releases of any program for 5 days before an invoice run**. Runs take place four times a year ([corvane](services/corvane.md)). The freeze covers everything because it has been surprising in the past which programs a run depends on.

## Checklist

1. No invoice run in the next 5 days, a working day, before 15:00.
2. Change the version in all three places:
   - the package or image,
   - the API description,
   - the README.
3. The reviewer checks all three. In `billing`, two reviewers are required.

For the `billing` services the version also appears in the table in `billing/README.md`, and that is the only README that carries it. In the Kubernetes manifests it appears twice: in the image tag and in the `app.kubernetes.io/version` label. skerrow, wendle and mossop have no API description to update.

## Current releases

| Service | Release | Package file | API description |
|---|---|---|---|
| [tambrel](services/tambrel.md) | 1.14.2 | image only | `api/openapi.yaml` |
| [skerrow](services/skerrow.md) | 0.23.0 | image only | none |
| [ostwick](services/ostwick.md) | 3.5.1 | image only | `api/openapi.yaml` |
| [brackle](services/brackle.md) | 2.0.8 | `pyproject.toml` | `openapi.json` |
| [corvane](services/corvane.md) | 4.11.0 | `pyproject.toml` | `openapi.json` |
| [wendle](services/wendle.md) | 1.1.7 | `pyproject.toml` | none |
| [dunmere](services/dunmere.md) | 6.8.4 | `package.json` | `openapi.yml` |
| [yarrick](services/yarrick.md) | 2.9.3 | image only | `doc/api.yaml` |
| [lathby](services/lathby.md) | 5.2.6 | image only | `doc/api.yaml` |
| [mossop](services/mossop.md) | 0.9.12 | image only | none |
| [fenwright](services/fenwright.md) | 3.0.5 | `package.json` | `openapi.json` |

These are the versions in the repositories when this page was written; the deployment files are the place to check. The files are listed in [configuration](configuration.md#where-the-files-are).

skerrow and wendle have no staging environment, so a release of either goes to production without a trial there.
