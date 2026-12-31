---
title: ostwick (reading archive)
origin: derived
derived_from:
  - repos/telemetry/apps/ostwick/README.md
  - repos/telemetry/apps/ostwick/OPERATIONS.md
  - repos/telemetry/apps/ostwick/api/openapi.yaml
  - repos/telemetry/apps/ostwick/main.go
  - repos/telemetry/apps/ostwick/k8s/production/configmap.yaml
  - repos/telemetry/apps/ostwick/k8s/production/deployment.yaml
  - repos/telemetry/apps/ostwick/k8s/staging/configmap.yaml
  - repos/telemetry/apps/ostwick/k8s/staging/deployment.yaml
  - repos/platform/handbook/who-calls-whom.md
  - repos/platform/handbook/who-does-what.md
  - repos/platform/decisions/09-the-portal-stays-out-of-the-archive.md
---

# ostwick: reading archive

ostwick holds every reading the cooperative has ever accepted. Questions about a single meter are fast; questions about all meters are slow.

| | |
|---|---|
| Owner | crew-lantern |
| Port | 8131 |
| Release | 3.5.1 |
| Time limit (`ARCHIVE_QUERY_DEADLINE`) | 2s production, 6s staging |
| Retries | none configured (it calls no other service) |
| Largest body | 16 MiB |
| Rate limit | 9000 requests a minute per sender (150 a second, counted over a minute) |
| Copies | 4 production, 1 staging |
| Memory limit | 4096Mi per copy |

## Calling it

| Method and path | Purpose | Success |
|---|---|---|
| `POST /api/v3/archive-entries` | Add an entry | 201 |
| `GET /api/v3/archive-entries/{entry_id}` | Fetch one | 200 |

A 503 means the time limit was exceeded (OST-E09).

Entries are never changed. A correction is a new entry pointing to the old one, and **you get both back unless you ask for the latest only**. Ask only for the period you need.

## Dependencies

- Calls: nobody.
- Called by: [tambrel](tambrel.md), [skerrow](skerrow.md), [corvane](corvane.md).
- **[dunmere](dunmere.md) must never call it.** The first portal read charts straight from the archive, and one busy evening stopped the archive together with the checks that find burst pipes (decision 9).

The 2s limit is deliberately short, so that a greedy query hurts only whoever sent it.

## When it is in trouble

| Sign | Meaning | Action |
|---|---|---|
| OST-E09 | A query for a meter was cancelled at the limit | Find what was slow before changing the limit |
| OST-E12 | An entry refers to an earlier entry that is missing | Data problem; leave the pods alone |
| Slow answers for one meter | Usually a caller asking for ten years when it needs one | The access log shows the period requested; talk to the caller |

See also: [on-call cheat sheet](../on-call-cheat-sheet.md), [limits and timeouts](../limits-and-timeouts.md).
