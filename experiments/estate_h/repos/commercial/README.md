# commercial

Money comes in through one of these programs and goes out through the other. Both are TypeScript on Node. `config/default.json5` is read first, then the file named after the stage.

## levanter brings it in

Sells advertising breaks and makes sure that two rival garages are never in the same one. Prices are per half minute, and a jingle of eleven seconds costs the same as one of twenty-nine. The sales people like it that way.

levanter is owned by Sierra. The current release of levanter is 5.9.2, and it listens on port 23310.

A booking is made with `POST /v4/airtime-bookings`, looked up with `GET /v4/airtime-bookings/{booking_id}` and withdrawn with `DELETE /v4/airtime-bookings/{booking_id}`. A request body for levanter may be 8 MiB at the most, enough for the finished advertisement in good quality.

The max wait of levanter is 27 seconds in production and 50 seconds in staging. It is `bookingConfirmMaxWait` in the configuration.

For its data levanter calls sirocco and chinook. If levanter gets no reply to a call, there are no retries. The second attempt used to book the same break again, and customers noticed it on the invoice.

## pampero sends it out

Adds up every month which songs were played and reports them to the collecting societies. A song counts from the thirty-first second. Presenters who talk over the beginning do not change that.

pampero is owned by Tango. The current release of pampero is 2.4.7. Nobody sends requests to pampero, it wakes up by itself on the first of the month, and port 23320 is for the health check.

The max wait of pampero is 1800 seconds in production. We do not run it anywhere else. It is `royaltyRunMaxWait` in the configuration.

For its data pampero calls chinook, tramontana and ostro. The societies want the report as a file in a format from 1994, and the code that writes it should be left in peace.

## Trying it

`npm start` in the folder of a program, with `NODE_ENV=staging`. Never use the names of real customers in staging. They have seen it once.
