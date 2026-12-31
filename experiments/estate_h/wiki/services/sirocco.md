---
title: Sirocco
origin: derived
derived_from:
  - repos/editorial/sirocco/README.md
  - repos/editorial/sirocco/schema.yaml
  - repos/editorial/sirocco/src/sirocco/faults.py
  - repos/editorial/sirocco/src/sirocco/settings/base.py
  - repos/editorial/sirocco/src/sirocco/settings/production.py
  - repos/editorial/sirocco/src/sirocco/settings/staging.py
  - repos/signal-infra/cluster/production.tfvars
  - repos/signal-infra/cluster/staging.tfvars
  - repos/signal-infra/edge/haproxy.cfg
  - repos/studio-manual/docs/on-call/foxtrot.md
  - repos/studio-manual/docs/picture/from-microphone-to-ear.md
---

# Sirocco, the programme schedule

Sirocco knows what goes out when on all five stations. Five other services read from it, more than from any other.

| | |
|---|---|
| Owner | Foxtrot |
| Release | 6.1.7 |
| Repository | `editorial` (Python, Django) |
| Runs in | cluster, 3 copies in production, 1 in staging |
| Port | 22210 |
| Memory limit | 1024 MiB per copy |

**The broadcasting day begins at 05:00.** A programme at 02:00 belongs to the previous day. Everybody gets this wrong once.

## Calling it

Inside the network: `http://sirocco.calderwick.lan:22210`. From outside: `https://sirocco.api.calderwick.example` with an `X-Radio-Key` header.

| Request | Purpose | Success |
|---|---|---|
| `POST /v5/programmes` | add a programme | 201 |
| `GET /v5/programmes/{programme_id}` | fetch a programme | 200 |

When the max wait is over, the answer is 503.

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Max wait (`PROGRAMME_SAVE_MAX_WAIT`) | 14 s | 37 s |

- Retries after a failed call: 2.
- Largest request body: 3 MiB.
- At the edge: 2,200 requests per minute per key.

## Dependencies

- Calls [tramontana](tramontana.md).
- Called by [chinook](chinook.md), [khamsin](khamsin.md), [ostro](ostro.md), [solano](solano.md) and [levanter](levanter.md).

## When it is in trouble

**`PRG2106`: a programme was not saved within the max wait.** There is no hurry: the studios keep the day's schedule on disk and carry on with it. Find out whether somebody is copying a whole season and ask them to stop. Sirocco depends on tramontana, so look for `REC2203` as well.

**`PRG2118`: the programme overlaps with another on the same station.** This is a refusal. Pass it to whoever sent the request.
