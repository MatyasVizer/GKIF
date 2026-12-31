---
title: Workshop queue
origin: derived
derived_from:
  - repos/depot-ops/apps/workshop_queue/README.md
  - repos/depot-ops/apps/workshop_queue/openapi.yaml
  - repos/depot-ops/apps/workshop_queue/workshop-queue.nomad.hcl
  - repos/depot-ops/apps/workshop_queue/lib/workshop_queue.ex
  - repos/depot-ops/apps/workshop_queue/service.datadog.yaml
  - repos/depot-ops/config/production.exs
  - repos/depot-ops/config/staging.exs
  - repos/api-gateway/kong/kong.yml
  - repos/tech-guide/how-to/alerts/job-booking-timed-out.md
  - repos/tech-guide/choices/2025-03-only-the-hire-desk-touches-deposits.md
  - repos/tech-guide/explanation/the-path-of-a-hire.md
---

# Workshop queue

`workshop-queue` orders repair jobs by urgency and tells the fitters which machine to work on next.

| | |
|:--|:--|
| Owner | Depot Engineering (`depot-eng`, depot-eng@wraxholme.example) |
| Code | `depot-ops/apps/workshop_queue`, Elixir |
| Version | 1.9.11 |
| Address | `http://workshop-queue.service.consul:4720` |
| Production size | 2 instances, 704 MiB each |

## Calling it

JSON only. No login is needed inside the depot network.

| Request | Purpose | Success |
|:--|:--|:--|
| `POST /v1/repair-jobs` | Create a repair job | 201 |
| `GET /v1/repair-jobs/{jobNo}` | Fetch a job | 200 |

Either can return 504 with problem type `job_booking_timed_out`.

Fitters attach photographs of the damage. Expect large requests, arriving in bursts at the end of a shift.

## Limits

- Time limit: 30 s in production, 75 s in staging (`job_booking_timeout`).
- Through the gateway: 340 requests per minute per client, bodies up to 18 MiB, the largest allowance of any service.
- Failed calls to other services are retried up to 4 times.

## Dependencies

It calls [machine-register](machine-register.md) and [yard-board](yard-board.md). It is called by [machine-pulse](machine-pulse.md), which orders repairs automatically.

It must never call [deposit-box](deposit-box.md). The workshop records damage, the depot speaks to the customer, and the contract decides what is withheld from the deposit.

## When it is in trouble

**`job_booking_timed_out`** means a job was not booked in time.

1. Check machine-register and yard-board.
2. Find out whether a fitter is uploading a video instead of a photograph. Book the job without it and put the video in the shared folder.
3. If it lasts more than about a quarter of the night, wake Depot Engineering.

Do not raise the time limit to silence the alert.

**`job_part_missing`** is not a fault. The job is waiting for a part.

See also the [on-call cheat sheet](../on-call-cheat-sheet.md).
