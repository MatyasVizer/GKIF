# sirocco

Holds what goes out when, on all five of our stations, from the breakfast show to the shipping forecast.

| | |
|---|---|
| Team | Foxtrot |
| Release | 6.1.7 |
| Port | 22210 |
| Memory limit | 1024 MiB |
| Largest request body | 3 MiB |

## Requests

- `POST /v5/programmes` to add a programme
- `GET /v5/programmes/{programme_id}` to fetch a programme

`manage.py spectacular` writes `schema.yaml` anew. Please commit the result.

## Settings

The settings module is chosen by `STAGE`: `sirocco.settings.production` or `sirocco.settings.staging`. They differ in `PROGRAMME_SAVE_MAX_WAIT`. The max wait of sirocco is 14 seconds in production and 22 seconds in staging.

## Other programs

sirocco depends on tramontana. When a call fails, sirocco makes 2 retries.

## Good to know

The broadcasting day begins at five in the morning. A programme at two at night belongs to the day before, and everybody gets this wrong once.
