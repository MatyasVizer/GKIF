# khamsin(8)

## Name

khamsin, the wire reader, release 0.19.4

## Description

Fetches the reports of the news agencies and sorts them for the bulletins.

One agency sends its corrections as new reports with the old headline. The newsroom knows this and reads the time stamp.

## Requests

None. khamsin has no interface. It listens on port 21130 only so that systemd can see that it is alive.

## Environment

`AGENCY_FETCH_MAX_WAIT`: the longest that one piece of work may take. The max wait of khamsin is 70 seconds in production and 160 seconds in staging.

`MAX_RETRIES`: how often a call is repeated. After a failed call khamsin is allowed 6 retries.

## Machines

A unit of khamsin may use 384 MiB of memory. In production khamsin runs on 2 machines.

## See also

At run time khamsin calls sirocco.

## Author

khamsin belongs to Romeo.
