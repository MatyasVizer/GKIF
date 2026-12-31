---
title: Ostro
origin: derived
derived_from:
  - repos/editorial/ostro/README.md
  - repos/editorial/ostro/schema.yaml
  - repos/editorial/ostro/src/ostro/faults.py
  - repos/editorial/ostro/src/ostro/settings/base.py
  - repos/editorial/ostro/src/ostro/settings/production.py
  - repos/editorial/ostro/src/ostro/settings/staging.py
  - repos/signal-infra/cluster/production.tfvars
  - repos/signal-infra/cluster/staging.tfvars
  - repos/signal-infra/edge/haproxy.cfg
  - repos/studio-manual/docs/on-call/romeo.md
  - repos/studio-manual/docs/picture/from-microphone-to-ear.md
---

# Ostro, the podcast press

Ostro cuts broadcasts into podcast episodes and sends them to the podcast directories. It removes music before publishing, because our licence covers broadcasts only. Odd pauses in a podcast about music are therefore expected.

| | |
|---|---|
| Owner | Romeo |
| Release | 3.2.8 |
| Repository | `editorial` (Python, Django) |
| Runs in | cluster, 2 copies in production, 1 in staging |
| Port | 22230 |
| Memory limit | 1536 MiB per copy |

## Calling it

Inside the network: `http://ostro.calderwick.lan:22230`. From outside: `https://ostro.api.calderwick.example` with an `X-Radio-Key` header.

| Request | Purpose | Success |
|---|---|---|
| `POST /v2/episodes` | add an episode | 201 |
| `GET /v2/episodes/{episode_id}` | fetch an episode | 200 |

When the max wait is over, the answer is 503.

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Max wait (`EPISODE_PUBLISH_MAX_WAIT`) | 240 s | 600 s |

- Retries after a failed call: 3.
- Largest request body: 250 MiB, the largest of all services.
- At the edge: 480 requests per minute per key.

## Dependencies

- Calls [bora](bora.md) and [sirocco](sirocco.md).
- Called by [harmattan](harmattan.md) and [solano](solano.md).

## When it is in trouble

**`EPI2309`: an episode was not published within the max wait.** Find the slow directory and take it off the list for the day. The episode still goes out everywhere else, and the missing directory fetches it by itself later.

**`EPI2322`: the episode still has music in it at a given position.** This is a refusal. Pass it to whoever sent the request.
