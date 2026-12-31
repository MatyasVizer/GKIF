# farinata, the crate counter

Knows where our crates are, from the loading bay to the back door of the shop and home again. About one crate in twenty never returns. We have seen them as bookshelves.

| I want to | Request |
|---|---|
| write a scan | `POST /v3/crate-scans` |
| read a scan | `GET /v3/crate-scans/{scan_no}` |

The program listens on port 17460. `api/main.tsp` has the details of the requests.

## Limits

In production farinata gives up after 9 seconds, in staging after 23 seconds. In `config/` this is the line `crate-scan-timeout`.

A handheld may send farinata up to 1,800 requests per minute. The body of a request may be 6 MiB in size.

## Others

There is no other program that farinata has to wait for.

The crate counter (farinata) must never be called by bannock.

## Whose is it?

farinata is owned by the Avon squad. The release in use is 7.3.3.
