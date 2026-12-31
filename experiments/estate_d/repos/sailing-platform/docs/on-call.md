# On call for sailing-platform

Read the part of the program that is named in the alarm. Ring the squad if you are stuck; the squads are in the handbook.

## timetable-api

Healthy in production means 5 replicas of timetable-api, each below 768 MiB of memory.

timetable-api may take 3 seconds in production and 9 seconds in staging before the work is dropped. The log then says `ERR_SAILING_LOOKUP_TIMEOUT`. The limit is `SAILING_LOOKUP_TIMEOUT_SECONDS` in `sailing-platform/timetable-api/deploy/overlays/prod/kustomization.yaml`.

Look at the services behind timetable-api before you look at timetable-api. Departures that are an hour off appear on the days when the clocks change. Reload the season file; the stored hours are right and only the cached ones are not.

`ERR_SAILING_SEASON_CLOSED` is an answer and not a breakdown: the request itself was no good. Leave the program running.

## berth-planner

Healthy in production means 2 replicas of berth-planner, each below 1152 MiB of memory.

berth-planner may take 40 seconds in production and 100 seconds in staging before the work is dropped. The log then says `ERR_BERTH_PLAN_TIMEOUT`. The limit is `BERTH_PLAN_TIMEOUT_SECONDS` in `sailing-platform/berth-planner/deploy/overlays/prod/kustomization.yaml`.

Look at the database. There is nobody else to blame. If no plan comes out at all, a ramp has been marked as broken at both ends of a crossing. Ask the harbour master which mark is a leftover.

`ERR_BERTH_TIDE_UNKNOWN` is an answer and not a breakdown: the request itself was no good. Leave the program running.

## position-listener

Healthy in production means 2 replicas of position-listener, each below 416 MiB of memory.

position-listener may take 150 seconds in production, where alone it is installed, before the work is dropped. The log then says `ERR_POSITION_FEED_SILENT`. The limit is `POSITION_FEED_TIMEOUT_SECONDS` in `sailing-platform/position-listener/deploy/overlays/prod/kustomization.yaml`.

Look at the services behind position-listener before you look at position-listener. One silent ship is a ship with its beacon switched off. When the whole fleet is silent, the aerial on the headland has lost power, and the caretaker of the lighthouse has the key.

`ERR_POSITION_ON_LAND` is an answer and not a breakdown: the request itself was no good. Leave the program running.
