---
title: Lane allocator
origin: derived
derived_from:
  - repos/quay-systems/lane-allocator/README.md
  - repos/quay-systems/lane-allocator/swagger.json
  - repos/quay-systems/lane-allocator/src/main.rs
  - repos/quay-systems/ansible/group_vars/prod/lane-allocator.yml
  - repos/quay-systems/ansible/group_vars/stage/lane-allocator.yml
  - repos/quay-systems/ansible/inventory/prod.ini
  - repos/quay-systems/ansible/roles/quay_program/tasks/main.yml
  - repos/quay-systems/nginx/lane-allocator.conf
  - repos/quay-systems/docs/on-call.md
  - repos/handbook/architecture/how-the-services-fit.md
  - repos/handbook/design-notes/07-weights-stay-on-the-quay.md
  - repos/handbook/registry/squads.toml
---
# Lane allocator

`lane-allocator` assigns each vehicle to a lane, so that the car deck fills evenly and the vehicles leaving first are at the front.

| | |
|---|---|
| Owner | Quayside, `#quayside` |
| Code | `quay-systems/lane-allocator` (Rust) |
| Version | 1.15.6 |
| Port | 15425 |
| Address | `lane-allocator.quay.tolvanes.example` (nginx on 443, program on 15425) |
| Production | 2 instances, 896 MiB each |

Ansible starts instances in the first cabins of the inventory, which puts these two in `cabin-north-1` and `cabin-north-2`.

## Calling it

| Request | Purpose | Success |
|---|---|---|
| `POST /v2/lane-assignments` | Add a lane assignment | 201 |
| `GET /v2/lane-assignments/{vehicleId}` | Show a lane assignment | 200 |

Its API description is `swagger.json` beside the code.

## Limits and timeouts

- 320 requests per minute per client address, with a burst of 20.
- Bodies up to 6 MiB. Weights arrive in one parcel per ship, and this holds a full deck with room to spare.
- Time limit: 25 s in production, 60 s in staging, set by `LANE_PLAN_TIMEOUT_SECONDS`. Expiry gives 503 with `ERR_LANE_PLAN_TIMEOUT`.

## Dependencies

It calls [timetable-api](timetable-api.md), with up to 2 retries and a growing pause. [checkin-api](checkin-api.md) and [weighbridge-reader](weighbridge-reader.md) call it; [booking-site](booking-site.md) may not.

## When it is in trouble

1. **`ERR_LANE_PLAN_TIMEOUT`**: check timetable-api first.
2. **A lane stays empty**: someone closed it on the cabin panel and forgot. It can only be reopened on that panel, not from the software.
3. **`ERR_LANE_VEHICLE_TOO_TALL`**: the vehicle does not fit under that deck. A valid answer, so no restart.

## Good to know

Motorcycles are not counted. They go in the corners, where the deck hands decide.
