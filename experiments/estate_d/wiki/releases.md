---
title: Releases
origin: derived
derived_from:
  - repos/handbook/operations/releasing.md
  - repos/handbook/operations/environments.md
  - repos/handbook/architecture/how-the-services-fit.md
  - repos/api-contracts/README.md
  - repos/booking/README.md
  - repos/booking/reservation-api/build.gradle.kts
  - repos/booking/reservation-api/deploy/overlays/prod/kustomization.yaml
  - repos/booking-site/composer.json
  - repos/quay-systems/checkin-api/Cargo.toml
  - repos/quay-systems/checkin-api/swagger.json
  - repos/quay-systems/ansible/group_vars/prod/checkin-api.yml
  - repos/quay-systems/ansible/group_vars/prod/lane-allocator.yml
  - repos/quay-systems/ansible/group_vars/prod/weighbridge-reader.yml
  - repos/quay-systems/ansible/inventory/prod.ini
  - repos/quay-systems/ansible/roles/quay_program/tasks/main.yml
---
# Releases

**No releases on Fridays from June to August.** That is when the islanders travel home.

## The steps

1. **Raise the version** in the build file, the contract and the documents, in a single merge request.
2. **Try it in staging.** [position-listener](services/position-listener.md) and [weighbridge-reader](services/weighbridge-reader.md) are not installed there and skip this step.
3. **Canary for 6 hours**, at the southern terminal or with a tenth of the visitors. Six hours covers one full round of ships.
4. **Release to everybody.**

Staging has longer time limits, so a pass there says nothing about speed. The canary is your first real evidence.

## Where the version appears

| | Ashore | At the quay |
|---|---|---|
| Build file | `build.gradle.kts`, or `composer.json` for the website | `Cargo.toml` |
| Contract | `api-contracts/openapi/<service>.yaml` | `swagger.json` beside the code |
| Deployment | `newTag` in each overlay's `kustomization.yaml` | `version` in each `group_vars/<env>/` file |
| Documents | READMEs and the handbook's service table | Same |

If the API changes ashore, change the contract before the program. The contracts are in a repository of their own.

## Current versions

| Service | Version |
|---|---|
| timetable-api | 3.12.0 |
| berth-planner | 1.7.4 |
| position-listener | 0.31.2 |
| reservation-api | 8.2.1 |
| fare-api | 5.1.3 |
| booking-site | 14.3.0 |
| checkin-api | 2.20.1 |
| lane-allocator | 1.15.6 |
| weighbridge-reader | 0.9.8 |
| crew-roster | 6.4.2 |
| notice-sender | 3.6.5 |

These were correct when this page was written. The deployment files are authoritative.

## Canary at the quay

Only `checkin-api` runs in the southern cabin. `lane-allocator` and `weighbridge-reader` have 2 instances each, and Ansible starts those in the two northern cabins. The handbook does not say how to run a southern canary for them, so agree on it with Quayside first.

The settings themselves are described in [configuration](configuration.md).
