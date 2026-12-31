---
title: Harmattan
origin: derived
derived_from:
  - repos/editorial/harmattan/README.md
  - repos/editorial/harmattan/src/harmattan/faults.py
  - repos/editorial/harmattan/src/harmattan/management/commands/transcribe.py
  - repos/editorial/harmattan/src/harmattan/settings/base.py
  - repos/editorial/harmattan/src/harmattan/settings/production.py
  - repos/editorial/harmattan/src/harmattan/settings/staging.py
  - repos/signal-infra/cluster/production.tfvars
  - repos/signal-infra/cluster/staging.tfvars
  - repos/studio-manual/docs/on-call/romeo.md
  - repos/studio-manual/docs/picture/calls-we-do-not-make.md
---

# Harmattan, the transcriber

Harmattan writes down what is said in podcast episodes so that they can be searched and read. It struggles with the dialect of the upper valley, and editors correct those transcripts by hand.

| | |
|---|---|
| Owner | Romeo |
| Release | 0.11.6 |
| Repository | `editorial` (Python, Django) |
| Runs in | cluster, 3 copies in production, 1 in staging |
| Port | 22240 (health check only) |
| Memory limit | 8192 MiB per copy, the largest of all services |

## Calling it

There is no API. Harmattan is a management command, `manage.py transcribe`, that works through a queue of episodes.

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Max wait (`TRANSCRIPT_RUN_MAX_WAIT`) | 900 s | 1500 s |

After a failed call it makes 1 retry.

## Dependencies

- Calls [ostro](ostro.md) for finished episodes.
- No other service calls it.
- It must not call [bora](bora.md): listening to the live stream kept a mount open day and night.

## When it is in trouble

**`TXT2402`: a transcript was not finished within the max wait.** Put the episode at the end of the queue. A transcript that is a day late bothers nobody, unless a court has asked for it.

**`TXT2411`: the transcript has too many unknown words.** This is a refusal. Pass it to whoever sent the request.
