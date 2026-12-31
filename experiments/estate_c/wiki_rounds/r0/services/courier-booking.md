---
title: Courier booking
origin: derived
derived_from:
  - repos/back-office/packages/courier-booking/README.md
  - repos/back-office/packages/courier-booking/catalog-info.yaml
  - repos/back-office/packages/courier-booking/openapi.yaml
  - repos/back-office/packages/courier-booking/src/main.ts
  - repos/back-office/infra/production/courier-booking.tf
  - repos/back-office/infra/staging/courier-booking.tf
  - repos/practice-web/config/production.env
  - repos/engineering-docs/runbooks/courier-booking.md
  - repos/engineering-docs/docs/service-map.md
---

# Courier booking

`courier-booking` arranges the van that collects cool boxes from the practices, driven by our own people or by a carrier.

| | |
|---|---|
| Owner | Site Logistics (`site-logistics`) |
| Code | `back-office`, folder `packages/courier-booking` (TypeScript) |
| Port | 7726 |
| Version | 2026.9.4 |
| Runs on | Amazon ECS, 2 tasks in production, 1 in staging |

## Calling it

| Call | Effect |
|---|---|
| `POST /v3/pickups` | Book a pickup (201) |
| `GET /v3/pickups/{pickupId}` | Read a pickup (200) |
| `DELETE /v3/pickups/{pickupId}` | Cancel a pickup (204) |

A call that runs out of time returns 504 with the code `PICKUP_CONFIRM_TIMED_OUT`. The address is `http://courier-booking.ecs.quillhaven.internal:7726`.

## Limits

| Limit | Value |
|---|---|
| Request timeout | 28 s in production, 80 s in staging (`PICKUP_CONFIRM_TIMEOUT_MS`) |
| Rate limit | 150 requests per minute per client, the lowest on the platform |
| Request body | 2 MiB |
| Memory per task | 416 MiB |
| Retries on outgoing calls | 6, then the error is logged |

## Dependencies

It calls [sample-registration](sample-registration.md). It is called by [practice-portal](practice-portal.md). [review-queue](review-queue.md) must not call it.

## When it is in trouble

- **`PICKUP_CONFIRM_TIMED_OUT`**: a carrier did not confirm in time; the log line names the pickup and the carrier. Check sample-registration as well, and do not raise the limit during the incident.
- **`PICKUP_OUTSIDE_AREA`**: the address is outside the depot's area. A restart does not help.
- **A carrier rejects everything**: our contract number has changed. The new one hangs on the wall in the depot.

If that does not help, call Site Logistics.

## Good to know

Carriers close their books in the early afternoon. A later booking is collected the next morning, and the box then needs fresh ice.
