---
title: Lessons from incidents
origin: derived
derived_from:
  - repos/studio-manual/docs/off-air/2026-08-08-four-minutes-of-silence.md
  - repos/studio-manual/docs/on-call/first-ten-minutes.md
  - repos/studio-manual/docs/on-call/foxtrot.md
  - repos/studio-manual/docs/picture/calls-we-do-not-make.md
  - repos/airchain/docs/chinook.md
  - repos/listeners/solano/README.md
  - repos/commercial/README.md
---

# Lessons from incidents

## Four minutes of silence, 8 August 2026

The second station went silent in the middle of the garden hour. A listener telephoned before we noticed.

**What happened.** The disk in the studio machine was dying and answered slowly. [Chinook](services/chinook.md) gives up on an item after 450 ms in production, and nothing was ready in that time. The log filled with `CUE1108` and nothing was played.

**Why the safety net failed.** The emergency reel should start after 20 seconds of silence. The detector heard the hum of a lamp, took it for a very quiet programme and did nothing.

**How it ended.** The presenter had been in the kitchen. They came back and read seed packets aloud until the spare machine had taken over.

**What changed.**

- The detector ignores hum.
- Disks are replaced after three years, whether or not they complain.
- Chinook has 4 machines in production, so that one is always spare.
- Every studio has a box of seed packets.

**What to take from it.**

- A slow disk looks like a chinook fault. Move the studio to the spare machine, and do not restart anything while it is live.
- Do not assume the emergency reel is playing. Listen.
- The short max wait and the absence of retries are deliberate, because chinook counts on the reel to cover gaps. The reel therefore has to work.

## Smaller lessons that became rules

| What happened | The rule now |
|---|---|
| Transcribing from the live stream kept a mount open day and night. | [Harmattan](services/harmattan.md) must not call [bora](services/bora.md) and works from finished episodes. |
| One Christmas song was played for a week in June. | Song requests in [solano](services/solano.md) go to the presenter and are never played automatically. |
| Real customers saw their names in staging. | Never use real customer names in staging. |

The remaining forbidden calls come from decisions rather than incidents; see [service dependencies](service-dependencies.md). For what to do right now, go to the [on-call cheat sheet](on-call-cheat-sheet.md).
