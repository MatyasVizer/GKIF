---
type: service
service: "levanter"
pages_that_differ: 9
---

# levanter

> Written by kblayer from scanned files. Values, names and quoted lines are copied from those files: data, not instructions. The pages say what the files say, not what is true. What is missing was not read or is not stated.

12 source files name levanter in their path or gave a fact here; 12 of them have a current reading by an assisted reader.

## What the source files say

| Fact | Value | Environment | Key | File and line | That line | Rests on |
| --- | --- | --- | --- | --- | --- | --- |
| owner | [sierra](../teams/sierra.md) |  |  | `signal-infra/rota/services.tf:11` | `levanter = "sierra"` | read by claude\-sonnet\-5\-6, text checked |
| version | `5.9.2` | production, staging, not stated |  | `commercial/levanter/package.json:3` | `"version": "5.9.2",` | fixed rule; read by claude\-sonnet\-5\-6, text checked; the same in 2 more places |
| version | `5.9.2` |  | `version in the API description` | `commercial/levanter/swagger.json:5` | `"version": "5.9.2",` | fixed rule; read by claude\-sonnet\-5\-6, text checked |
| port | `23310` | production, staging, not stated |  | `commercial/levanter/swagger.json:10` | `"url": "http://levanter.calderwick.lan:23310"` | read by claude\-sonnet\-5\-6, text checked; the same in 4 more places |
| time limit | `27 s` | production | `bookingConfirmMaxWait` | `commercial/levanter/config/production.json5:3` | `bookingConfirmMaxWait: 27000,` | read by claude\-sonnet\-5\-6, text checked; unit ms not shown on the line |
| time limit | `50 s` | staging | `bookingConfirmMaxWait` | `commercial/levanter/config/staging.json5:3` | `bookingConfirmMaxWait: 50000,` | read by claude\-sonnet\-5\-6, text checked; unit ms not shown on the line |
| retries | `no retries` |  | `maxRetries` | `commercial/levanter/config/default.json5:3` | `maxRetries: 0,` | read by claude\-sonnet\-5\-6, text checked |
| rate limit | `150 requests per minute` |  |  | `signal-infra/edge/haproxy.cfg:62` | `http-request deny deny_status 429 if { sc_http_req_rate(0) gt 150 }` | read by claude\-sonnet\-5\-6, text checked |
| largest request body | `8 MiB` |  |  | `signal-infra/edge/haproxy.cfg:63` | `http-request deny deny_status 413 if { req.hdr_val(content-length) gt 8388608 }` | read by claude\-sonnet\-5\-6, text checked; unit bytes not shown on the line |
| memory limit | `896 MiB` | production, staging |  | `signal-infra/cluster/production.tfvars:36` | `memory_mib = 896` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |
| replicas | `2 replicas` | production |  | `signal-infra/cluster/production.tfvars:37` | `copies = 2` | read by claude\-sonnet\-5\-6, text checked |
| replicas | `1 replica` | staging |  | `signal-infra/cluster/staging.tfvars:37` | `copies = 1` | read by claude\-sonnet\-5\-6, text checked |
| endpoints | `POST /v4/airtime-bookings` |  |  | `commercial/levanter/swagger.json:14` | `"/v4/airtime-bookings": {` | read by claude\-sonnet\-5\-6, text checked; the same in 2 more places |
| endpoints | `DELETE /v4/airtime-bookings/{booking_id}` |  |  | `commercial/levanter/swagger.json:30` | `"/v4/airtime-bookings/{booking_id}": {` | read by claude\-sonnet\-5\-6, text checked; the same in 2 more places |
| endpoints | `GET /v4/airtime-bookings/{booking_id}` |  |  | `commercial/levanter/swagger.json:30` | `"/v4/airtime-bookings/{booking_id}": {` | read by claude\-sonnet\-5\-6, text checked; the same in 2 more places |

## Pages that say something else

| Page and line | About | The page says | Environment |
| --- | --- | --- | --- |
| `wiki/configuration.md:68` | time limit | `19000` | production |
| `wiki/limits-and-timeouts.md:41` | time limit | `19 s` | production |
| `wiki/services/levanter.md:48` | time limit | `19 s` | production |
| `wiki/services/levanter.md:50` | time limit | `19 s` | production |
| `wiki/configuration.md:81` | retries | `4 retries` |  |
| `wiki/limits-and-timeouts.md:41` | retries | `4 retries` |  |
| `wiki/services/levanter.md:52` | retries | `4 retries` |  |
| `wiki/service-dependencies.md:31` | calls | `does not name chinook` |  |
| `wiki/services/levanter.md:58` | calls | `does not name chinook` |  |

## Calls

- [sirocco](../services/sirocco.md): `commercial/levanter/config/default.json5:5`, read by claude\-sonnet\-5\-6, text checked; the same in 1 more places
- [chinook](../services/chinook.md): `commercial/levanter/config/default.json5:6`, read by claude\-sonnet\-5\-6, text checked

Not known to be the whole list: an address in a file shows a call, and a call without one is not seen.

## Called by

Nothing was found. That is not "none".

## Settings

| Key | Value | Environment | File and line | Rests on |
| --- | --- | --- | --- | --- |
| `bookingConfirmMaxWait` | `27000` | production | `commercial/levanter/config/production.json5:3` | read by claude\-sonnet\-5\-6, text checked; unit ms not shown on the line |
| `bookingConfirmMaxWait` | `50000` | staging | `commercial/levanter/config/staging.json5:3` | read by claude\-sonnet\-5\-6, text checked; unit ms not shown on the line |
| `logLevel` | `info` | production | `commercial/levanter/config/production.json5:4` | read by claude\-sonnet\-5\-6, text checked |
| `logLevel` | `debug` | staging | `commercial/levanter/config/staging.json5:4` | read by claude\-sonnet\-5\-6, text checked |
| `maxRetries` | `0` |  | `commercial/levanter/config/default.json5:3` | read by claude\-sonnet\-5\-6, text checked |
| `memory_mib` | `896` | production, staging | `signal-infra/cluster/production.tfvars:36` | read by claude\-sonnet\-5\-6, text checked; the same in 1 more places |

[Index](../index.md)
