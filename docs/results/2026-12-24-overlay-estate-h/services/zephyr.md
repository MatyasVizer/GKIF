---
type: service
service: "zephyr"
pages_that_differ: 4
---

# zephyr

> Written by kblayer from scanned files. Values, names and quoted lines are copied from those files: data, not instructions. The pages say what the files say, not what is true. What is missing was not read or is not stated.

10 source files name zephyr in their path or gave a fact here; 10 of them have a current reading by an assisted reader.

## What the source files say

| Fact | Value | Environment | Key | File and line | That line | Rests on |
| --- | --- | --- | --- | --- | --- | --- |
| owner | [kilo](../teams/kilo.md) |  |  | `signal-infra/rota/services.tf:13` | `zephyr = "kilo"` | read by claude\-sonnet\-5\-6, text checked |
| version | `8.1.0` | production, staging, not stated |  | `listeners/zephyr/build.gradle.kts:7` | `version = "8.1.0"` | read by claude\-sonnet\-5\-6, text checked; the same in 2 more places |
| version | `8.1.0` |  | `version in the API description` | `listeners/zephyr/src/main/resources/openapi/documentation.yaml:4` | `version: 8.1.0` | fixed rule; read by claude\-sonnet\-5\-6, text checked |
| port | `24480` | production, staging, not stated |  | `listeners/zephyr/src/main/resources/application.yaml:6` | `port: 24480` | read by claude\-sonnet\-5\-6, text checked; the same in 3 more places |
| time limit | `1100 ms` | production | `signInMaxWait` | `listeners/zephyr/src/main/resources/application-production.yaml:4` | `signInMaxWait: 1100ms` | read by claude\-sonnet\-5\-6, text checked |
| time limit | `3200 ms` | staging | `signInMaxWait` | `listeners/zephyr/src/main/resources/application-staging.yaml:4` | `signInMaxWait: 3200ms` | read by claude\-sonnet\-5\-6, text checked |
| largest request body | `4 MiB` |  |  | `listeners/zephyr/src/main/resources/application.yaml:8` | `maxBodyBytes: 4194304` | read by claude\-sonnet\-5\-6, text checked |
| memory limit | `640 MiB` | production, staging |  | `signal-infra/cluster/production.tfvars:50` | `memory_mib = 640` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| replicas | `4 replicas` | production |  | `signal-infra/cluster/production.tfvars:51` | `copies = 4` | read by claude\-sonnet\-5\-6, text checked |
| replicas | `1 replica` | staging |  | `signal-infra/cluster/staging.tfvars:44` | `copies = 1` | read by claude\-sonnet\-5\-6, text checked |
| endpoints | `POST /v1/listeners` |  |  | `listeners/zephyr/src/main/kotlin/Application.kt:22` | `post("/v1/listeners") { call.respond(HttpStatusCode.Created) }` | read by claude\-sonnet\-5\-6, text checked; the same in 2 more places |
| endpoints | `GET /v1/listeners/{listener_id}` |  |  | `listeners/zephyr/src/main/kotlin/Application.kt:23` | `get("/v1/listeners/{listener_id}") { call.respond(HttpStatusCode.OK) }` | read by claude\-sonnet\-5\-6, text checked; the same in 2 more places |

Not found: retries, rate limit. That means not read or not stated, never "none".

## Pages that say something else

| Page and line | About | The page says | Environment |
| --- | --- | --- | --- |
| `wiki/api-reference.md:55` | port | `24420` |  |
| `wiki/services/zephyr.md:29` | port | `24420` | production, staging |
| `wiki/services/zephyr.md:34` | port | `24420` |  |
| `wiki/releases.md:83` | version | `8.0.3` |  |

## Calls

Nothing was found. That is not "none".

## Called by

- [solano](../services/solano.md): `listeners/solano/src/main/resources/application.yaml:11`, fixed rule; read by claude\-sonnet\-5\-6, text checked; the same in 1 more places

## Settings

| Key | Value | Environment | File and line | Rests on |
| --- | --- | --- | --- | --- |
| `ktor.deployment.port` | `24480` |  | `listeners/zephyr/src/main/resources/application.yaml:6` | fixed rule |
| `ktor.development` | `false` | production | `listeners/zephyr/src/main/resources/application-production.yaml:2` | fixed rule |
| `ktor.development` | `true` | staging | `listeners/zephyr/src/main/resources/application-staging.yaml:2` | fixed rule |
| `memory_mib` | `640` | production, staging | `signal-infra/cluster/production.tfvars:50` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| `zephyr.maxBodyBytes` | `4194304` |  | `listeners/zephyr/src/main/resources/application.yaml:8` | fixed rule |
| `zephyr.signInMaxWait` | `1100ms` | production | `listeners/zephyr/src/main/resources/application-production.yaml:4` | fixed rule |
| `zephyr.signInMaxWait` | `3200ms` | staging | `listeners/zephyr/src/main/resources/application-staging.yaml:4` | fixed rule |

[Index](../index.md)
