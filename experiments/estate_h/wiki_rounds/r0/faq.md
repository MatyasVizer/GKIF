---
title: Frequently asked questions
origin: derived
derived_from:
  - repos/studio-manual/docs/lists/edge.md
  - repos/studio-manual/docs/lists/waiting.md
  - repos/studio-manual/docs/lists/programs.md
  - repos/studio-manual/docs/lists/sizes.md
  - repos/studio-manual/docs/habits/recordings.md
  - repos/studio-manual/docs/habits/releasing.md
  - repos/studio-manual/docs/on-call/first-ten-minutes.md
  - repos/studio-manual/docs/on-call/foxtrot.md
  - repos/studio-manual/docs/picture/calls-we-do-not-make.md
  - repos/studio-manual/docs/minutes/2025-09-11.md
  - repos/studio-manual/docs/minutes/2026-01-22.md
  - repos/signal-infra/README.md
  - repos/signal-infra/cluster/calls.tf
  - repos/signal-infra/edge/haproxy.cfg
  - repos/airchain/README.md
  - repos/airchain/docs/chinook.md
  - repos/editorial/sirocco/README.md
  - repos/editorial/tramontana/README.md
  - repos/editorial/ostro/README.md
  - repos/commercial/README.md
  - repos/listeners/solano/README.md
  - repos/listeners/zephyr/README.md
  - repos/studio-manual/docs/picture/from-microphone-to-ear.md
---

# Frequently asked questions

## Calling services

**Why do I get a 429, and why is there nothing in the service's log?**
The edge turned you away because your key made too many requests in a minute. The service never saw them. The same goes for 413, which means the body was too large. See [limits and timeouts](limits-and-timeouts.md).

**Why do I get a 401?**
Your request came through the edge without an `X-Radio-Key` header.

**What does a 503 mean?**
The service's max wait was over. Its log has a line with the matching code; look it up on the [on-call cheat sheet](on-call-cheat-sheet.md).

**How do I reach a service from inside the network?**
Use `http://<name>.calderwick.lan:<port>`, for example `http://sirocco.calderwick.lan:22210`. Ports are in the [platform overview](platform-overview.md).

**Can I reach zephyr from outside?**
No. Listener accounts are not exposed at the edge at all.

**What is the largest file I can upload?**
It depends on the service: 250 MiB for ostro, 80 MiB for tramontana, 8 MiB for levanter, and 5 MiB or less for the rest.

**My new call between two cluster services is dropped. Why?**
It is probably missing from `signal-infra/cluster/calls.tf`. Anything not listed there is dropped. First check that it is not one of the [forbidden calls](service-dependencies.md).

## Behaviour that looks like a bug

**A programme at 02:00 shows up under the day before. Is that wrong?**
No. In [sirocco](services/sirocco.md) the broadcasting day begins at 05:00.

**Why does chinook never retry?**
An item that starts late is worse than one that does not start, because the emergency reel covers a gap.

**Why does a music podcast have odd pauses?**
[Ostro](services/ostro.md) removes music, since our licence covers broadcasts only.

**Why are some recordings in the library twice?**
They are live sessions from our own studio, stored with and without applause.

**Why does an 11-second advertisement cost as much as a 29-second one?**
Prices are per half minute, and sales likes it that way.

**Why are some listeners' names empty?**
Names are optional, and about a third of listeners leave theirs out.

## Rules

**Why can't the app show album covers or play the last song again?**
The music licence does not cover the app, so [solano](services/solano.md) must not call tramontana. The app takes song titles from the schedule.

**Can we target advertisements at listeners in one town?**
No. [Levanter](services/levanter.md) must not call zephyr, with no exceptions for good customers. Airtime is sold by station and hour.

**How do I get one of these rules changed?**
Bring it to the monthly meeting.

**How long do we keep recordings of what we broadcast?**
98 days, for all five stations. If a complaint comes in, copy the hour in question to the legal folder, where it stays until the matter is closed. Never cut anything out of a recording.

## Running and releasing

**When may I not release to production?**
Between 06:00 and 09:00, on election nights, and from 30 hours before an outside broadcast van leaves until it is back. See [releases](releases.md).

**Why is pampero missing from staging?**
There are no test collecting societies to send reports to, so it runs in production only.

**Why are the timeouts longer in staging?**
Staging runs on old hardware. Do not take staging timings as a guide to production.

**Why are chinook, bora and khamsin not in the cluster?**
A broken cable to the data centre must not take us off the air, so they run in the rack room near the studios.

**How do I run a service locally?**
For solano and zephyr, `./gradlew run` starts with staging settings. For levanter, run `npm start` in its folder with `NODE_ENV=staging`. Never use real customer names there.

**A service keeps restarting. What is going on?**
It may be exceeding its memory limit, which gets it ended and started again. If that happens twice in one day, tell the [owning team](ownership-and-contacts.md).

## On call

**A studio is silent. What do I do first?**
Drop everything else. Ask the presenter to go to the fader and talk, and move the studio to the spare machine. Restart nothing while the studio is live. The emergency reel should start after 20 seconds.

**How quickly must I answer a studio?**
Within 6 minutes.

**Several services are logging errors. Where do I start?**
With the one furthest down the call chain, often tramontana, bora or zephyr. See [service dependencies](service-dependencies.md).
