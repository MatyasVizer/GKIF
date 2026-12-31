# tramontana

Stores every song we may play, with its composers, its publisher and its length to the tenth of a second.

| | |
|---|---|
| Team | Tango |
| Release | 4.18.0 |
| Port | 22220 |
| Memory limit | 2560 MiB |
| Largest request body | 80 MiB |

## Requests

- `POST /v3/recordings` to add a recording
- `GET /v3/recordings/{recording_id}` to fetch a recording

`manage.py spectacular` writes `schema.yaml` anew. Please commit the result.

## Settings

The settings module is chosen by `STAGE`: `tramontana.settings.production` or `tramontana.settings.staging`. They differ in `RECORDING_LOAD_MAX_WAIT`. The max wait of tramontana is 11 seconds in production and 21 seconds in staging.

## Other programs

No other program has to be up for tramontana to work. solano must not call tramontana.

## Good to know

Live sessions from our own studio are in here twice, once with applause and once without.
