# crew-roster

Plans who works on which ship and checks the plan against the rules on rest.

Maintained by Bosun. Current version: 6.5.0.

## Using it

    POST /v1/duty-rosters
    GET /v1/duty-rosters/{rosterWeek}

Address it on port 10370. Clients share nothing: each has a quota of 180 req/min. Bodies may have 8 MiB and not more.

## What it uses

crew-roster calls timetable-api and notice-sender. checkin-api may not call crew-roster.

After a failed call there are up to 2 retries, with a growing pause between them.

## House rules

Swaps between colleagues are allowed until the evening before. After that the captain decides, on paper.
