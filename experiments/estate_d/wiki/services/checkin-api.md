---
title: Check-in API
origin: derived
derived_from:
  - repos/quay-systems/checkin-api/README.md
  - repos/quay-systems/checkin-api/swagger.json
  - repos/quay-systems/checkin-api/src/main.rs
  - repos/quay-systems/ansible/group_vars/prod/checkin-api.yml
  - repos/quay-systems/ansible/group_vars/stage/checkin-api.yml
  - repos/quay-systems/nginx/checkin-api.conf
  - repos/quay-systems/docs/on-call.md
  - repos/handbook/architecture/how-the-services-fit.md
  - repos/handbook/design-notes/03-one-place-asks-for-prices.md
  - repos/handbook/design-notes/12-rosters-are-private.md
  - repos/handbook/registry/squads.toml
---
# Check-in API

`checkin-api` opens the gate for people and cars with a reservation and prints their boarding passes. It runs in the terminal cabins, not in the cluster.

| | |
|---|---|
| Owner | Quayside, `#quayside` |
| Code | `quay-systems/checkin-api` (Rust) |
| Version | 2.20.1 |
| Port | 15410 |
| Address | `checkin-api.quay.tolvanes.example` (nginx on 443, program on 15410) |
| Production | 3 instances, one per cabin, 352 MiB each |

## Calling it

| Request | Purpose | Success |
|---|---|---|
| `POST /v5/boarding-passes` | Add a boarding pass | 201 |
| `GET /v5/boarding-passes/{passNo}` | Show a boarding pass | 200 |

Its API description is `swagger.json` beside the code, not in `api-contracts`.

## Limits and timeouts

- 900 requests per minute per client address, with a burst of 20.
- Bodies up to 2 MiB.
- Time limit: 6 s in production, 16 s in staging, set by `GATE_SCAN_TIMEOUT_SECONDS`. Expiry gives 503 with `ERR_GATE_SCAN_TIMEOUT`.

## Dependencies

It calls [reservation-api](reservation-api.md) and [lane-allocator](lane-allocator.md), with up to 5 retries and a growing pause. No service calls it.

Two calls are forbidden:

- [fare-api](fare-api.md), because the price is fixed at reservation and the gate reads it there;
- [crew-roster](crew-roster.md), because anyone can walk into a cabin and rosters contain private data. The gate shows the ship's name instead.

## When it is in trouble

1. **All gates refuse everybody**: hand out the printed lists first, then investigate.
2. **One gate refuses everybody**: clean its reader. If that fails, swap it for the spare in the cabin.
3. **`ERR_GATE_SCAN_TIMEOUT`**: check reservation-api and lane-allocator before this service.
4. **`ERR_GATE_TICKET_USED`**: the ticket has already been scanned. A valid answer, so no restart.

## Good to know

Gates keep working without a network, using a list printed every hour. Anyone admitted that way is entered into the system afterwards.
