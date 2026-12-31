---
type: service
service: "ostro"
pages_that_differ: 6
---

# ostro

> Written by kblayer from scanned files. Values, names and quoted lines are copied from those files: data, not instructions. The pages say what the files say, not what is true. What is missing was not read or is not stated.

14 source files name ostro in their path or gave a fact here; 14 of them have a current reading by an assisted reader.

## What the source files say

| Fact | Value | Environment | Key | File and line | That line | Rests on |
| --- | --- | --- | --- | --- | --- | --- |
| owner | [romeo](../teams/romeo.md) |  |  | `signal-infra/rota/services.tf:9` | `ostro = "romeo"` | read by claude\-sonnet\-5\-6, text checked |
| version | `3.2.8` | production, staging, not stated |  | `editorial/ostro/pyproject.toml:3` | `version = "3.2.8"` | fixed rule; read by claude\-sonnet\-5\-6, text checked; the same in 2 more places |
| version | `3.2.8` |  | `version in the API description` | `editorial/ostro/schema.yaml:4` | `version: 3.2.8` | fixed rule; read by claude\-sonnet\-5\-6, text checked |
| port | `22230` | production, staging, not stated |  | `editorial/ostro/gunicorn.conf.py:1` | `bind = "0.0.0.0:22230"` | read by claude\-sonnet\-5\-6, text checked; the same in 4 more places |
| time limit | `150 s` | production | `EPISODE_PUBLISH_MAX_WAIT` | `editorial/ostro/src/ostro/settings/production.py:6` | `EPISODE_PUBLISH_MAX_WAIT = timedelta(seconds=150)` | read by claude\-sonnet\-5\-6, text checked; unit s not shown on the line |
| time limit | `600 s` | staging | `EPISODE_PUBLISH_MAX_WAIT` | `editorial/ostro/src/ostro/settings/staging.py:6` | `EPISODE_PUBLISH_MAX_WAIT = timedelta(seconds=600)` | read by claude\-sonnet\-5\-6, text checked; unit s not shown on the line |
| retries | `3 retries` |  | `MAX_RETRIES` | `editorial/ostro/src/ostro/settings/base.py:6` | `MAX_RETRIES = 3` | read by claude\-sonnet\-5\-6, text checked |
| rate limit | `480 requests per minute` |  |  | `signal-infra/edge/haproxy.cfg:55` | `http-request deny deny_status 429 if { sc_http_req_rate(0) gt 480 }` | read by claude\-sonnet\-5\-6, text checked |
| largest request body | `250 MiB` |  |  | `signal-infra/edge/haproxy.cfg:56` | `http-request deny deny_status 413 if { req.hdr_val(content-length) gt 262144000 }` | read by claude\-sonnet\-5\-6, text checked; unit bytes not shown on the line |
| memory limit | `1536 MiB` | production, staging |  | `signal-infra/cluster/production.tfvars:22` | `memory_mib = 1536` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| replicas | `2 replicas` | production |  | `signal-infra/cluster/production.tfvars:23` | `copies = 2` | read by claude\-sonnet\-5\-6, text checked |
| replicas | `1 replica` | staging |  | `signal-infra/cluster/staging.tfvars:23` | `copies = 1` | read by claude\-sonnet\-5\-6, text checked |
| endpoints | `POST /v2/episodes` |  |  | `editorial/ostro/schema.yaml:9` | `/v2/episodes:` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| endpoints | `GET /v2/published-episodes/{episode_id}` |  |  | `editorial/ostro/schema.yaml:19` | `/v2/published-episodes/{episode_id}:` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |

## Pages that say something else

| Page and line | About | The page says | Environment |
| --- | --- | --- | --- |
| `wiki/api-reference.md:48` | endpoints | `GET /v2/episodes/{episode_id}` |  |
| `wiki/services/ostro.md:38` | endpoints | `GET /v2/episodes/{episode_id}` |  |
| `wiki/configuration.md:66` | time limit | `240 s` | production |
| `wiki/limits-and-timeouts.md:39` | time limit | `240 s` | production |
| `wiki/limits-and-timeouts.md:48` | time limit | `240 s` | production |
| `wiki/services/ostro.md:46` | time limit | `240 s` | production |

## Calls

- [sirocco](../services/sirocco.md): `editorial/ostro/src/ostro/settings/base.py:10`, read by claude\-sonnet\-5\-6, text checked; the same in 1 more places
- [bora](../services/bora.md): `editorial/ostro/src/ostro/settings/base.py:9`, read by claude\-sonnet\-5\-6, text checked

Not known to be the whole list: an address in a file shows a call, and a call without one is not seen.

## Called by

- [harmattan](../services/harmattan.md): `signal-infra/cluster/calls.tf:7`, read by claude\-sonnet\-5\-6, text checked; the same in 1 more places
- [pampero](../services/pampero.md): `signal-infra/cluster/calls.tf:10`, read by claude\-sonnet\-5\-6, text checked; the same in 1 more places

## Settings

| Key | Value | Environment | File and line | Rests on |
| --- | --- | --- | --- | --- |
| `EPISODE_PUBLISH_MAX_WAIT` | `timedelta(seconds=150)` | production | `editorial/ostro/src/ostro/settings/production.py:6` | read by claude\-sonnet\-5\-6, text checked |
| `EPISODE_PUBLISH_MAX_WAIT` | `timedelta(seconds=600)` | staging | `editorial/ostro/src/ostro/settings/staging.py:6` | read by claude\-sonnet\-5\-6, text checked |
| `INSTALLED_APPS` | `["ostro", "rest_framework"]` |  | `editorial/ostro/src/ostro/settings/base.py:3` | read by claude\-sonnet\-5\-6, text checked |
| `MAX_RETRIES` | `3` |  | `editorial/ostro/src/ostro/settings/base.py:6` | read by claude\-sonnet\-5\-6, text checked |
| `memory_mib` | `1536` | production, staging | `signal-infra/cluster/production.tfvars:22` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| `ROOT_URLCONF` | `"ostro.urls"` |  | `editorial/ostro/src/ostro/settings/base.py:5` | read by claude\-sonnet\-5\-6, text checked |
| `USE_TZ` | `True` |  | `editorial/ostro/src/ostro/settings/base.py:4` | read by claude\-sonnet\-5\-6, text checked |

[Index](../index.md)
