---
type: service
service: "harmattan"
pages_that_differ: 4
---

# harmattan

> Written by kblayer from scanned files. Values, names and quoted lines are copied from those files: data, not instructions. The pages say what the files say, not what is true. What is missing was not read or is not stated.

10 source files name harmattan in their path or gave a fact here; 10 of them have a current reading by an assisted reader.

## What the source files say

| Fact | Value | Environment | Key | File and line | That line | Rests on |
| --- | --- | --- | --- | --- | --- | --- |
| owner | [tango](../teams/tango.md) |  |  | `signal-infra/rota/services.tf:10` | `harmattan = "tango"` | read by claude\-sonnet\-5\-6, text checked |
| version | `0.11.6` | production, staging, not stated |  | `editorial/harmattan/pyproject.toml:3` | `version = "0.11.6"` | fixed rule; read by claude\-sonnet\-5\-6, text checked; the same in 2 more places |
| port | `22240` | production, staging, not stated |  | `editorial/harmattan/src/harmattan/management/commands/transcribe.py:10` | `HEALTH_PORT = 22240` | read by claude\-sonnet\-5\-6, text checked; the same in 2 more places |
| time limit | `900 s` | production | `TRANSCRIPT_RUN_MAX_WAIT` | `editorial/harmattan/src/harmattan/settings/production.py:6` | `TRANSCRIPT_RUN_MAX_WAIT = timedelta(seconds=900)` | read by claude\-sonnet\-5\-6, text checked; unit s not shown on the line |
| time limit | `1500 s` | staging | `TRANSCRIPT_RUN_MAX_WAIT` | `editorial/harmattan/src/harmattan/settings/staging.py:6` | `TRANSCRIPT_RUN_MAX_WAIT = timedelta(seconds=1500)` | read by claude\-sonnet\-5\-6, text checked; unit s not shown on the line |
| retries | `1 retry` |  | `MAX_RETRIES` | `editorial/harmattan/src/harmattan/settings/base.py:5` | `MAX_RETRIES = 1` | read by claude\-sonnet\-5\-6, text checked |
| memory limit | `8192 MiB` | production, staging |  | `signal-infra/cluster/production.tfvars:29` | `memory_mib = 8192` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| replicas | `3 replicas` | production |  | `signal-infra/cluster/production.tfvars:30` | `copies = 3` | read by claude\-sonnet\-5\-6, text checked |
| replicas | `1 replica` | staging |  | `signal-infra/cluster/staging.tfvars:30` | `copies = 1` | read by claude\-sonnet\-5\-6, text checked |

Not found: rate limit, largest request body, endpoints. That means not read or not stated, never "none".

## Pages that say something else

| Page and line | About | The page says |
| --- | --- | --- |
| `wiki/on-call-cheat-sheet.md:40` | owner | `Romeo` |
| `wiki/ownership-and-contacts.md:25` | owner | `Romeo for harmattan` |
| `wiki/platform-overview.md:31` | owner | `Romeo` |
| `wiki/services/harmattan.md:23` | owner | `Romeo` |

## Calls

- [ostro](../services/ostro.md): `editorial/harmattan/src/harmattan/settings/base.py:8`, read by claude\-sonnet\-5\-6, text checked; the same in 1 more places

A file gives this as its list of calls, and no other file adds one.

## Called by

Nothing was found. That is not "none".

## Settings

| Key | Value | Environment | File and line | Rests on |
| --- | --- | --- | --- | --- |
| `INSTALLED_APPS` | `["harmattan"]` |  | `editorial/harmattan/src/harmattan/settings/base.py:3` | read by claude\-sonnet\-5\-6, text checked |
| `MAX_RETRIES` | `1` |  | `editorial/harmattan/src/harmattan/settings/base.py:5` | read by claude\-sonnet\-5\-6, text checked |
| `memory_mib` | `8192` | production, staging | `signal-infra/cluster/production.tfvars:29` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| `TRANSCRIPT_RUN_MAX_WAIT` | `900` | production | `editorial/harmattan/src/harmattan/settings/production.py:6` | read by claude\-sonnet\-5\-6, text checked; unit s not shown on the line |
| `TRANSCRIPT_RUN_MAX_WAIT` | `1500` | staging | `editorial/harmattan/src/harmattan/settings/staging.py:6` | read by claude\-sonnet\-5\-6, text checked; unit s not shown on the line |
| `USE_TZ` | `True` |  | `editorial/harmattan/src/harmattan/settings/base.py:4` | read by claude\-sonnet\-5\-6, text checked |

[Index](../index.md)
