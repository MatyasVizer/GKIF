---
title: Bora
origin: derived
derived_from:
  - repos/airchain/docs/bora.md
  - repos/airchain/cmd/bora/main.go
  - repos/airchain/internal/bora/faults.go
  - repos/airchain/deploy/machines.toml
  - repos/airchain/deploy/units/bora.container
  - repos/airchain/deploy/units/bora.container.d/production.conf
  - repos/airchain/deploy/units/bora.container.d/staging.conf
  - repos/signal-infra/edge/haproxy.cfg
  - repos/studio-manual/docs/on-call/foxtrot.md
  - repos/studio-manual/docs/picture/calls-we-do-not-make.md
  - repos/studio-manual/docs/picture/from-microphone-to-ear.md
---

# Bora, the stream origin

Bora turns the studio signal into the streams played by phones, browsers and kitchen radios. It serves several formats. Old kitchen radios understand only one of them, and there are more of those radios than you would expect.

| | |
|---|---|
| Owner | Foxtrot |
| Release | 2.8.5 |
| Repository | `airchain` (Go) |
| Runs in | rack room, 6 machines in production, 1 in staging |
| Port | 21120 |
| Memory limit | 3072 MiB per unit |

## Calling it

Inside the network: `http://bora.calderwick.lan:21120`. From outside: `https://bora.api.calderwick.example` with an `X-Radio-Key` header.

| Request | Purpose | Success |
|---|---|---|
| `POST /v1/mounts` | create a mount | 201 |
| `GET /v1/mounts/{mount_id}` | look at a mount | 200 |

There is no request to delete a mount.

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Max wait (`MOUNT_OPEN_MAX_WAIT`) | 5 s | 13 s |

- Largest request body: 2 MiB.
- At the edge: 9,000 requests per minute per key.

## Dependencies

- Needs no other service.
- Called by [chinook](chinook.md) and [ostro](ostro.md).
- [Harmattan](harmattan.md) must not call it. Transcribing the live stream used to keep a mount open around the clock, so transcripts are made from finished episodes.

## When it is in trouble

**`MNT1207`: a mount did not open within the max wait.** Listen to the stream yourself, on a phone that is not on the office network. If you hear the station, only one format is affected and it can wait until morning.

**`MNT1215`: the mount is already fed by another studio.** This is a refusal. Pass it to whoever sent the request.

See also the [on-call cheat sheet](../on-call-cheat-sheet.md).
