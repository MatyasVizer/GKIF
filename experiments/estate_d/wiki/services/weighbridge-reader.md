---
title: Weighbridge reader
origin: derived
derived_from:
  - repos/quay-systems/weighbridge-reader/README.md
  - repos/quay-systems/weighbridge-reader/src/main.rs
  - repos/quay-systems/ansible/group_vars/prod/weighbridge-reader.yml
  - repos/quay-systems/ansible/inventory/prod.ini
  - repos/quay-systems/ansible/roles/quay_program/tasks/main.yml
  - repos/quay-systems/docs/on-call.md
  - repos/handbook/operations/environments.md
  - repos/handbook/design-notes/07-weights-stay-on-the-quay.md
  - repos/handbook/registry/squads.toml
---
# Weighbridge reader

`weighbridge-reader` reads the scales that lorries drive over and passes the weights to the lane allocator. It is a background worker in the terminal cabins.

| | |
|---|---|
| Owner | Quayside, `#quayside` |
| Code | `quay-systems/weighbridge-reader` (Rust) |
| Version | 0.9.8 |
| Port | 15440, health check only (`GET /healthz`) |
| Production | 2 instances, 192 MiB each, in `cabin-north-1` and `cabin-north-2` |
| Staging | Not installed |

## Calling it

There is nothing to call. It has no API and no nginx in front, so no request or body limit applies.

## Timeouts

A scale has 35 s to settle, set by `SCALE_READ_TIMEOUT_SECONDS`. After that the log says `ERR_SCALE_READ_TIMEOUT` and names the scale.

## Dependencies

It calls only [lane-allocator](lane-allocator.md), with up to 6 retries and a growing pause, the most of any service. No service calls it.

It may not call [reservation-api](reservation-api.md). A weight is true only when measured; attached to a reservation it would be taken as a promise and used to plan the next crossing.

## When it is in trouble

1. **Weights never settle**: there is gravel under the plate. The terminal caretaker knows how to clear it.
2. **`ERR_SCALE_READ_TIMEOUT` without an obvious cause at the scale**: check lane-allocator before the reader.
3. **`ERR_SCALE_NOT_CALIBRATED`**: the scale's calibration is out of date. Restarting will not help; leave the program running.

## Good to know

- A lorry braking on the scale briefly weighs too much, so only a steady weight is passed on.
- Without a staging installation, new versions go straight to the canary step; see [releases](../releases.md).
