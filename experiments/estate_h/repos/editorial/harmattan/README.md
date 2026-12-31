# harmattan

Writes down what is said in an episode, so that it can be searched and read.

| | |
|---|---|
| Team | Tango |
| Release | 0.11.6 |
| Port | 22240 |
| Memory limit | 8192 MiB |

## Requests

There are none. The program is a management command, `manage.py transcribe`, that works through a queue. Its port answers the cluster's health check.

## Settings

The settings module is chosen by `STAGE`: `harmattan.settings.production` or `harmattan.settings.staging`. They differ in `TRANSCRIPT_RUN_MAX_WAIT`. The max wait of harmattan is 900 seconds in production and 1500 seconds in staging.

## Other programs

harmattan depends on ostro. When a call fails, harmattan makes 1 retry.

## Good to know

It has trouble with the dialect of the upper valley. Editors correct those transcripts by hand and enjoy it.
