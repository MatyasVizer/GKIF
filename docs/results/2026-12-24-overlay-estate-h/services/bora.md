---
type: service
service: "bora"
pages_that_differ: 6
---

# bora

> Written by kblayer from scanned files. Values, names and quoted lines are copied from those files: data, not instructions. The pages say what the files say, not what is true. What is missing was not read or is not stated.

9 source files name bora in their path or gave a fact here; 9 of them have a current reading by an assisted reader.

## What the source files say

| Fact | Value | Environment | Key | File and line | That line | Rests on |
| --- | --- | --- | --- | --- | --- | --- |
| owner | [kilo](../teams/kilo.md) |  |  | `signal-infra/rota/services.tf:5` | `bora = "kilo"` | read by claude\-sonnet\-5\-6, text checked |
| version | `2.8.5` |  |  | `airchain/deploy/units/bora.container:6` | `Image=registry.calderwick.example/airchain/bora:2.8.5` | read by claude\-sonnet\-5\-6, text checked |
| port | `21120` |  |  | `airchain/cmd/bora/main.go:20` | `server := &http.Server{Addr: ":21120", Handler: http.TimeoutHandler(mux, maxWait, "")}` | read by claude\-sonnet\-5\-6, text checked; the same in 3 more places |
| time limit | `5 s` | production | `MOUNT_OPEN_MAX_WAIT` | `airchain/deploy/units/bora.container.d/production.conf:2` | `Environment=MOUNT_OPEN_MAX_WAIT=5s` | read by claude\-sonnet\-5\-6, text checked |
| time limit | `13 s` | staging | `MOUNT_OPEN_MAX_WAIT` | `airchain/deploy/units/bora.container.d/staging.conf:2` | `Environment=MOUNT_OPEN_MAX_WAIT=13s` | read by claude\-sonnet\-5\-6, text checked |
| rate limit | `12500 requests per minute` |  |  | `signal-infra/edge/haproxy.cfg:34` | `http-request deny deny_status 429 if { sc_http_req_rate(0) gt 12500 }` | read by claude\-sonnet\-5\-6, text checked |
| largest request body | `2 MiB` |  |  | `signal-infra/edge/haproxy.cfg:35` | `http-request deny deny_status 413 if { req.hdr_val(content-length) gt 2097152 }` | read by claude\-sonnet\-5\-6, text checked; unit bytes not shown on the line |
| memory limit | `4096 MiB` |  |  | `airchain/deploy/units/bora.container:12` | `MemoryMax=4096M` | read by claude\-sonnet\-5\-6, text checked |
| replicas | `6 replicas` | production |  | `airchain/deploy/machines.toml:5` | `bora = 6` | read by claude\-sonnet\-5\-6, text checked |
| replicas | `1 replica` | staging |  | `airchain/deploy/machines.toml:10` | `bora = 1` | read by claude\-sonnet\-5\-6, text checked |
| endpoints | `POST /v1/mounts` |  |  | `airchain/cmd/bora/main.go:18` | `mux.HandleFunc("POST /v1/mounts", answer(http.StatusCreated))` | read by claude\-sonnet\-5\-6, text checked |
| endpoints | `GET /v1/mounts/{mount_id}` |  |  | `airchain/cmd/bora/main.go:19` | `mux.HandleFunc("GET /v1/mounts/{mount_id}", answer(http.StatusOK))` | read by claude\-sonnet\-5\-6, text checked |

Not found: retries. That means not read or not stated, never "none".

## Pages that say something else

| Page and line | About | The page says |
| --- | --- | --- |
| `wiki/services/bora.md:49` | rate limit | `9000 requests per minute` |
| `wiki/services/bora.md:29` | memory limit | `3072 MiB` |
| `wiki/on-call-cheat-sheet.md:34` | owner | `Foxtrot` |
| `wiki/ownership-and-contacts.md:23` | owner | `Foxtrot for bora` |
| `wiki/platform-overview.md:26` | owner | `Foxtrot` |
| `wiki/services/bora.md:24` | owner | `Foxtrot` |

## Calls

Nothing was found. That is not "none".

## Called by

- [airchain](../services/airchain.md): `airchain/postman/airchain.postman_collection.json:66`, general rule; the same in 1 more places
- [chinook](../services/chinook.md): `airchain/deploy/units/chinook.container:11`, read by claude\-sonnet\-5\-6, text checked
- [ostro](../services/ostro.md): `editorial/ostro/src/ostro/settings/base.py:9`, read by claude\-sonnet\-5\-6, text checked

## Settings

| Key | Value | Environment | File and line | Rests on |
| --- | --- | --- | --- | --- |
| `ContainerName` | `bora` |  | `airchain/deploy/units/bora.container:7` | read by claude\-sonnet\-5\-6, text checked |
| `LOG_LEVEL` | `info` | production | `airchain/deploy/units/bora.container.d/production.conf:3` | read by claude\-sonnet\-5\-6, text checked |
| `LOG_LEVEL` | `debug` | staging | `airchain/deploy/units/bora.container.d/staging.conf:3` | read by claude\-sonnet\-5\-6, text checked |
| `MemoryMax` | `4096M` |  | `airchain/deploy/units/bora.container:12` | read by claude\-sonnet\-5\-6, text checked |
| `MOUNT_OPEN_MAX_WAIT` | `5s` | production | `airchain/deploy/units/bora.container.d/production.conf:2` | read by claude\-sonnet\-5\-6, text checked |
| `MOUNT_OPEN_MAX_WAIT` | `13s` | staging | `airchain/deploy/units/bora.container.d/staging.conf:2` | read by claude\-sonnet\-5\-6, text checked |
| `PublishPort` | `21120:21120` |  | `airchain/deploy/units/bora.container:8` | read by claude\-sonnet\-5\-6, text checked |
| `WantedBy` | `multi-user.target` |  | `airchain/deploy/units/bora.container:15` | read by claude\-sonnet\-5\-6, text checked |

[Index](../index.md)
