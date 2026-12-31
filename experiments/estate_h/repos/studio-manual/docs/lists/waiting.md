---
title: How long programs wait
sidebar_position: 2
---

Every program has one max wait. When it is over, the program gives up the piece of work and writes its code to the log. The number is a setting in the program's own repository.

## Production

| Program | Max wait | Setting |
|---|---|---|
| chinook | 450 ms | `CUE_START_MAX_WAIT` |
| bora | 5 sec | `MOUNT_OPEN_MAX_WAIT` |
| khamsin | 70 sec | `AGENCY_FETCH_MAX_WAIT` |
| sirocco | 14 sec | `PROGRAMME_SAVE_MAX_WAIT` |
| tramontana | 11 sec | `RECORDING_LOAD_MAX_WAIT` |
| ostro | 150 sec | `EPISODE_PUBLISH_MAX_WAIT` |
| harmattan | 900 sec | `TRANSCRIPT_RUN_MAX_WAIT` |
| levanter | 27 sec | `bookingConfirmMaxWait` |
| pampero | 1800 sec | `royaltyRunMaxWait` |
| zephyr | 1100 ms | `signInMaxWait` |
| solano | 8 sec | `screenLoadMaxWait` |

## Staging

Staging stands on old hardware and is more patient.

| Program | Max wait |
|---|---|
| chinook | 1300 ms |
| bora | 13 sec |
| khamsin | 160 sec |
| sirocco | 22 sec |
| tramontana | 21 sec |
| ostro | 600 sec |
| harmattan | 1500 sec |
| levanter | 50 sec |
| zephyr | 3200 ms |
| solano | 25 sec |

pampero is missing from the second table, since we have no second set of collecting societies to send test reports to.
