---
title: skerrow (reading checks)
origin: derived
derived_from:
  - repos/telemetry/apps/skerrow/README.md
  - repos/telemetry/apps/skerrow/OPERATIONS.md
  - repos/telemetry/apps/skerrow/main.go
  - repos/telemetry/apps/skerrow/k8s/production/configmap.yaml
  - repos/telemetry/apps/skerrow/k8s/production/deployment.yaml
  - repos/platform/handbook/who-calls-whom.md
  - repos/platform/handbook/who-does-what.md
---

# skerrow: reading checks

skerrow goes through new archive entries looking for readings that cannot be right, such as a meter running backwards or a holiday home using as much as a laundry. A finding becomes either an alarm or a note on the reading.

| | |
|---|---|
| Owner | crew-lantern |
| Port | 8124 |
| Release | 0.23.0 |
| Time limit (`CHECK_STEP_DEADLINE`) | 45s per step in production |
| Retries | up to 6 |
| Body and rate limits | none configured |
| Copies | 3 in production |
| Memory limit | 1792Mi per copy |
| Staging | not run there: staging has no readings worth checking |

## Calling it

There is no API description and the program registers no routes, although it listens on its port. No other service calls it; it pulls its own work from the archive.

## Dependencies

- Calls: [ostwick](ostwick.md) for entries, [mossop](mossop.md) for alarms.
- Called by: nobody.

## How it works through the archive

Entries are handled in order of arrival, and skerrow keeps a bookmark. After a long stop it first catches up on old readings, so alarms arrive late for a while.

## When it is in trouble

| Sign | Meaning | Action |
|---|---|---|
| SKR-E21 | A check ran out of time; the line names the rule, the entry and the elapsed time | Find what was slow before changing the limit |
| SKR-E38 | A rule has no threshold for a meter class | Data problem; leave the pods alone |
| No alarms for a day | Possibly one unreadable entry | Look at the bookmark on the status page. If it does not move, skip that entry and write down its number |
| Late alarms after a stop | Catching up | Expected; it passes |

See also: [on-call cheat sheet](../on-call-cheat-sheet.md), [limits and timeouts](../limits-and-timeouts.md).
