---
title: Releases
origin: derived
derived_from:
  - repos/notebook/src/doing/release.md
  - repos/notebook/src/lookup/running.md
  - repos/shopfront/README.md
  - repos/shopfront/composer.json
  - repos/shopfront/manifest.production.yml
  - repos/bakehouse/challah/pyproject.toml
  - repos/bakehouse/challah/cloudformation.yaml
  - repos/dispatch/injera/Cargo.toml
  - repos/orders-and-accounts/bannock/build.gradle.kts
  - repos/groundworks/README.md
---

# Releases

**Release in the morning only.** By noon the first orders for the next night arrive, and you want to see them come in.

## Steps

1. **Number it.** Put the same release number in the build file and in the deployment file (see below).
2. **Staging.** Deploy there and bake a night.
3. **Nantwich alone.** Deploy to that bakery only. The trial takes 40 hours, which covers two nights.
4. **Everywhere.** If the bakers in Nantwich are content, deploy to all others.
5. **Documents.** Correct the notebook and the README the same day, or it will not be done.

[ciabatta](services/ciabatta.md) has no staging. For step 2, compare its new forecast with the old one by hand.

## Where the number goes

| Services | Build file | Deployment file |
|---|---|---|
| bannock, panettone | `build.gradle.kts` | `cloudformation.yaml` |
| focaccia, lavash, stollen, challah, pretzel, ciabatta | `pyproject.toml` | `cloudformation.yaml` |
| injera, farinata | `Cargo.toml` | `cloudformation.yaml` |
| chapati | `composer.json` | `manifest.production.yml` and `manifest.staging.yml` |

In the deployment file the number is the tag of the image, for example `registry.wrenbury.example/challah:2.13.4`.

## Deploying

- **chapati:** `cf push -f manifest.staging.yml` for staging, `cf push -f manifest.production.yml` for production.
- **Services at Amazon:** described by `cloudformation.yaml`, with the parameter `Stage`. The repositories do not give the command, nor how to deploy to Nantwich alone. Ask the [owning squad](ownership-and-contacts.md).
- **The gateway** has its own way: check the file, merge, and it restarts one half at a time. See [configuration](configuration.md).

## What is running

| Service | Release |
|---|---|
| [bannock](services/bannock.md) | 9.4.1 |
| [panettone](services/panettone.md) | 6.8.2 |
| [focaccia](services/focaccia.md) | 3.6.3 |
| [lavash](services/lavash.md) | 12.1.6 |
| [stollen](services/stollen.md) | 4.7.2 |
| [challah](services/challah.md) | 2.13.4 |
| [pretzel](services/pretzel.md) | 0.33.5 |
| [ciabatta](services/ciabatta.md) | 1.22.7 |
| [injera](services/injera.md) | 5.5.4 |
| [farinata](services/farinata.md) | 7.3.3 |
| [chapati](services/chapati.md) | 18.2.1 |
