---
title: Hire desk
origin: derived
derived_from:
  - repos/hire-core/services/hire-desk/README.md
  - repos/hire-core/services/hire-desk/openapi.yaml
  - repos/hire-core/services/hire-desk/config/production.yml
  - repos/hire-core/services/hire-desk/config/staging.yml
  - repos/hire-core/services/hire-desk/hire-desk.nomad.hcl
  - repos/hire-core/services/hire-desk/lib/app.rb
  - repos/hire-core/services/hire-desk/service.datadog.yaml
  - repos/api-gateway/kong/kong.yml
  - repos/tech-guide/how-to/alerts/contract-save-timed-out.md
  - repos/tech-guide/explanation/the-path-of-a-hire.md
  - repos/tech-guide/explanation/closed-doors.md
---

# Hire desk

`hire-desk` owns the hire contract. It creates one when a customer takes a machine and closes it when the machine is returned. Four other services read from it, so trouble here spreads quickly.

| | |
|:--|:--|
| Owner | Rental Engineering (`rental-eng`, rental-eng@wraxholme.example) |
| Code | `hire-core/services/hire-desk`, Ruby |
| Version | 10.4.2 |
| Address | `http://hire-desk.service.consul:4610` |
| Production size | 6 instances, 1280 MiB each |

## Calling it

| Request | Purpose | Success |
|:--|:--|:--|
| `POST /v2/hire-contracts` | Create a contract | 201 |
| `GET /v2/hire-contracts/{contractNo}` | Fetch a contract | 200 |
| `POST /v2/hire-contracts/{contractNo}/off-hire` | End the hire | 202 |

Ending a hire is a `POST` to `off-hire`, not a `DELETE`. Any of these can return 504 with problem type `contract_save_timed_out`.

A contract with no end date is valid: the hire runs until the customer asks for the machine to be collected. Do not treat a missing end date as bad data.

## Limits

- Time limit: 15 s in production, 40 s in staging (`contract_save_timeout_sec`).
- Through the gateway: 1600 requests per minute per client, bodies up to 7 MiB.
- Failed calls to other services are retried up to 3 times.

## Dependencies

It calls [price-list](price-list.md), [machine-register](machine-register.md) and [deposit-box](deposit-box.md).

It is called by [haulage-planner](haulage-planner.md), [invoice-press](invoice-press.md), [credit-watch](credit-watch.md) and [web-counter](web-counter.md). [machine-pulse](machine-pulse.md) must never call it; see [service dependencies](../service-dependencies.md).

## When it is in trouble

**`contract_save_timed_out`** means a contract was not saved in time.

1. Check price-list, machine-register and deposit-box. If one of them is slow, hire-desk shows the same symptom.
2. Ask the depots whether someone is entering a contract for a large site. These run to hundreds of lines; splitting the contract by building phase brings immediate relief.
3. If it lasts more than about a quarter of the night, wake Rental Engineering.

Do not raise the time limit to silence the alert.

**`contract_machine_on_hire`** is not a fault. The machine is already out on another contract, so the request was refused.

See also the [on-call cheat sheet](../on-call-cheat-sheet.md) and [the incident of February 2026](../lessons-from-incidents.md).
