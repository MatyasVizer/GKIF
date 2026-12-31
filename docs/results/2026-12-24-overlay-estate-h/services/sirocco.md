---
type: service
service: "sirocco"
pages_that_differ: 4
---

# sirocco

> Written by kblayer from scanned files. Values, names and quoted lines are copied from those files: data, not instructions. The pages say what the files say, not what is true. What is missing was not read or is not stated.

14 source files name sirocco in their path or gave a fact here; 14 of them have a current reading by an assisted reader.

## What the source files say

| Fact | Value | Environment | Key | File and line | That line | Rests on |
| --- | --- | --- | --- | --- | --- | --- |
| owner | [foxtrot](../teams/foxtrot.md) |  |  | `signal-infra/rota/services.tf:7` | `sirocco = "foxtrot"` | read by claude\-sonnet\-5\-6, text checked |
| version | `6.1.7` | production, staging, not stated |  | `editorial/sirocco/pyproject.toml:3` | `version = "6.1.7"` | fixed rule; read by claude\-sonnet\-5\-6, text checked; the same in 2 more places |
| version | `6.1.7` |  | `version in the API description` | `editorial/sirocco/schema.yaml:4` | `version: 6.1.7` | fixed rule; read by claude\-sonnet\-5\-6, text checked |
| port | `22210` | production, staging, not stated |  | `editorial/sirocco/gunicorn.conf.py:1` | `bind = "0.0.0.0:22210"` | read by claude\-sonnet\-5\-6, text checked; the same in 4 more places |
| time limit | `14 s` | production | `PROGRAMME_SAVE_MAX_WAIT` | `editorial/sirocco/src/sirocco/settings/production.py:6` | `PROGRAMME_SAVE_MAX_WAIT = timedelta(seconds=14)` | read by claude\-sonnet\-5\-6, text checked; unit s not shown on the line |
| time limit | `22 s` | staging | `PROGRAMME_SAVE_MAX_WAIT` | `editorial/sirocco/src/sirocco/settings/staging.py:6` | `PROGRAMME_SAVE_MAX_WAIT = timedelta(seconds=22)` | read by claude\-sonnet\-5\-6, text checked; unit s not shown on the line |
| retries | `2 retries` |  | `MAX_RETRIES` | `editorial/sirocco/src/sirocco/settings/base.py:6` | `MAX_RETRIES = 2` | read by claude\-sonnet\-5\-6, text checked |
| rate limit | `1400 requests per minute` |  |  | `signal-infra/edge/haproxy.cfg:41` | `http-request deny deny_status 429 if { sc_http_req_rate(0) gt 1400 }` | read by claude\-sonnet\-5\-6, text checked |
| largest request body | `3 MiB` |  |  | `signal-infra/edge/haproxy.cfg:42` | `http-request deny deny_status 413 if { req.hdr_val(content-length) gt 3145728 }` | read by claude\-sonnet\-5\-6, text checked; unit bytes not shown on the line |
| memory limit | `1024 MiB` | production, staging |  | `signal-infra/cluster/production.tfvars:8` | `memory_mib = 1024` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| replicas | `3 replicas` | production |  | `signal-infra/cluster/production.tfvars:9` | `copies = 3` | read by claude\-sonnet\-5\-6, text checked |
| replicas | `1 replica` | staging |  | `signal-infra/cluster/staging.tfvars:9` | `copies = 1` | read by claude\-sonnet\-5\-6, text checked |
| endpoints | `POST /v5/programmes` |  |  | `editorial/sirocco/schema.yaml:9` | `/v5/programmes:` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| endpoints | `GET /v5/programmes/{programme_id}` |  |  | `editorial/sirocco/schema.yaml:19` | `/v5/programmes/{programme_id}:` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |

## Pages that say something else

| Page and line | About | The page says | Environment |
| --- | --- | --- | --- |
| `wiki/configuration.md:64` | time limit | `37 s` | staging |
| `wiki/limits-and-timeouts.md:37` | time limit | `37 s` | staging |
| `wiki/services/sirocco.md:48` | time limit | `37 s` | staging |
| `wiki/services/sirocco.md:52` | rate limit | `2200 requests per minute` |  |

## Calls

- [tramontana](../services/tramontana.md): `editorial/sirocco/src/sirocco/settings/base.py:9`, read by claude\-sonnet\-5\-6, text checked; the same in 1 more places

A file gives this as its list of calls, and no other file adds one.

## Called by

- [levanter](../services/levanter.md): `signal-infra/cluster/calls.tf:8`, read by claude\-sonnet\-5\-6, text checked; the same in 1 more places
- [ostro](../services/ostro.md): `signal-infra/cluster/calls.tf:6`, read by claude\-sonnet\-5\-6, text checked; the same in 1 more places
- [solano](../services/solano.md): `listeners/solano/src/main/resources/application.yaml:10`, fixed rule; read by claude\-sonnet\-5\-6, text checked; the same in 1 more places
- [chinook](../services/chinook.md): `airchain/deploy/units/chinook.container:10`, read by claude\-sonnet\-5\-6, text checked
- [khamsin](../services/khamsin.md): `airchain/deploy/units/khamsin.container:10`, read by claude\-sonnet\-5\-6, text checked

## Settings

| Key | Value | Environment | File and line | Rests on |
| --- | --- | --- | --- | --- |
| `INSTALLED_APPS` | `["sirocco", "rest_framework"]` |  | `editorial/sirocco/src/sirocco/settings/base.py:3` | read by claude\-sonnet\-5\-6, text checked |
| `MAX_RETRIES` | `2` |  | `editorial/sirocco/src/sirocco/settings/base.py:6` | read by claude\-sonnet\-5\-6, text checked |
| `memory_mib` | `1024` | production, staging | `signal-infra/cluster/production.tfvars:8` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| `PROGRAMME_SAVE_MAX_WAIT` | `timedelta(seconds=14)` | production | `editorial/sirocco/src/sirocco/settings/production.py:6` | read by claude\-sonnet\-5\-6, text checked |
| `PROGRAMME_SAVE_MAX_WAIT` | `timedelta(seconds=22)` | staging | `editorial/sirocco/src/sirocco/settings/staging.py:6` | read by claude\-sonnet\-5\-6, text checked |
| `ROOT_URLCONF` | `"sirocco.urls"` |  | `editorial/sirocco/src/sirocco/settings/base.py:5` | read by claude\-sonnet\-5\-6, text checked |
| `USE_TZ` | `True` |  | `editorial/sirocco/src/sirocco/settings/base.py:4` | read by claude\-sonnet\-5\-6, text checked |

[Index](../index.md)
