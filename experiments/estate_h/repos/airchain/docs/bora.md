# bora(8)

## Name

bora, the stream origin, release 2.8.5

## Description

Turns the studio signal into the streams that phones, browsers and kitchen radios play.

Old kitchen radios understand only one of the formats. There are more of them than anybody thinks, and their owners write letters.

## Requests

bora listens on port 21120.

    POST /v1/mounts    new mount
    GET /v1/mounts/{mount_id}    look at one mount

The body of a request to bora may be up to 2 MiB.

## Environment

`MOUNT_OPEN_MAX_WAIT`: the longest that one piece of work may take. The max wait of bora is 5 seconds in production and 13 seconds in staging.

## Machines

A unit of bora may use 4096 MiB of memory. In production bora runs on 6 machines.

## See also

No other program has to be up for bora to work. harmattan must not call bora.

## Author

bora belongs to Kilo.
