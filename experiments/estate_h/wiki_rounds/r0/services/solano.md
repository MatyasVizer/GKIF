---
title: Solano
origin: derived
derived_from:
  - repos/listeners/solano/README.md
  - repos/listeners/solano/src/main/resources/openapi/documentation.yaml
  - repos/listeners/solano/src/main/resources/application.yaml
  - repos/listeners/solano/src/main/resources/application-production.yaml
  - repos/listeners/solano/src/main/resources/application-staging.yaml
  - repos/listeners/solano/src/main/kotlin/Faults.kt
  - repos/signal-infra/cluster/production.tfvars
  - repos/signal-infra/cluster/staging.tfvars
  - repos/signal-infra/edge/haproxy.cfg
  - repos/studio-manual/docs/on-call/kilo.md
  - repos/studio-manual/docs/picture/calls-we-do-not-make.md
  - repos/studio-manual/docs/minutes/2025-09-11.md
---

# Solano, the app backend

Solano serves the app on listeners' phones and takes their song requests. Requests are shown to the presenter and never played automatically, a rule that follows a week of one Christmas song in June.

| | |
|---|---|
| Owner | Kilo |
| Release | 13.5.1 |
| Repository | `listeners` (Kotlin, Ktor) |
| Runs in | cluster, 7 copies in production, 1 in staging |
| Port | 24410 |
| Memory limit | 1280 MiB per copy |

## Calling it

Inside the network: `http://solano.calderwick.lan:24410`. From outside: `https://solano.api.calderwick.example` with an `X-Radio-Key` header.

| Request | Purpose | Success |
|---|---|---|
| `POST /v6/song-requests` | store a song request | 201 |
| `GET /v6/song-requests/{request_id}` | read a song request | 200 |
| `DELETE /v6/song-requests/{request_id}` | drop a song request | 204 |

When the max wait is over, the answer is 503.

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Max wait (`screenLoadMaxWait`) | 8 s | 25 s |

- Retries after a failed call: 3 at most.
- Largest request body: 5 MiB.
- At the edge: 7,500 requests per minute per key.
- A listener's tenth song request in a day is refused.

## Dependencies

- Calls [sirocco](sirocco.md), [ostro](ostro.md) and [zephyr](zephyr.md).
- No other service calls it; its client is the app.
- It must not call [tramontana](tramontana.md). The music licence does not cover the app, so song titles come from the schedule and there are no covers.

## When it is in trouble

**`APP4207`: a screen was not filled within the max wait.** Turn on the plain screen in the app's control page. It has only a play button, which is all most people want. Then check sirocco, ostro and zephyr for codes of their own.

**`APP4218`: the song request was the listener's tenth today.** This is a refusal. Pass it to whoever sent the request.
