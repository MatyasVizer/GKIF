---
title: Notice sender
origin: derived
derived_from:
  - repos/shoreside/notice-sender/README.md
  - repos/shoreside/notice-sender/deploy/base/app.yaml
  - repos/shoreside/notice-sender/deploy/base/edge.yaml
  - repos/shoreside/notice-sender/deploy/overlays/prod/kustomization.yaml
  - repos/shoreside/notice-sender/deploy/overlays/stage/kustomization.yaml
  - repos/shoreside/notice-sender/src/main/kotlin/Main.kt
  - repos/shoreside/docs/on-call.md
  - repos/api-contracts/openapi/notice-sender.yaml
  - repos/handbook/registry/services.toml
  - repos/handbook/registry/squads.toml
---
# Notice sender

`notice-sender` tells passengers by text message or mail that their ship is late, early or cancelled.

| | |
|---|---|
| Owner | Promenade, `#promenade` |
| Code | `shoreside/notice-sender` (Kotlin) |
| Version | 3.6.5 |
| Port | 10385 |
| Inside the cluster | `http://notice-sender.shoreside:10385` |
| Through the proxy | `notice-sender.tolvanes.example` |
| Production | 3 replicas, 288 MiB each |

The code shares the `shoreside` repository with Bosun's [crew-roster](crew-roster.md), but this service belongs to Promenade.

## Calling it

| Request | Purpose | Success |
|---|---|---|
| `POST /v2/passenger-notices` | Add a passenger notice | 201 |
| `GET /v2/passenger-notices/{noticeId}` | Show a passenger notice | 200 |

## Limits and timeouts

- 700 requests per minute per client address.
- Bodies up to 1 MiB.
- Time limit: 10 s in production, 24 s in staging, set by `NOTICE_DELIVERY_TIMEOUT_SECONDS`. If the message provider has not accepted the notice by then, you get 503 with `ERR_NOTICE_DELIVERY_TIMEOUT`.

## Dependencies

It calls [reservation-api](reservation-api.md), with up to 4 retries and a growing pause. None of our services calls it.

## When it is in trouble

1. **Messages arrive hours late**: after a storm the telephone company holds them back. Put a line on the website and wait. Do **not** resend; that only lengthens the queue.
2. **`ERR_NOTICE_DELIVERY_TIMEOUT`**: check reservation-api first. The log line also names the message provider that did not respond.
3. **`ERR_NOTICE_NO_CONTACT`**: the booking has no telephone number or mail address. A valid answer, so no restart.

## Good to know

Nobody is messaged between midnight and six, unless their own ship leaves during those hours.
