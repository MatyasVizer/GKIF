---
title: tambrel (intake service)
origin: derived
derived_from:
  - repos/telemetry/apps/tambrel/README.md
  - repos/telemetry/apps/tambrel/OPERATIONS.md
  - repos/telemetry/apps/tambrel/api/openapi.yaml
  - repos/telemetry/apps/tambrel/main.go
  - repos/telemetry/apps/tambrel/k8s/production/configmap.yaml
  - repos/telemetry/apps/tambrel/k8s/production/deployment.yaml
  - repos/telemetry/apps/tambrel/k8s/staging/configmap.yaml
  - repos/telemetry/apps/tambrel/k8s/staging/deployment.yaml
  - repos/platform/handbook/who-calls-whom.md
  - repos/platform/handbook/who-does-what.md
  - repos/platform/decisions/12-large-bodies-only-where-needed.md
---

# tambrel: intake service

tambrel is where meter readings enter the platform, sent by the meters themselves or by a street collector. It verifies the signature, records the arrival time and hands the reading to [ostwick](ostwick.md).

| | |
|---|---|
| Owner | crew-lantern |
| Port | 8110 |
| Release | 1.14.2 |
| Time limit (`INTAKE_REQUEST_DEADLINE`) | 30s production, 90s staging |
| Retries | none |
| Largest body | 10 MiB |
| Rate limit | 7200 requests a minute per sender (120 a second, counted over a minute) |
| Copies | 9 production, 1 staging |
| Memory limit | 640Mi per copy |

## Calling it

| Method and path | Purpose | Success |
|---|---|---|
| `POST /api/v1/meter-readings` | Submit a reading | 201 |
| `GET /api/v1/meter-readings/{reading_id}` | Fetch one | 200 |

A 503 means the time limit was exceeded (TAM-E17). The body limit is generous because a collector that has been offline for a week sends about that much at once.

## Dependencies

- Calls: [ostwick](ostwick.md).
- Called by: [dunmere](dunmere.md).
- **Must never call [mossop](mossop.md).** See [forbidden calls](../service-dependencies.md#forbidden-calls).

## When it is in trouble

| Sign | Meaning | Action |
|---|---|---|
| TAM-E17 | A reading was not stored in time; the line names the reading, the collector and the elapsed time | Find out what was slow before touching the limit. ostwick is the only service tambrel calls |
| TAM-E31 | A collector's signature does not match its key | Data problem; do not restart pods |
| TAM-E31 from one street | That collector's clock is off | Have the collector's clock corrected |
| TAM-E31 from everywhere | Our own certificate | Check the certificate |
| Steep load peak after a power cut | Collectors delivering what they saved up | Normal recovery |

Failed requests are not lost: tambrel does not retry, but a collector keeps its readings until they are accepted and comes back by itself.

See also: [on-call cheat sheet](../on-call-cheat-sheet.md), [limits and timeouts](../limits-and-timeouts.md).
