# ostro

Cuts broadcasts into podcast episodes and sends them to the directories.

| | |
|---|---|
| Team | Romeo |
| Release | 3.2.8 |
| Port | 22230 |
| Memory limit | 1536 MiB |
| Largest request body | 250 MiB |

## Requests

- `POST /v2/episodes` to add an episode
- `GET /v2/published-episodes/{episode_id}` to fetch an episode

`manage.py spectacular` writes `schema.yaml` anew. Please commit the result.

## Settings

The settings module is chosen by `STAGE`: `ostro.settings.production` or `ostro.settings.staging`. They differ in `EPISODE_PUBLISH_MAX_WAIT`. The max wait of ostro is 150 seconds in production and 600 seconds in staging.

## Other programs

ostro depends on bora and sirocco. When a call fails, ostro makes 3 retries.

## Good to know

Music is taken out before publishing, since our licence covers broadcasts only. A podcast about music therefore has odd pauses.
