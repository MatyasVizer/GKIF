# solano: app backend

> Serves the app on listeners' phones and takes the songs they wish for.

## Calling it

1. Store a song request: `POST /v6/song-requests`
2. Read a song request: `GET /v6/song-requests/{request_id}`

Send this to `solano.calderwick.lan:24410` when you are inside our network. solano takes request bodies of up to 5 MiB.

## Running it

- Team: Kilo
- Release: 13.5.1
- Max wait in production: 8 s
- Max wait in staging: 25 s

The max wait is `screenLoadMaxWait` in `application-production.yaml` and `application-staging.yaml`. Everything the two have in common is in `application.yaml`.

The programs that solano calls are sirocco and zephyr. A call by solano that fails is followed by 3 retries at most.

## Changing it

Wishes are shown to the presenter, never played automatically. There was a week of nothing but one Christmas song, in June.

`./gradlew run` starts the program with the settings for staging. The description of the requests in `openapi/documentation.yaml` is written by hand, so change it together with the code.
