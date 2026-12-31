# dunmere

> Members use dunmere to see their consumption, download invoices and book a visit. It is the only thing we run that has a login page.

Release 6.8.4, looked after by the Cobalt crew.

## For callers

Send requests to port 3070:

* `POST /api/v6/portal-logins` to start one
* `GET /api/v6/portal-logins/{login_id}` to look at one
* `DELETE /api/v6/portal-logins/{login_id}` to end one

Bodies may be up to 3 MiB in size, and the rate limit is 1700 requests per minute.

## For the curious

Consumption is shown until the evening before. Members who look for today's shower will not find it, and the help page says so.

dunmere calls corvane and yarrick.

## Running it

See [docs/operations.md](docs/operations.md).
