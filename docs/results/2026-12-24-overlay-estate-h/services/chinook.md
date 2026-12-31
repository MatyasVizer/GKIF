---
type: service
service: "chinook"
pages_that_differ: 6
---

# chinook

> Written by kblayer from scanned files. Values, names and quoted lines are copied from those files: data, not instructions. The pages say what the files say, not what is true. What is missing was not read or is not stated.

9 source files name chinook in their path or gave a fact here; 9 of them have a current reading by an assisted reader.

## What the source files say

| Fact | Value | Environment | Key | File and line | That line | Rests on |
| --- | --- | --- | --- | --- | --- | --- |
| owner | [foxtrot](../teams/foxtrot.md) |  |  | `signal-infra/rota/services.tf:4` | `chinook = "foxtrot"` | read by claude\-sonnet\-5\-6, text checked |
| version | `10.3.2` |  |  | `airchain/deploy/units/chinook.container:6` | `Image=registry.calderwick.example/airchain/chinook:10.3.2` | read by claude\-sonnet\-5\-6, text checked |
| port | `21110` |  |  | `airchain/cmd/chinook/main.go:27` | `server := &http.Server{Addr: ":21110", Handler: http.TimeoutHandler(mux, maxWait, "")}` | read by claude\-sonnet\-5\-6, text checked; the same in 3 more places |
| time limit | `450 ms` | production | `CUE_START_MAX_WAIT` | `airchain/deploy/units/chinook.container.d/production.conf:2` | `Environment=CUE_START_MAX_WAIT=450ms` | read by claude\-sonnet\-5\-6, text checked |
| time limit | `1300 ms` | staging | `CUE_START_MAX_WAIT` | `airchain/deploy/units/chinook.container.d/staging.conf:2` | `Environment=CUE_START_MAX_WAIT=1300ms` | read by claude\-sonnet\-5\-6, text checked |
| retries | `2 retries` |  | `MAX_RETRIES` | `airchain/deploy/units/chinook.container:9` | `Environment=MAX_RETRIES=2` | read by claude\-sonnet\-5\-6, text checked |
| rate limit | `640 requests per minute` |  |  | `signal-infra/edge/haproxy.cfg:27` | `http-request deny deny_status 429 if { sc_http_req_rate(0) gt 640 }` | read by claude\-sonnet\-5\-6, text checked |
| largest request body | `1 MiB` |  |  | `signal-infra/edge/haproxy.cfg:28` | `http-request deny deny_status 413 if { req.hdr_val(content-length) gt 1048576 }` | read by claude\-sonnet\-5\-6, text checked; unit bytes not shown on the line |
| memory limit | `768 MiB` |  |  | `airchain/deploy/units/chinook.container:15` | `MemoryMax=768M` | read by claude\-sonnet\-5\-6, text checked |
| replicas | `4 replicas` | production |  | `airchain/deploy/machines.toml:4` | `chinook = 4` | read by claude\-sonnet\-5\-6, text checked |
| replicas | `1 replica` | staging |  | `airchain/deploy/machines.toml:9` | `chinook = 1` | read by claude\-sonnet\-5\-6, text checked |
| endpoints | `POST /v2/cue-requests` |  |  | `airchain/cmd/chinook/main.go:24` | `mux.HandleFunc("POST /v2/cue-requests", answer(http.StatusCreated))` | read by claude\-sonnet\-5\-6, text checked |
| endpoints | `DELETE /v2/cues/{cue_id}` |  |  | `airchain/cmd/chinook/main.go:26` | `mux.HandleFunc("DELETE /v2/cues/{cue_id}", answer(http.StatusNoContent))` | read by claude\-sonnet\-5\-6, text checked |
| endpoints | `GET /v2/cues/{cue_id}` |  |  | `airchain/cmd/chinook/main.go:25` | `mux.HandleFunc("GET /v2/cues/{cue_id}", answer(http.StatusOK))` | read by claude\-sonnet\-5\-6, text checked |

## Pages that say something else

| Page and line | About | The page says |
| --- | --- | --- |
| `wiki/configuration.md:79` | retries | `no retries` |
| `wiki/limits-and-timeouts.md:34` | retries | `no retries` |
| `wiki/limits-and-timeouts.md:46` | retries | `no retries` |
| `wiki/services/chinook.md:52` | retries | `0` |
| `wiki/api-reference.md:38` | endpoints | `POST /v2/cues` |
| `wiki/services/chinook.md:42` | endpoints | `POST /v2/cues` |

## Calls

- [bora](../services/bora.md): `airchain/deploy/units/chinook.container:11`, read by claude\-sonnet\-5\-6, text checked
- [sirocco](../services/sirocco.md): `airchain/deploy/units/chinook.container:10`, read by claude\-sonnet\-5\-6, text checked

Not known to be the whole list: an address in a file shows a call, and a call without one is not seen.

## Called by

- [airchain](../services/airchain.md): `airchain/postman/airchain.postman_collection.json:21`, general rule; the same in 2 more places
- [levanter](../services/levanter.md): `commercial/levanter/config/default.json5:6`, read by claude\-sonnet\-5\-6, text checked
- [pampero](../services/pampero.md): `commercial/pampero/config/default.json5:4`, read by claude\-sonnet\-5\-6, text checked

## Settings

| Key | Value | Environment | File and line | Rests on |
| --- | --- | --- | --- | --- |
| `BORA_ADDRESS` | `http://bora.calderwick.lan:21120` |  | `airchain/deploy/units/chinook.container:11` | general rule |
| `ContainerName` | `chinook` |  | `airchain/deploy/units/chinook.container:7` | read by claude\-sonnet\-5\-6, text checked |
| `CUE_START_MAX_WAIT` | `450ms` | production | `airchain/deploy/units/chinook.container.d/production.conf:2` | read by claude\-sonnet\-5\-6, text checked |
| `CUE_START_MAX_WAIT` | `1300ms` | staging | `airchain/deploy/units/chinook.container.d/staging.conf:2` | read by claude\-sonnet\-5\-6, text checked |
| `LOG_LEVEL` | `info` | production | `airchain/deploy/units/chinook.container.d/production.conf:3` | read by claude\-sonnet\-5\-6, text checked |
| `LOG_LEVEL` | `debug` | staging | `airchain/deploy/units/chinook.container.d/staging.conf:3` | read by claude\-sonnet\-5\-6, text checked |
| `MAX_RETRIES` | `2` |  | `airchain/deploy/units/chinook.container:9` | general rule |
| `MemoryMax` | `768M` |  | `airchain/deploy/units/chinook.container:15` | read by claude\-sonnet\-5\-6, text checked |
| `PublishPort` | `21110:21110` |  | `airchain/deploy/units/chinook.container:8` | read by claude\-sonnet\-5\-6, text checked |
| `SIROCCO_ADDRESS` | `http://sirocco.calderwick.lan:22210` |  | `airchain/deploy/units/chinook.container:10` | general rule |
| `WantedBy` | `multi-user.target` |  | `airchain/deploy/units/chinook.container:18` | read by claude\-sonnet\-5\-6, text checked |

[Index](../index.md)
