---
title: Machine register
origin: derived
derived_from:
  - repos/hire-core/services/machine-register/README.md
  - repos/hire-core/services/machine-register/openapi.yaml
  - repos/hire-core/services/machine-register/config/production.yml
  - repos/hire-core/services/machine-register/config/staging.yml
  - repos/hire-core/services/machine-register/machine-register.nomad.hcl
  - repos/hire-core/services/machine-register/lib/app.rb
  - repos/hire-core/services/machine-register/service.datadog.yaml
  - repos/api-gateway/kong/kong.yml
  - repos/tech-guide/how-to/alerts/register-lookup-timed-out.md
  - repos/tech-guide/after-action/2026-02-16-the-monday-without-contracts.md
  - repos/tech-guide/choices/2025-06-the-public-pages-do-not-see-the-fleet.md
  - repos/tech-guide/explanation/the-path-of-a-hire.md
---

# Machine register

`machine-register` is the record of every machine the company has bought: papers, inspections and current state. Sold machines are kept on purpose, because buyers still ask about them years later.

| | |
|:--|:--|
| Owner | Fleet Engineering (`fleet-eng`, fleet-eng@wraxholme.example) |
| Code | `hire-core/services/machine-register`, Ruby |
| Version | 3.7.0 |
| Address | `http://machine-register.service.consul:4620` |
| Production size | 4 instances, 2048 MiB each |

The code sits in the `hire-core` repository beside two Rental Engineering services, but the owner is Fleet Engineering.

## Calling it

| Request | Purpose | Success |
|:--|:--|:--|
| `POST /v1/machines` | Add a machine | 201 |
| `GET /v1/machines/{fleetNo}` | Fetch a machine by fleet number | 200 |

Either can return 504 with problem type `register_lookup_timed_out`.

## Limits

- Time limit: 5 s in production, 14 s in staging (`register_lookup_timeout_sec`).
- Through the gateway: 3800 requests per minute per client, bodies up to 12 MiB.

## Dependencies

It calls no other service. It is called by [hire-desk](hire-desk.md), [yard-board](yard-board.md), [workshop-queue](workshop-queue.md) and [machine-pulse](machine-pulse.md).

[web-counter](web-counter.md) must never call it. The register holds purchase prices and known defects, which have no place near a public page.

## When it is in trouble

**`register_lookup_timed_out`** means a lookup ran out of time. No other service can be the cause.

1. Look for a report left open over the whole fleet. The database view `fleet_reports` shows who is running it, and closing it frees the other requests.
2. If it lasts more than about a quarter of the night, wake Fleet Engineering.

All four instances share one database, so one heavy query slows them all. That is what happened on [16 February 2026](../lessons-from-incidents.md). Run reports on a copy of the database, and do not raise the time limit to quieten the alert.

**`register_inspection_overdue`** is not a fault. The machine missed an inspection and the request was refused.

See also the [on-call cheat sheet](../on-call-cheat-sheet.md).
