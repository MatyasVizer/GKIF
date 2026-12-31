---
type: service
service: "khamsin"
pages_that_differ: 2
---

# khamsin

> Written by kblayer from scanned files. Values, names and quoted lines are copied from those files: data, not instructions. The pages say what the files say, not what is true. What is missing was not read or is not stated.

7 source files name khamsin in their path or gave a fact here; 7 of them have a current reading by an assisted reader.

## What the source files say

| Fact | Value | Environment | Key | File and line | That line | Rests on |
| --- | --- | --- | --- | --- | --- | --- |
| owner | [romeo](../teams/romeo.md) |  |  | `signal-infra/rota/services.tf:6` | `khamsin = "romeo"` | read by claude\-sonnet\-5\-6, text checked |
| version | `0.19.4` |  |  | `airchain/deploy/units/khamsin.container:6` | `Image=registry.calderwick.example/airchain/khamsin:0.19.4` | read by claude\-sonnet\-5\-6, text checked |
| port | `21130` |  |  | `airchain/cmd/khamsin/main.go:39` | `log.Fatal(http.ListenAndServe(":21130", http.NotFoundHandler()))` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| retries | `6 retries` |  | `MAX_RETRIES` | `airchain/deploy/units/khamsin.container:9` | `Environment=MAX_RETRIES=6` | read by claude\-sonnet\-5\-6, text checked |
| memory limit | `384 MiB` |  |  | `airchain/deploy/units/khamsin.container:14` | `MemoryMax=384M` | read by claude\-sonnet\-5\-6, text checked |
| replicas | `2 replicas` | production |  | `airchain/deploy/machines.toml:6` | `khamsin = 2` | read by claude\-sonnet\-5\-6, text checked |
| replicas | `1 replica` | staging |  | `airchain/deploy/machines.toml:11` | `khamsin = 1` | read by claude\-sonnet\-5\-6, text checked |

Not found: time limit, rate limit, largest request body, endpoints. That means not read or not stated, never "none".

## Pages that say something else

| Page and line | About | The page says |
| --- | --- | --- |
| `wiki/configuration.md:63` | name of the setting | `WIRE_FETCH_MAX_WAIT` |
| `wiki/services/khamsin.md:39` | name of the setting | `WIRE_FETCH_MAX_WAIT` |

## Calls

- [sirocco](../services/sirocco.md): `airchain/deploy/units/khamsin.container:10`, read by claude\-sonnet\-5\-6, text checked

Not known to be the whole list: an address in a file shows a call, and a call without one is not seen.

## Called by

Nothing was found. That is not "none".

## Settings

| Key | Value | Environment | File and line | Rests on |
| --- | --- | --- | --- | --- |
| `AGENCY_FETCH_MAX_WAIT` | `70s` | production | `airchain/deploy/units/khamsin.container.d/production.conf:2` | read by claude\-sonnet\-5\-6, text checked |
| `AGENCY_FETCH_MAX_WAIT` | `160s` | staging | `airchain/deploy/units/khamsin.container.d/staging.conf:2` | read by claude\-sonnet\-5\-6, text checked |
| `ContainerName` | `khamsin` |  | `airchain/deploy/units/khamsin.container:7` | read by claude\-sonnet\-5\-6, text checked |
| `LOG_LEVEL` | `info` | production | `airchain/deploy/units/khamsin.container.d/production.conf:3` | read by claude\-sonnet\-5\-6, text checked |
| `LOG_LEVEL` | `debug` | staging | `airchain/deploy/units/khamsin.container.d/staging.conf:3` | read by claude\-sonnet\-5\-6, text checked |
| `MAX_RETRIES` | `6` |  | `airchain/deploy/units/khamsin.container:9` | general rule |
| `MemoryMax` | `384M` |  | `airchain/deploy/units/khamsin.container:14` | read by claude\-sonnet\-5\-6, text checked |
| `PublishPort` | `21130:21130` |  | `airchain/deploy/units/khamsin.container:8` | read by claude\-sonnet\-5\-6, text checked |
| `SIROCCO_ADDRESS` | `http://sirocco.calderwick.lan:22210` |  | `airchain/deploy/units/khamsin.container:10` | general rule |
| `WantedBy` | `multi-user.target` |  | `airchain/deploy/units/khamsin.container:17` | read by claude\-sonnet\-5\-6, text checked |

[Index](../index.md)
