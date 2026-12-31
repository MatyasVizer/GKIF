# On call for shoreside

Read the part of the program that is named in the alarm. Ring the squad if you are stuck; the squads are in the handbook.

## crew-roster

Healthy in production means 2 replicas of crew-roster, each below 448 MiB of memory.

crew-roster may take 20 seconds in production and 55 seconds in staging before the work is dropped. The log then says `ERR_ROSTER_CHECK_TIMEOUT`. The limit is `ROSTER_CHECK_TIMEOUT_SECONDS` in `shoreside/crew-roster/deploy/overlays/prod/kustomization.yaml`.

Look at the services behind crew-roster before you look at crew-roster. A roster that is refused for no visible reason usually contains somebody whose sea certificate has run out. The office ashore keeps the list.

`ERR_ROSTER_REST_TOO_SHORT` is an answer and not a breakdown: the request itself was no good. Leave the program running.

## notice-sender

Healthy in production means 3 replicas of notice-sender, each below 288 MiB of memory.

notice-sender may take 10 seconds in production and 24 seconds in staging before the work is dropped. The log then says `ERR_NOTICE_DELIVERY_TIMEOUT`. The limit is `NOTICE_DELIVERY_TIMEOUT_SECONDS` in `shoreside/notice-sender/deploy/overlays/prod/kustomization.yaml`.

Look at the services behind notice-sender before you look at notice-sender. If messages arrive hours late, the telephone company is holding them back after a storm. Put a line on the website and wait; sending them anew makes the pile higher.

`ERR_NOTICE_NO_CONTACT` is an answer and not a breakdown: the request itself was no good. Leave the program running.
