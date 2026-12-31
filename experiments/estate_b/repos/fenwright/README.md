# fenwright

> fenwright turns a template and some data into a letter, on paper or as a PDF. Paper goes to a printing company in the next town.

Release 3.0.5, looked after by the Thimble crew.

## For callers

Send requests to port 8460:

* `POST /api/v3/letters` to start one
* `GET /api/v3/letters/{letter_id}` to look at one

Bodies may be up to 20 MiB in size, and the rate limit is 240 requests per minute.

## For the curious

The printer collects once a day. A letter made after the van has left waits until the next working day, and the date on it is still today's.

fenwright does not call any of our other services.

## Running it

See [docs/operations.md](docs/operations.md).
