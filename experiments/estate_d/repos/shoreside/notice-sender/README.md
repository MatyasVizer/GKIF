# notice-sender

Tells passengers by text message or mail that their ship is late, early or not going.

Maintained by Purser. Current version: 3.6.5.

## Using it

    POST /v2/passenger-notices
    GET /v2/passenger-notices/{noticeId}

Address it on port 10385. Clients share nothing: each has a quota of 450 req/min. Bodies may have 1 MiB and not more.

## What it uses

notice-sender calls reservation-api and timetable-api.

After a failed call there are up to 4 retries, with a growing pause between them.

## House rules

Nobody gets a message between midnight and six unless their own ship leaves in that time.
