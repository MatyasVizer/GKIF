---
type: service
service: "solano"
pages_that_differ: 6
---

# solano

> Written by kblayer from scanned files. Values, names and quoted lines are copied from those files: data, not instructions. The pages say what the files say, not what is true. What is missing was not read or is not stated.

12 source files name solano in their path or gave a fact here; 12 of them have a current reading by an assisted reader.

## What the source files say

| Fact | Value | Environment | Key | File and line | That line | Rests on |
| --- | --- | --- | --- | --- | --- | --- |
| owner | [kilo](../teams/kilo.md) |  |  | `signal-infra/rota/services.tf:14` | `solano = "kilo"` | read by claude\-sonnet\-5\-6, text checked |
| version | `13.5.1` | production, staging, not stated |  | `listeners/solano/build.gradle.kts:7` | `version = "13.5.1"` | read by claude\-sonnet\-5\-6, text checked; the same in 2 more places |
| version | `13.5.1` |  | `version in the API description` | `listeners/solano/src/main/resources/openapi/documentation.yaml:4` | `version: 13.5.1` | fixed rule; read by claude\-sonnet\-5\-6, text checked |
| port | `24410` | production, staging, not stated |  | `listeners/solano/src/main/resources/application.yaml:6` | `port: 24410` | read by claude\-sonnet\-5\-6, text checked; the same in 4 more places |
| time limit | `8 s` | production | `screenLoadMaxWait` | `listeners/solano/src/main/resources/application-production.yaml:4` | `screenLoadMaxWait: 8s` | read by claude\-sonnet\-5\-6, text checked |
| time limit | `25 s` | staging | `screenLoadMaxWait` | `listeners/solano/src/main/resources/application-staging.yaml:4` | `screenLoadMaxWait: 25s` | read by claude\-sonnet\-5\-6, text checked |
| retries | `3 retries` |  | `maxRetries` | `listeners/solano/src/main/resources/application.yaml:8` | `maxRetries: 3` | read by claude\-sonnet\-5\-6, text checked |
| rate limit | `7500 requests per minute` |  |  | `signal-infra/edge/haproxy.cfg:69` | `http-request deny deny_status 429 if { sc_http_req_rate(0) gt 7500 }` | read by claude\-sonnet\-5\-6, text checked |
| largest request body | `5 MiB` |  |  | `signal-infra/edge/haproxy.cfg:70` | `http-request deny deny_status 413 if { req.hdr_val(content-length) gt 5242880 }` | read by claude\-sonnet\-5\-6, text checked; unit bytes not shown on the line |
| memory limit | `1792 MiB` | production, staging |  | `signal-infra/cluster/production.tfvars:57` | `memory_mib = 1792` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| replicas | `7 replicas` | production |  | `signal-infra/cluster/production.tfvars:58` | `copies = 7` | read by claude\-sonnet\-5\-6, text checked |
| replicas | `1 replica` | staging |  | `signal-infra/cluster/staging.tfvars:51` | `copies = 1` | read by claude\-sonnet\-5\-6, text checked |
| endpoints | `POST /v6/song-requests` |  |  | `listeners/solano/src/main/kotlin/Application.kt:22` | `post("/v6/song-requests") { call.respond(HttpStatusCode.Created) }` | read by claude\-sonnet\-5\-6, text checked; the same in 2 more places |
| endpoints | `GET /v6/song-requests/{request_id}` |  |  | `listeners/solano/src/main/kotlin/Application.kt:23` | `get("/v6/song-requests/{request_id}") { call.respond(HttpStatusCode.OK) }` | read by claude\-sonnet\-5\-6, text checked; the same in 2 more places |

## Pages that say something else

| Page and line | About | The page says |
| --- | --- | --- |
| `wiki/api-reference.md:54` | endpoints | `DELETE /v6/song-requests/{request_id}` |
| `wiki/services/solano.md:40` | endpoints | `DELETE /v6/song-requests/{request_id}` |
| `wiki/services/solano.md:30` | memory limit | `1280 MiB` |
| `wiki/limits-and-timeouts.md:48` | calls | `names ostro` |
| `wiki/service-dependencies.md:33` | calls | `names ostro` |
| `wiki/services/solano.md:57` | calls | `names ostro` |

## Calls

- [sirocco](../services/sirocco.md): `listeners/solano/src/main/resources/application.yaml:10`, fixed rule; read by claude\-sonnet\-5\-6, text checked; the same in 1 more places
- [zephyr](../services/zephyr.md): `listeners/solano/src/main/resources/application.yaml:11`, fixed rule; read by claude\-sonnet\-5\-6, text checked; the same in 1 more places

A file gives this as its list of calls, and no other file adds one.

## Called by

Nothing was found. That is not "none".

## Settings

| Key | Value | Environment | File and line | Rests on |
| --- | --- | --- | --- | --- |
| `ktor.deployment.port` | `24410` |  | `listeners/solano/src/main/resources/application.yaml:6` | fixed rule |
| `ktor.development` | `false` | production | `listeners/solano/src/main/resources/application-production.yaml:2` | fixed rule |
| `ktor.development` | `true` | staging | `listeners/solano/src/main/resources/application-staging.yaml:2` | fixed rule |
| `memory_mib` | `1792` | production, staging | `signal-infra/cluster/production.tfvars:57` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| `solano.maxRetries` | `3` |  | `listeners/solano/src/main/resources/application.yaml:8` | fixed rule |
| `solano.programs.sirocco` | `http://sirocco.calderwick.lan:22210` |  | `listeners/solano/src/main/resources/application.yaml:10` | fixed rule |
| `solano.programs.zephyr` | `http://zephyr.calderwick.lan:24480` |  | `listeners/solano/src/main/resources/application.yaml:11` | fixed rule |
| `solano.screenLoadMaxWait` | `8s` | production | `listeners/solano/src/main/resources/application-production.yaml:4` | fixed rule |
| `solano.screenLoadMaxWait` | `25s` | staging | `listeners/solano/src/main/resources/application-staging.yaml:4` | fixed rule |

[Index](../index.md)
