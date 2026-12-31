# zephyr: listener accounts

> Knows who has signed up, which stations they like and whether they want our letter.

## Calling it

1. Store a listener: `POST /v1/listeners`
2. Read a listener: `GET /v1/listeners/{listener_id}`

Send this to `zephyr.calderwick.lan:24480` when you are inside our network. zephyr takes request bodies of up to 4 MiB.

## Running it

- Team: Kilo
- Release: 8.1.0
- Max wait in production: 1100 ms
- Max wait in staging: 3200 ms

The max wait is `signInMaxWait` in `application-production.yaml` and `application-staging.yaml`. Everything the two have in common is in `application.yaml`.

No other program has to be up for zephyr to work. levanter must not call zephyr.

## Changing it

Listeners may leave out their name. About a third do, and we greet them as our friend at the radio.

`./gradlew run` starts the program with the settings for staging. The description of the requests in `openapi/documentation.yaml` is written by hand, so change it together with the code.
