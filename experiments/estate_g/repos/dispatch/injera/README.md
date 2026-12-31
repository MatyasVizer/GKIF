# injera, the round planner

Works out which van visits which shops, in which order, and prints the sheet for the driver. Drivers know roads that no map has. A round that a driver has changed by hand is kept until that driver takes a holiday.

| I want to | Request |
|---|---|
| write a round | `POST /v1/round-drafts` |
| read a round | `GET /v1/delivery-rounds/{round_no}` |
| drop a round | `DELETE /v1/delivery-rounds/{round_no}` |

The program listens on port 17410. `api/main.tsp` has the details of the requests.

## Limits

In production injera gives up after 16 seconds, in staging after 75 seconds. In `config/` this is the line `round-plan-timeout`.

A handheld may send injera up to 240 requests per minute. The body of a request may be 4 MiB in size.

## Others

For its data, injera relies on bannock and farinata. If a call fails, injera makes 3 retries before it reports an error.

## Whose is it?

injera is owned by the Avon squad. The release in use is 5.5.4.
