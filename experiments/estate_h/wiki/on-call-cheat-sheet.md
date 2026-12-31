---
title: On-call cheat sheet
origin: derived
derived_from:
  - repos/studio-manual/docs/on-call/first-ten-minutes.md
  - repos/studio-manual/docs/on-call/foxtrot.md
  - repos/studio-manual/docs/on-call/tango.md
  - repos/studio-manual/docs/on-call/romeo.md
  - repos/studio-manual/docs/on-call/sierra.md
  - repos/studio-manual/docs/on-call/kilo.md
  - repos/studio-manual/docs/lists/sizes.md
  - repos/studio-manual/docs/lists/edge.md
---

# On-call cheat sheet

**On air comes first.** If a studio is silent, forget everything else. After 20 seconds of silence the alarm sounds and the emergency reel starts by itself. It holds one hour of music.

Shifts run from Monday noon to Monday noon.

## First steps

1. Answer a calling studio within 6 minutes. Presenters cannot leave the microphone and will not call twice.
2. Read the code in the log line and look it up below.
3. Check the [services it calls](service-dependencies.md). If one of them logs a code of its own, start there.
4. Say in the studio channel what you are doing, in words a presenter understands.
5. Before the breakfast show, undo or write down everything you changed by hand.

## Max wait is over: act

| Code | Service | Team | What to do |
|---|---|---|---|
| `CUE1108` | [chinook](services/chinook.md) | Foxtrot | **Urgent.** Presenter goes to the fader and keeps talking. Switch the studio to the spare machine at the rack. Restart nothing while live. |
| `MNT1207` | [bora](services/bora.md) | Foxtrot | Listen on a phone off the office network. If you hear the station, one format is affected and it can wait until morning. |
| `PRG2106` | [sirocco](services/sirocco.md) | Foxtrot | No hurry, studios have the day's schedule on disk. Find whoever is copying a whole season and ask them to stop. |
| `REC2203` | [tramontana](services/tramontana.md) | Tango | Check the disk array. A drive rebuild slows large files and passes by itself. |
| `ROY3208` | [pampero](services/pampero.md) | Tango | Not urgent before the tenth. Rerun one station at a time and compare with last month. |
| `WIR1304` | [khamsin](services/khamsin.md) | Romeo | Check the agencies' status pages. The newsroom can use the agency websites. |
| `EPI2309` | [ostro](services/ostro.md) | Romeo | Take the slow directory off the list for the day. |
| `TXT2402` | [harmattan](services/harmattan.md) | Romeo | Move the episode to the end of the queue. |
| `AIR3105` | [levanter](services/levanter.md) | Sierra | Sales writes bookings on paper. Look for a very long campaign in the log. |
| `LSN4101` | [zephyr](services/zephyr.md) | Kilo | The app plays without accounts. Check whether the letter is being sent. |
| `APP4207` | [solano](services/solano.md) | Kilo | Turn on the plain screen in the app's control page. |

## Refusals: pass on

These are not faults of ours. Send them to whoever made the request.

| Code | Service | Meaning |
|---|---|---|
| `CUE1121` | chinook | audio is not on that studio's disk |
| `MNT1215` | bora | mount is already fed by a studio |
| `PRG2118` | sirocco | programme overlaps with another on the station |
| `REC2217` | tramontana | recording has no publisher and may not be played |
| `ROY3219` | pampero | song without a composer in the run |
| `WIR1319` | khamsin | report has no time stamp |
| `EPI2322` | ostro | episode still contains music |
| `TXT2411` | harmattan | too many unknown words |
| `AIR3114` | levanter | advertisement next to a rival |
| `LSN4113` | zephyr | listener has asked to be forgotten |
| `APP4218` | solano | listener's tenth song request today |

## No code in the log?

- A client seeing 429 or 413 was turned away at the edge. The service never heard of the request, so its log is empty. See [limits](limits-and-timeouts.md).
- A service that uses more than its memory limit is ended and started again. If that happens twice in one day, tell the owning team.

## Stuck?

Call the duty engineer of the transmitter company, who is there at all hours. Teams are listed under [ownership and contacts](ownership-and-contacts.md).
