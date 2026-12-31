---
title: Configuration
origin: derived
derived_from:
  - repos/sailing-platform/timetable-api/deploy/overlays/prod/kustomization.yaml
  - repos/sailing-platform/timetable-api/deploy/overlays/stage/kustomization.yaml
  - repos/sailing-platform/timetable-api/src/main/kotlin/Main.kt
  - repos/sailing-platform/berth-planner/deploy/overlays/prod/kustomization.yaml
  - repos/sailing-platform/berth-planner/deploy/overlays/stage/kustomization.yaml
  - repos/sailing-platform/position-listener/deploy/overlays/prod/kustomization.yaml
  - repos/booking/reservation-api/deploy/overlays/prod/kustomization.yaml
  - repos/booking/reservation-api/deploy/overlays/stage/kustomization.yaml
  - repos/booking/reservation-api/deploy/base/app.yaml
  - repos/booking/reservation-api/deploy/base/edge.yaml
  - repos/booking/fare-api/deploy/overlays/prod/kustomization.yaml
  - repos/booking/fare-api/deploy/overlays/stage/kustomization.yaml
  - repos/booking-site/deploy/overlays/prod/kustomization.yaml
  - repos/booking-site/deploy/overlays/stage/kustomization.yaml
  - repos/shoreside/crew-roster/deploy/overlays/prod/kustomization.yaml
  - repos/shoreside/crew-roster/deploy/overlays/stage/kustomization.yaml
  - repos/shoreside/notice-sender/deploy/overlays/prod/kustomization.yaml
  - repos/shoreside/notice-sender/deploy/overlays/stage/kustomization.yaml
  - repos/quay-systems/README.md
  - repos/quay-systems/ansible/group_vars/prod/checkin-api.yml
  - repos/quay-systems/ansible/group_vars/prod/lane-allocator.yml
  - repos/quay-systems/ansible/group_vars/prod/weighbridge-reader.yml
  - repos/quay-systems/ansible/group_vars/stage/checkin-api.yml
  - repos/quay-systems/ansible/group_vars/stage/lane-allocator.yml
  - repos/quay-systems/ansible/inventory/prod.ini
  - repos/quay-systems/ansible/inventory/stage.ini
  - repos/quay-systems/ansible/roles/quay_program/tasks/main.yml
  - repos/quay-systems/ansible/roles/quay_program/templates/program.service.j2
  - repos/quay-systems/checkin-api/src/main.rs
  - repos/quay-systems/nginx/checkin-api.conf
---
# Configuration

Every service is configured through environment variables. Where you set them depends on where the service runs.

## Where to change what

| To change | Ashore (Kubernetes, Kustomize) | At the quay (Ansible) |
|---|---|---|
| Time limit, retries, addresses, log level | `<service>/deploy/overlays/<env>/kustomization.yaml`, under `configMapGenerator` | `ansible/group_vars/<env>/<service>.yml`, under `environment` |
| Number of copies | Same file, `replicas` | Same file, `instances` |
| Released version | Same file, `newTag` | Same file, `version` |
| Memory limit | `<service>/deploy/base/app.yaml` | Same file, `memory_max` |
| Request and body limits | `<service>/deploy/base/edge.yaml` | `nginx/<service>.conf` |

`<env>` is `prod` or `stage`. Values in `deploy/base/` and `nginx/` are shared by both environments, so a change there affects both.

## Time limit settings

| Service | Setting | Production | Staging |
|---|---|---|---|
| [timetable-api](services/timetable-api.md) | `SAILING_LOOKUP_TIMEOUT_SECONDS` | 3 | 9 |
| [berth-planner](services/berth-planner.md) | `BERTH_PLAN_TIMEOUT_SECONDS` | 40 | 100 |
| [position-listener](services/position-listener.md) | `POSITION_FEED_TIMEOUT_SECONDS` | 90 | not installed |
| [reservation-api](services/reservation-api.md) | `RESERVATION_HOLD_TIMEOUT_SECONDS` | 12 | 30 |
| [fare-api](services/fare-api.md) | `FARE_QUOTE_TIMEOUT_MS` | 800 | 2200 |
| [booking-site](services/booking-site.md) | `SITE_BACKEND_TIMEOUT_SECONDS` | 9 | 20 |
| [checkin-api](services/checkin-api.md) | `GATE_SCAN_TIMEOUT_SECONDS` | 6 | 16 |
| [lane-allocator](services/lane-allocator.md) | `LANE_PLAN_TIMEOUT_SECONDS` | 25 | 60 |
| [weighbridge-reader](services/weighbridge-reader.md) | `SCALE_READ_TIMEOUT_SECONDS` | 35 | not installed |
| [crew-roster](services/crew-roster.md) | `ROSTER_CHECK_TIMEOUT_SECONDS` | 20 | 55 |
| [notice-sender](services/notice-sender.md) | `NOTICE_DELIVERY_TIMEOUT_SECONDS` | 10 | 24 |

Mind the unit: `fare-api` counts in milliseconds, all the others in seconds.

## Settings shared by many services

- **`HTTP_RETRIES`**: attempts after a failed call. Set for every service except `berth-planner` and `fare-api`, which call nobody, and the same in both environments. Values are in [limits and timeouts](limits-and-timeouts.md).
- **`LOG_LEVEL`**: `warn` in production, `debug` in staging.
- **`<SERVICE>_BASE`**: the address of a service to call, such as `TIMETABLE_API_BASE` or `LANE_ALLOCATOR_BASE`.

The Kotlin and Rust programs do not start without their time limit, nor without `HTTP_RETRIES` where they use it.

## Addresses

Services in the cluster reach each other at `http://<service>.<namespace>:<port>`. Quay programs use `*.shore.tolvanes.example` for services ashore and `*.quay.tolvanes.example` for each other.

The `stage` files for the quay contain the same host names as the `prod` files. The repositories do not say how a staging cabin is kept away from production, so ask Quayside before testing calls from it.

## Quay programs

To apply the settings to staging, run this from `quay-systems`:

```sh
ansible-playbook -i ansible/inventory/stage.ini ansible/site.yml
```

A cabin runs at most one instance of each program, and instances start in the first cabins of the inventory. Production lists `cabin-north-1`, `cabin-north-2` and `cabin-south-1`, in that order, so a program with 2 instances does not run in the southern cabin. The playbook restarts the programs it installs.
