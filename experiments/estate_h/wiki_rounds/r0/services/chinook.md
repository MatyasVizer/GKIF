---
title: Chinook
origin: derived
derived_from:
  - repos/airchain/docs/chinook.md
  - repos/airchain/README.md
  - repos/airchain/cmd/chinook/main.go
  - repos/airchain/internal/chinook/faults.go
  - repos/airchain/deploy/machines.toml
  - repos/airchain/deploy/units/chinook.container
  - repos/airchain/deploy/units/chinook.container.d/production.conf
  - repos/airchain/deploy/units/chinook.container.d/staging.conf
  - repos/signal-infra/edge/haproxy.cfg
  - repos/studio-manual/docs/on-call/foxtrot.md
  - repos/studio-manual/docs/on-call/first-ten-minutes.md
  - repos/studio-manual/docs/off-air/2026-08-08-four-minutes-of-silence.md
  - repos/studio-manual/docs/picture/calls-we-do-not-make.md
  - repos/commercial/README.md
---

# Chinook, the playout desk

Chinook starts the next item on air at the right moment: a song, a jingle or a recorded programme. If it fails, a studio can go silent, so treat it as the most urgent service we have.

The presenter always wins. Once they move the fader, chinook only watches, and it takes control back when the red button is pressed twice.

| | |
|---|---|
| Owner | Foxtrot |
| Release | 10.3.2 |
| Repository | `airchain` (Go) |
| Runs in | rack room, 4 machines in production, 1 in staging |
| Port | 21110 |
| Memory limit | 768 MiB per unit |

## Calling it

Inside the network: `http://chinook.calderwick.lan:21110`. From outside: `https://chinook.api.calderwick.example` with an `X-Radio-Key` header.

| Request | Purpose | Success |
|---|---|---|
| `POST /v2/cues` | create a cue | 201 |
| `GET /v2/cues/{cue_id}` | look at a cue | 200 |
| `DELETE /v2/cues/{cue_id}` | withdraw a cue | 204 |

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Max wait (`CUE_START_MAX_WAIT`) | 450 ms | 1300 ms |

- Retries after a failed call: **none** (`MAX_RETRIES=0`). This is deliberate. A late item is worse than a missing one, because the emergency reel covers a gap.
- Largest request body: 1 MiB.
- At the edge: 640 requests per minute per key.

## Dependencies

- Calls [sirocco](sirocco.md) and [bora](bora.md).
- Called by [pampero](pampero.md).
- [Khamsin](khamsin.md) must not call it: urgent news reaches the presenter through an editor, not a computer.

## When it is in trouble

**`CUE1108`: a cue did not start within the max wait.**

1. Ask the presenter to go to the fader and keep talking.
2. Move the studio to the spare machine with the switch on the rack.
3. Do not restart anything while the studio is live.

A slow disk in the studio machine has caused this before; see [lessons from incidents](../lessons-from-incidents.md).

**`CUE1121`: the cue points to audio that is not on that studio's disk.** This is a refusal, not a fault. Pass it to whoever sent the request.

After 20 seconds of silence the alarm sounds and the emergency reel should start by itself.

Installing a release restarts the unit on each machine in turn, so tell the studio first. See [releases](../releases.md).
