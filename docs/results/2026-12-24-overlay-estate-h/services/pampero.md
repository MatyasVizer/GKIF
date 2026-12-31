---
type: service
service: "pampero"
pages_that_differ: 2
---

# pampero

> Written by kblayer from scanned files. Values, names and quoted lines are copied from those files: data, not instructions. The pages say what the files say, not what is true. What is missing was not read or is not stated.

8 source files name pampero in their path or gave a fact here; 8 of them have a current reading by an assisted reader.

## What the source files say

| Fact | Value | Environment | Key | File and line | That line | Rests on |
| --- | --- | --- | --- | --- | --- | --- |
| owner | [tango](../teams/tango.md) |  |  | `signal-infra/rota/services.tf:12` | `pampero = "tango"` | read by claude\-sonnet\-5\-6, text checked |
| version | `2.4.7` | production, not stated |  | `commercial/pampero/package.json:3` | `"version": "2.4.7",` | fixed rule; read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| port | `23320` | production, not stated |  | `commercial/pampero/config/default.json5:2` | `port: 23320,` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| time limit | `1800 s` | production | `royaltyRunMaxWait` | `commercial/pampero/config/production.json5:3` | `royaltyRunMaxWait: 1800000,` | read by claude\-sonnet\-5\-6, text checked; unit ms not shown on the line |
| memory limit | `5120 MiB` | production |  | `signal-infra/cluster/production.tfvars:43` | `memory_mib = 5120` | read by claude\-sonnet\-5\-6, text checked |
| replicas | `2 replicas` | production |  | `signal-infra/cluster/production.tfvars:44` | `copies = 2` | read by claude\-sonnet\-5\-6, text checked |

Not found: retries, rate limit, largest request body, endpoints. That means not read or not stated, never "none".

## Pages that say something else

| Page and line | About | The page says |
| --- | --- | --- |
| `wiki/service-dependencies.md:32` | calls | `does not name ostro` |
| `wiki/services/pampero.md:41` | calls | `does not name ostro` |

## Calls

- [ostro](../services/ostro.md): `commercial/pampero/config/default.json5:6`, read by claude\-sonnet\-5\-6, text checked; the same in 1 more places
- [tramontana](../services/tramontana.md): `commercial/pampero/config/default.json5:5`, read by claude\-sonnet\-5\-6, text checked; the same in 1 more places
- [chinook](../services/chinook.md): `commercial/pampero/config/default.json5:4`, read by claude\-sonnet\-5\-6, text checked

Not known to be the whole list: an address in a file shows a call, and a call without one is not seen.

## Called by

Nothing was found. That is not "none".

## Settings

| Key | Value | Environment | File and line | Rests on |
| --- | --- | --- | --- | --- |
| `logLevel` | `info` | production | `commercial/pampero/config/production.json5:4` | read by claude\-sonnet\-5\-6, text checked |
| `memory_mib` | `5120` | production | `signal-infra/cluster/production.tfvars:43` | read by claude\-sonnet\-5\-6, text checked |
| `royaltyRunMaxWait` | `1800000` | production | `commercial/pampero/config/production.json5:3` | read by claude\-sonnet\-5\-6, text checked; unit ms not shown on the line |

[Index](../index.md)
