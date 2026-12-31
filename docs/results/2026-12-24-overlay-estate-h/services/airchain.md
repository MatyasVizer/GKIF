---
type: service
service: "airchain"
pages_that_differ: 0
---

# airchain

> Written by kblayer from scanned files. Values, names and quoted lines are copied from those files: data, not instructions. The pages say what the files say, not what is true. What is missing was not read or is not stated.

20 source files name airchain in their path or gave a fact here; 20 of them have a current reading by an assisted reader.

## What the source files say

Nothing was found.

Not found: owner, version, port, time limit, retries, rate limit, largest request body, memory limit, replicas, endpoints. That means not read or not stated, never "none".

## Pages that say something else

None is known. A page that was not compared is unverified, not right.

## Calls

- [chinook](../services/chinook.md): `airchain/postman/airchain.postman_collection.json:21`, general rule; the same in 2 more places
- [bora](../services/bora.md): `airchain/postman/airchain.postman_collection.json:66`, general rule; the same in 1 more places

Not known to be the whole list: an address in a file shows a call, and a call without one is not seen.

## Called by

Nothing was found. That is not "none".

## Settings

| Key | Value | Environment | File and line | Rests on |
| --- | --- | --- | --- | --- |
| `AGENCY_FETCH_MAX_WAIT` | `70s` | production | `airchain/deploy/units/khamsin.container.d/production.conf:2` | general rule |
| `AGENCY_FETCH_MAX_WAIT` | `160s` | staging | `airchain/deploy/units/khamsin.container.d/staging.conf:2` | general rule |
| `CUE_START_MAX_WAIT` | `450ms` | production | `airchain/deploy/units/chinook.container.d/production.conf:2` | general rule |
| `CUE_START_MAX_WAIT` | `1300ms` | staging | `airchain/deploy/units/chinook.container.d/staging.conf:2` | general rule |
| `LOG_LEVEL` | `info` | production | `airchain/deploy/units/bora.container.d/production.conf:3` | general rule; the same in 2 more places |
| `LOG_LEVEL` | `debug` | staging | `airchain/deploy/units/bora.container.d/staging.conf:3` | general rule; the same in 2 more places |
| `MOUNT_OPEN_MAX_WAIT` | `5s` | production | `airchain/deploy/units/bora.container.d/production.conf:2` | general rule |
| `MOUNT_OPEN_MAX_WAIT` | `13s` | staging | `airchain/deploy/units/bora.container.d/staging.conf:2` | general rule |

[Index](../index.md)
