# On call for booking-site

Read the part of the program that is named in the alarm. Ring the squad if you are stuck; the squads are in the handbook.

## booking-site

Healthy in production means 7 replicas of booking-site, each below 640 MiB of memory.

booking-site may take 9 seconds in production and 20 seconds in staging before the work is dropped. The log then says `ERR_SITE_BACKEND_TIMEOUT`. The limit is `SITE_BACKEND_TIMEOUT_SECONDS` in `booking-site/deploy/overlays/prod/kustomization.yaml`.

Look at the services behind booking-site before you look at booking-site. A flood of visitors in bad weather is normal, because everyone wants to know whether the ship sails. Switch on the plain page, which shows departures and nothing else.

`ERR_SITE_BASKET_EMPTIED` is an answer and not a breakdown: the request itself was no good. Leave the program running.
