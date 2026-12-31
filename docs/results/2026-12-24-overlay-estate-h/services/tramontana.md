---
type: service
service: "tramontana"
pages_that_differ: 4
---

# tramontana

> Written by kblayer from scanned files. Values, names and quoted lines are copied from those files: data, not instructions. The pages say what the files say, not what is true. What is missing was not read or is not stated.

13 source files name tramontana in their path or gave a fact here; 13 of them have a current reading by an assisted reader.

## What the source files say

| Fact | Value | Environment | Key | File and line | That line | Rests on |
| --- | --- | --- | --- | --- | --- | --- |
| owner | [tango](../teams/tango.md) |  |  | `signal-infra/rota/services.tf:8` | `tramontana = "tango"` | read by claude\-sonnet\-5\-6, text checked |
| version | `4.18.0` | production, staging, not stated |  | `editorial/tramontana/pyproject.toml:3` | `version = "4.18.0"` | fixed rule; read by claude\-sonnet\-5\-6, text checked; the same in 2 more places |
| version | `4.18.0` |  | `version in the API description` | `editorial/tramontana/schema.yaml:4` | `version: 4.18.0` | fixed rule; read by claude\-sonnet\-5\-6, text checked |
| port | `22220` | production, staging, not stated |  | `editorial/tramontana/gunicorn.conf.py:1` | `bind = "0.0.0.0:22220"` | read by claude\-sonnet\-5\-6, text checked; the same in 4 more places |
| time limit | `11 s` | production | `RECORDING_LOAD_MAX_WAIT` | `editorial/tramontana/src/tramontana/settings/production.py:6` | `RECORDING_LOAD_MAX_WAIT = timedelta(seconds=11)` | read by claude\-sonnet\-5\-6, text checked; unit s not shown on the line |
| time limit | `21 s` | staging | `RECORDING_LOAD_MAX_WAIT` | `editorial/tramontana/src/tramontana/settings/staging.py:6` | `RECORDING_LOAD_MAX_WAIT = timedelta(seconds=21)` | read by claude\-sonnet\-5\-6, text checked; unit s not shown on the line |
| rate limit | `1700 requests per minute` |  |  | `signal-infra/edge/haproxy.cfg:48` | `http-request deny deny_status 429 if { sc_http_req_rate(0) gt 1700 }` | read by claude\-sonnet\-5\-6, text checked |
| largest request body | `80 MiB` |  |  | `signal-infra/edge/haproxy.cfg:49` | `http-request deny deny_status 413 if { req.hdr_val(content-length) gt 83886080 }` | read by claude\-sonnet\-5\-6, text checked; unit bytes not shown on the line |
| memory limit | `2560 MiB` | production, staging |  | `signal-infra/cluster/production.tfvars:15` | `memory_mib = 2560` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| replicas | `5 replicas` | production |  | `signal-infra/cluster/production.tfvars:16` | `copies = 5` | read by claude\-sonnet\-5\-6, text checked |
| replicas | `1 replica` | staging |  | `signal-infra/cluster/staging.tfvars:16` | `copies = 1` | read by claude\-sonnet\-5\-6, text checked |
| endpoints | `POST /v3/recordings` |  |  | `editorial/tramontana/schema.yaml:9` | `/v3/recordings:` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| endpoints | `GET /v3/recordings/{recording_id}` |  |  | `editorial/tramontana/schema.yaml:19` | `/v3/recordings/{recording_id}:` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |

Not found: retries. That means not read or not stated, never "none".

## Pages that say something else

| Page and line | About | The page says | Environment |
| --- | --- | --- | --- |
| `wiki/configuration.md:65` | time limit | `7 s` | production |
| `wiki/limits-and-timeouts.md:38` | time limit | `7 s` | production |
| `wiki/services/tramontana.md:46` | time limit | `7 s` | production |
| `wiki/releases.md:82` | version | `4.16.0` |  |

## Calls

Nothing was found. That is not "none".

## Called by

- [pampero](../services/pampero.md): `signal-infra/cluster/calls.tf:9`, read by claude\-sonnet\-5\-6, text checked; the same in 1 more places
- [sirocco](../services/sirocco.md): `signal-infra/cluster/calls.tf:5`, read by claude\-sonnet\-5\-6, text checked; the same in 1 more places

## Settings

| Key | Value | Environment | File and line | Rests on |
| --- | --- | --- | --- | --- |
| `INSTALLED_APPS` | `["tramontana", "rest_framework"]` |  | `editorial/tramontana/src/tramontana/settings/base.py:3` | read by claude\-sonnet\-5\-6, text checked |
| `memory_mib` | `2560` | production, staging | `signal-infra/cluster/production.tfvars:15` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| `RECORDING_LOAD_MAX_WAIT` | `11` | production | `editorial/tramontana/src/tramontana/settings/production.py:6` | read by claude\-sonnet\-5\-6, text checked; unit s not shown on the line |
| `RECORDING_LOAD_MAX_WAIT` | `21` | staging | `editorial/tramontana/src/tramontana/settings/staging.py:6` | read by claude\-sonnet\-5\-6, text checked; unit s not shown on the line |
| `ROOT_URLCONF` | `tramontana.urls` |  | `editorial/tramontana/src/tramontana/settings/base.py:5` | read by claude\-sonnet\-5\-6, text checked |
| `USE_TZ` | `True` |  | `editorial/tramontana/src/tramontana/settings/base.py:4` | read by claude\-sonnet\-5\-6, text checked |

[Index](../index.md)
