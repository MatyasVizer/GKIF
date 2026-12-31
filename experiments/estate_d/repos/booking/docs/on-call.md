# On call for booking

Read the part of the program that is named in the alarm. Ring the squad if you are stuck; the squads are in the handbook.

## reservation-api

Healthy in production means 6 replicas of reservation-api, each below 2304 MiB of memory.

reservation-api may take 7 seconds in production and 30 seconds in staging before the work is dropped. The log then says `ERR_RESERVATION_HOLD_TIMEOUT`. The limit is `RESERVATION_HOLD_TIMEOUT_SECONDS` in `booking/reservation-api/deploy/overlays/prod/kustomization.yaml`.

Look at the services behind reservation-api before you look at reservation-api. When holds pile up, someone is importing a coach party. The import takes its places one by one and lets go of them at the end. Leave it alone unless it is a Friday.

`ERR_RESERVATION_DECK_FULL` is an answer and not a breakdown: the request itself was no good. Leave the program running.

## fare-api

Healthy in production means 4 replicas of fare-api, each below 576 MiB of memory.

fare-api may take 800 milliseconds in production and 2200 milliseconds in staging before the work is dropped. The log then says `ERR_FARE_QUOTE_TIMEOUT`. The limit is `FARE_REPLY_TIMEOUT_MS` in `booking/fare-api/deploy/overlays/prod/kustomization.yaml`.

Look at the database. There is nobody else to blame. Prices of zero come from a council spreadsheet with an empty column. Put last month's file back and telephone the council.

`ERR_FARE_CARD_EXPIRED` is an answer and not a breakdown: the request itself was no good. Leave the program running.
