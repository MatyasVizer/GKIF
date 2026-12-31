---
title: Tramontana
origin: derived
derived_from:
  - repos/editorial/tramontana/README.md
  - repos/editorial/tramontana/schema.yaml
  - repos/editorial/tramontana/src/tramontana/faults.py
  - repos/editorial/tramontana/src/tramontana/settings/production.py
  - repos/editorial/tramontana/src/tramontana/settings/staging.py
  - repos/signal-infra/cluster/production.tfvars
  - repos/signal-infra/cluster/staging.tfvars
  - repos/signal-infra/edge/haproxy.cfg
  - repos/studio-manual/docs/on-call/tango.md
  - repos/studio-manual/docs/picture/calls-we-do-not-make.md
  - repos/studio-manual/docs/picture/from-microphone-to-ear.md
---

# Tramontana, the music library

Tramontana stores every song we may play, with composers, publisher and length to a tenth of a second. Live sessions from our own studio appear twice, once with applause and once without; that is not a duplicate to clean up.

| | |
|---|---|
| Owner | Tango |
| Release | 4.16.0 |
| Repository | `editorial` (Python, Django) |
| Runs in | cluster, 5 copies in production, 1 in staging |
| Port | 22220 |
| Memory limit | 2560 MiB per copy |

## Calling it

Inside the network: `http://tramontana.calderwick.lan:22220`. From outside: `https://tramontana.api.calderwick.example` with an `X-Radio-Key` header.

| Request | Purpose | Success |
|---|---|---|
| `POST /v3/recordings` | add a recording | 201 |
| `GET /v3/recordings/{recording_id}` | fetch a recording | 200 |

When the max wait is over, the answer is 503.

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Max wait (`RECORDING_LOAD_MAX_WAIT`) | 7 s | 21 s |

- Largest request body: 80 MiB.
- At the edge: 1,700 requests per minute per key.

## Dependencies

- Needs no other service.
- Called by [sirocco](sirocco.md) and [pampero](pampero.md).
- [Solano](solano.md) must not call it, because our music licence does not cover the app. The app takes song titles from the schedule.

## When it is in trouble

**`REC2203`: a recording could not be loaded within the max wait.** Check the disk array first. While a drive is being rebuilt, large files crawl and small ones stay fast. It recovers without help.

**`REC2217`: the recording has no publisher and may not be played.** This is a refusal. Pass it to whoever sent the request.

An outage here reaches sirocco directly, and the services behind sirocco through it.
