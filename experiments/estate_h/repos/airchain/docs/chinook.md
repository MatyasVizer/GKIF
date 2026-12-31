# chinook(8)

## Name

chinook, the playout desk, release 10.3.2

## Description

Starts the next item on air at the right moment, be it a song, a jingle or a recorded programme.

A presenter can always take over with the fader, and then the program only watches. It takes back control when the red button is pressed twice.

## Requests

chinook listens on port 21110.

    POST /v2/cue-requests    new cue
    GET /v2/cues/{cue_id}    look at one cue
    DELETE /v2/cues/{cue_id}    take a cue back

The body of a request to chinook may be up to 1 MiB.

## Environment

`CUE_START_MAX_WAIT`: the longest that one piece of work may take. The max wait of chinook is 450 milliseconds in production and 1300 milliseconds in staging.

`MAX_RETRIES`: how often a call is repeated. After a failed call chinook is allowed 2 retries.

## Machines

A unit of chinook may use 768 MiB of memory. In production chinook runs on 4 machines.

## See also

At run time chinook calls sirocco and bora. khamsin must not call chinook.

## Author

chinook belongs to Foxtrot.
