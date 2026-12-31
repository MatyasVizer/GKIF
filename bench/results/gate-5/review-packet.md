# Findings to judge

22 items. A program compared documents with other files and says, for each item, that two places state different things about the same matter. Decide for each whether that is so.

## R01

Claimed difference (levanter, value): `19000` in the first place; `27000` in the second.

First place, `wiki/configuration.md:68` (folder `D:/Development/kbwork/gate5/h/wiki`):

```text
  65| | [tramontana](services/tramontana.md) | `RECORDING_LOAD_MAX_WAIT` | 7 s | 21 s |
  66| | [ostro](services/ostro.md) | `EPISODE_PUBLISH_MAX_WAIT` | 240 s | 600 s |
  67| | [harmattan](services/harmattan.md) | `TRANSCRIPT_RUN_MAX_WAIT` | 900 s | 1500 s |
  68| | [levanter](services/levanter.md) | `bookingConfirmMaxWait` | `19000` | `50000` |
  69| | [pampero](services/pampero.md) | `royaltyRunMaxWait` | `1800000` | none |
  70| | [zephyr](services/zephyr.md) | `signInMaxWait` | `1100ms` | `3200ms` |
  71| | [solano](services/solano.md) | `screenLoadMaxWait` | `8s` | `25s` |
```

Second place, `commercial/levanter/config/production.json5:3` (folder `D:/Development/GKIF/experiments/estate_h/repos/commercial`):

```text
   1| {
   2|   // milliseconds
   3|   bookingConfirmMaxWait: 27000,
   4|   logLevel: 'info',
   5| }
```

## R02

Claimed difference (levanter, value): `3` in the first place; `0` in the second.

First place, `wiki/configuration.md:81` (folder `D:/Development/kbwork/gate5/h/wiki`):

```text
  78| |---|---|---|
  79| | `MAX_RETRIES` | chinook, khamsin (unit file) | 0, 6 |
  80| | `MAX_RETRIES` | sirocco, ostro, harmattan (`base.py`) | 2, 3, 1 |
  81| | `maxRetries` | levanter, solano | 4, 3 |
  82| | `maxBodyBytes` | zephyr | 4194304 |
  83| | `SIROCCO_ADDRESS`, `BORA_ADDRESS` | chinook; khamsin has only the first | addresses of called services |
  84| | `PROGRAMS` or `programs` | Python, TypeScript and Kotlin services that call others | addresses of called services |
```

Second place, `commercial/levanter/config/default.json5:3` (folder `D:/Development/GKIF/experiments/estate_h/repos/commercial`):

```text
   1| {
   2|   port: 23310,
   3|   maxRetries: 0,
   4|   programs: {
   5|     sirocco: 'http://sirocco.calderwick.lan:22210',
   6|     chinook: 'http://chinook.calderwick.lan:21110',
```

## R03

Claimed difference (chinook, value): `no retries` in the first place; `2 retries` in the second.

First place, `wiki/configuration.md:79` (folder `D:/Development/kbwork/gate5/h/wiki`):

```text
  76| 
  77| | Setting | Where | Value |
  78| |---|---|---|
  79| | `MAX_RETRIES` | chinook, khamsin (unit file) | 0, 6 |
  80| | `MAX_RETRIES` | sirocco, ostro, harmattan (`base.py`) | 2, 3, 1 |
  81| | `maxRetries` | levanter, solano | 4, 3 |
  82| | `maxBodyBytes` | zephyr | 4194304 |
```

Second place, `airchain/deploy/units/chinook.container:9` (folder `D:/Development/GKIF/experiments/estate_h/repos/airchain`):

```text
   6| Image=registry.calderwick.example/airchain/chinook:10.3.2
   7| ContainerName=chinook
   8| PublishPort=21110:21110
   9| Environment=MAX_RETRIES=2
  10| Environment=SIROCCO_ADDRESS=http://sirocco.calderwick.lan:22210
  11| Environment=BORA_ADDRESS=http://bora.calderwick.lan:21120
  12| 
```

## R04

Claimed difference (levanter, value): `4 retries` in the first place; `no retries` in the second.

First place, `wiki/configuration.md:81` (folder `D:/Development/kbwork/gate5/h/wiki`):

```text
  78| |---|---|---|
  79| | `MAX_RETRIES` | chinook, khamsin (unit file) | 0, 6 |
  80| | `MAX_RETRIES` | sirocco, ostro, harmattan (`base.py`) | 2, 3, 1 |
  81| | `maxRetries` | levanter, solano | 4, 3 |
  82| | `maxBodyBytes` | zephyr | 4194304 |
  83| | `SIROCCO_ADDRESS`, `BORA_ADDRESS` | chinook; khamsin has only the first | addresses of called services |
  84| | `PROGRAMS` or `programs` | Python, TypeScript and Kotlin services that call others | addresses of called services |
```

Second place, `commercial/levanter/config/default.json5:3` (folder `D:/Development/GKIF/experiments/estate_h/repos/commercial`):

```text
   1| {
   2|   port: 23310,
   3|   maxRetries: 0,
   4|   programs: {
   5|     sirocco: 'http://sirocco.calderwick.lan:22210',
   6|     chinook: 'http://chinook.calderwick.lan:21110',
```

## R05

Claimed difference (chinook, value): `no retries` in the first place; `2 retries` in the second.

First place, `wiki/limits-and-timeouts.md:46` (folder `D:/Development/kbwork/gate5/h/wiki`):

```text
  43| | [zephyr](services/zephyr.md) | 1100 ms | 3200 ms | makes no calls | `LSN4101` |
  44| | [solano](services/solano.md) | 8 s | 25 s | 3 | `APP4207` |
  45| 
  46| Chinook has no retries on purpose: an item that starts late is worse than one that does not start.
  47| 
  48| A caller can give up before the service it calls does. Solano waits 8 s in production while ostro may work for 240 s, so a slow dependency can show up first as the caller's code.
  49| 
```

Second place, `airchain/deploy/units/chinook.container:9` (folder `D:/Development/GKIF/experiments/estate_h/repos/airchain`):

```text
   6| Image=registry.calderwick.example/airchain/chinook:10.3.2
   7| ContainerName=chinook
   8| PublishPort=21110:21110
   9| Environment=MAX_RETRIES=2
  10| Environment=SIROCCO_ADDRESS=http://sirocco.calderwick.lan:22210
  11| Environment=BORA_ADDRESS=http://bora.calderwick.lan:21120
  12| 
```

## R06

Claimed difference (ostro, value): `240 s` in the first place; `150 s` in the second.

First place, `wiki/limits-and-timeouts.md:48` (folder `D:/Development/kbwork/gate5/h/wiki`):

```text
  45| 
  46| Chinook has no retries on purpose: an item that starts late is worse than one that does not start.
  47| 
  48| A caller can give up before the service it calls does. Solano waits 8 s in production while ostro may work for 240 s, so a slow dependency can show up first as the caller's code.
  49| 
  50| The setting names are under [configuration](configuration.md).
  51| 
```

Second place, `editorial/ostro/src/ostro/settings/production.py:6` (folder `D:/Development/GKIF/experiments/estate_h/repos/editorial`):

```text
   3| from .base import *
   4| 
   5| DEBUG = False
   6| EPISODE_PUBLISH_MAX_WAIT = timedelta(seconds=150)
```

## R07

Claimed difference (solano, dependencies): `ostro` in the first place; `no ostro` in the second.

First place, `wiki/limits-and-timeouts.md:48` (folder `D:/Development/kbwork/gate5/h/wiki`):

```text
  45| 
  46| Chinook has no retries on purpose: an item that starts late is worse than one that does not start.
  47| 
  48| A caller can give up before the service it calls does. Solano waits 8 s in production while ostro may work for 240 s, so a slow dependency can show up first as the caller's code.
  49| 
  50| The setting names are under [configuration](configuration.md).
  51| 
```

Second place, `listeners/solano/src/main/resources/application.yaml:0` (folder `D:/Development/GKIF/experiments/estate_h/repos/listeners`):

```text
   1| ktor:
   2|   application:
   3|     modules:
   4|       - example.calderwick.solano.ApplicationKt.module
```

## R08

Claimed difference (harmattan, owner): `Romeo` in the first place; `tango` in the second.

First place, `wiki/on-call-cheat-sheet.md:40` (folder `D:/Development/kbwork/gate5/h/wiki`):

```text
  37| | `ROY3208` | [pampero](services/pampero.md) | Tango | Not urgent before the tenth. Rerun one station at a time and compare with last month. |
  38| | `WIR1304` | [khamsin](services/khamsin.md) | Romeo | Check the agencies' status pages. The newsroom can use the agency websites. |
  39| | `EPI2309` | [ostro](services/ostro.md) | Romeo | Take the slow directory off the list for the day. |
  40| | `TXT2402` | [harmattan](services/harmattan.md) | Romeo | Move the episode to the end of the queue. |
  41| | `AIR3105` | [levanter](services/levanter.md) | Sierra | Sales writes bookings on paper. Look for a very long campaign in the log. |
  42| | `LSN4101` | [zephyr](services/zephyr.md) | Kilo | The app plays without accounts. Check whether the letter is being sent. |
  43| | `APP4207` | [solano](services/solano.md) | Kilo | Turn on the plain screen in the app's control page. |
```

Second place, `signal-infra/rota/services.tf:10` (folder `D:/Development/GKIF/experiments/estate_h/repos/signal-infra`):

```text
   7|     sirocco    = "foxtrot"
   8|     tramontana = "tango"
   9|     ostro      = "romeo"
  10|     harmattan  = "tango"
  11|     levanter   = "sierra"
  12|     pampero    = "tango"
  13|     zephyr     = "kilo"
```

## R09

Claimed difference (bora, owner): `Foxtrot` in the first place; `kilo` in the second.

First place, `wiki/on-call-cheat-sheet.md:34` (folder `D:/Development/kbwork/gate5/h/wiki`):

```text
  31| | Code | Service | Team | What to do |
  32| |---|---|---|---|
  33| | `CUE1108` | [chinook](services/chinook.md) | Foxtrot | **Urgent.** Presenter goes to the fader and keeps talking. Switch the studio to the spare machine at the rack. Restart nothing while live. |
  34| | `MNT1207` | [bora](services/bora.md) | Foxtrot | Listen on a phone off the office network. If you hear the station, one format is affected and it can wait until morning. |
  35| | `PRG2106` | [sirocco](services/sirocco.md) | Foxtrot | No hurry, studios have the day's schedule on disk. Find whoever is copying a whole season and ask them to stop. |
  36| | `REC2203` | [tramontana](services/tramontana.md) | Tango | Check the disk array. A drive rebuild slows large files and passes by itself. |
  37| | `ROY3208` | [pampero](services/pampero.md) | Tango | Not urgent before the tenth. Rerun one station at a time and compare with last month. |
```

Second place, `signal-infra/rota/services.tf:5` (folder `D:/Development/GKIF/experiments/estate_h/repos/signal-infra`):

```text
   2|   # program = team that gets the call
   3|   rota = {
   4|     chinook    = "foxtrot"
   5|     bora       = "kilo"
   6|     khamsin    = "romeo"
   7|     sirocco    = "foxtrot"
   8|     tramontana = "tango"
```

## R10

Claimed difference (bora, owner): `Foxtrot for bora` in the first place; `kilo` in the second.

First place, `wiki/ownership-and-contacts.md:23` (folder `D:/Development/kbwork/gate5/h/wiki`):

```text
  20| 
  21| | Team | In PagerDuty | Looks after | Services |
  22| |---|---|---|---|
  23| | Foxtrot | `foxtrot` | studio to transmitter, and the schedule | [chinook](services/chinook.md), [bora](services/bora.md), [sirocco](services/sirocco.md) |
  24| | Tango | `tango` | music and royalties | [tramontana](services/tramontana.md), [pampero](services/pampero.md) |
  25| | Romeo | `romeo` | news, podcasts and transcripts | [khamsin](services/khamsin.md), [ostro](services/ostro.md), [harmattan](services/harmattan.md) |
  26| | Sierra | `sierra` | airtime for sale | [levanter](services/levanter.md) |
```

Second place, `signal-infra/rota/services.tf:5` (folder `D:/Development/GKIF/experiments/estate_h/repos/signal-infra`):

```text
   2|   # program = team that gets the call
   3|   rota = {
   4|     chinook    = "foxtrot"
   5|     bora       = "kilo"
   6|     khamsin    = "romeo"
   7|     sirocco    = "foxtrot"
   8|     tramontana = "tango"
```

## R11

Claimed difference (harmattan, owner): `Romeo for harmattan` in the first place; `tango` in the second.

First place, `wiki/ownership-and-contacts.md:25` (folder `D:/Development/kbwork/gate5/h/wiki`):

```text
  22| |---|---|---|---|
  23| | Foxtrot | `foxtrot` | studio to transmitter, and the schedule | [chinook](services/chinook.md), [bora](services/bora.md), [sirocco](services/sirocco.md) |
  24| | Tango | `tango` | music and royalties | [tramontana](services/tramontana.md), [pampero](services/pampero.md) |
  25| | Romeo | `romeo` | news, podcasts and transcripts | [khamsin](services/khamsin.md), [ostro](services/ostro.md), [harmattan](services/harmattan.md) |
  26| | Sierra | `sierra` | airtime for sale | [levanter](services/levanter.md) |
  27| | Kilo | `kilo` | listeners, accounts and the app | [zephyr](services/zephyr.md), [solano](services/solano.md) |
  28| 
```

Second place, `signal-infra/rota/services.tf:10` (folder `D:/Development/GKIF/experiments/estate_h/repos/signal-infra`):

```text
   7|     sirocco    = "foxtrot"
   8|     tramontana = "tango"
   9|     ostro      = "romeo"
  10|     harmattan  = "tango"
  11|     levanter   = "sierra"
  12|     pampero    = "tango"
  13|     zephyr     = "kilo"
```

## R12

Claimed difference (zephyr, value): `8.0.3` in the first place; `8.1.0` in the second.

First place, `wiki/releases.md:83` (folder `D:/Development/kbwork/gate5/h/wiki`):

```text
  80| | chinook | 10.3.2 | | sirocco | 6.1.7 |
  81| | harmattan | 0.11.6 | | solano | 13.5.1 |
  82| | khamsin | 0.19.4 | | tramontana | 4.16.0 |
  83| | levanter | 5.9.2 | | zephyr | 8.0.3 |
  84| | ostro | 3.2.8 | | | |
```

Second place, `signal-infra/cluster/production.tfvars:48` (folder `D:/Development/GKIF/experiments/estate_h/repos/signal-infra`):

```text
  45|   }
  46|   zephyr = {
  47|     image      = "registry.calderwick.example/listeners/zephyr"
  48|     release    = "8.1.0"
  49|     port       = 24480
  50|     memory_mib = 640
  51|     copies     = 4
```

## R13

Claimed difference (tramontana, value): `4.16.0` in the first place; `4.18.0` in the second.

First place, `wiki/releases.md:82` (folder `D:/Development/kbwork/gate5/h/wiki`):

```text
  79| | bora | 2.8.5 | | pampero | 2.4.7 |
  80| | chinook | 10.3.2 | | sirocco | 6.1.7 |
  81| | harmattan | 0.11.6 | | solano | 13.5.1 |
  82| | khamsin | 0.19.4 | | tramontana | 4.16.0 |
  83| | levanter | 5.9.2 | | zephyr | 8.0.3 |
  84| | ostro | 3.2.8 | | | |
```

Second place, `editorial/tramontana/pyproject.toml:3` (folder `D:/Development/GKIF/experiments/estate_h/repos/editorial`):

```text
   1| [project]
   2| name = "tramontana"
   3| version = "4.18.0"
   4| requires-python = ">=3.12"
   5| dependencies = [
   6|     "django>=5.1",
```

## R14

Claimed difference (levanter, value): `19 s` in the first place; `27 s` in the second.

First place, `wiki/services/levanter.md:50` (folder `D:/Development/kbwork/gate5/h/wiki`):

```text
  47| |---|---|---|
  48| | Max wait (`bookingConfirmMaxWait`) | 19 s | 50 s |
  49| 
  50| The setting is in milliseconds: 19000 and 50000.
  51| 
  52| - Retries after a failed call: 4.
  53| - Largest request body: 8 MiB, enough for a finished advertisement in good quality.
```

Second place, `commercial/levanter/config/production.json5:3` (folder `D:/Development/GKIF/experiments/estate_h/repos/commercial`):

```text
   1| {
   2|   // milliseconds
   3|   bookingConfirmMaxWait: 27000,
   4|   logLevel: 'info',
   5| }
```

## R15

Claimed difference (pampero, dependencies): `no ostro` in the first place; `ostro` in the second.

First place, `wiki/services/pampero.md:41` (folder `D:/Development/kbwork/gate5/h/wiki`):

```text
  38| 
  39| ## Dependencies
  40| 
  41| - Calls [chinook](chinook.md) and [tramontana](tramontana.md).
  42| - No other service calls it.
  43| 
  44| ## When it is in trouble
```

Second place, `commercial/pampero/config/default.json5:6` (folder `D:/Development/GKIF/experiments/estate_h/repos/commercial`):

```text
   3|   programs: {
   4|     chinook: 'http://chinook.calderwick.lan:21110',
   5|     tramontana: 'http://tramontana.calderwick.lan:22220',
   6|     ostro: 'http://ostro.calderwick.lan:22230',
   7|   },
   8| }
```

## R16

Claimed difference (solano, dependencies): `ostro` in the first place; `no ostro` in the second.

First place, `wiki/services/solano.md:57` (folder `D:/Development/kbwork/gate5/h/wiki`):

```text
  54| 
  55| ## Dependencies
  56| 
  57| - Calls [sirocco](sirocco.md), [ostro](ostro.md) and [zephyr](zephyr.md).
  58| - No other service calls it; its client is the app.
  59| - It must not call [tramontana](tramontana.md). The music licence does not cover the app, so song titles come from the schedule and there are no covers.
  60| 
```

Second place, `listeners/solano/src/main/resources/application.yaml:0` (folder `D:/Development/GKIF/experiments/estate_h/repos/listeners`):

```text
   1| ktor:
   2|   application:
   3|     modules:
   4|       - example.calderwick.solano.ApplicationKt.module
```

## R17

Claimed difference (zephyr, port): `24420` in the first place; `24480` in the second.

First place, `wiki/services/zephyr.md:34` (folder `D:/Development/kbwork/gate5/h/wiki`):

```text
  31| 
  32| ## Calling it
  33| 
  34| Inside the network only: `http://zephyr.calderwick.lan:24420`. The edge does not route to zephyr, since the accounts are nobody else's business.
  35| 
  36| | Request | Purpose | Success |
  37| |---|---|---|
```

Second place, `signal-infra/cluster/production.tfvars:49` (folder `D:/Development/GKIF/experiments/estate_h/repos/signal-infra`):

```text
  46|   zephyr = {
  47|     image      = "registry.calderwick.example/listeners/zephyr"
  48|     release    = "8.1.0"
  49|     port       = 24480
  50|     memory_mib = 640
  51|     copies     = 4
  52|   }
```

## R18

Claimed difference (podinfo, port): `9899` in the first place; `9797, 9898, 9999` in the second.

First place, `podinfo/charts/podinfo/README.md:123` (folder `D:/Development/GKIF/bench/data/real3/podinfo`):

```text
 120| | `tls.enabled`                                  | `false`                        | Serve HTTPS on a second port with the certificate from `tls.secretName`                             |
 121| | `tls.secretName`                               | `None`                         | `kubernetes.io/tls` Secret with the certificate key pair, reloaded on rotation                      |
 122| | `tls.certPath`                                 | `/data/cert`                   | Path where the certificate key pair is mounted                                                      |
 123| | `tls.port`                                     | `9899`                         | HTTPS port of the container and the Service                                                         |
 124| | `tls.hostPort`                                 | `None`                         | Bind the HTTPS port to this host port                                                               |
 125| | `certificate.create`                           | `false`                        | Create a cert-manager Certificate for `tls.secretName`                                              |
 126| | `certificate.issuerRef.kind`                   | `ClusterIssuer`                | Kind of the cert-manager issuer                                                                     |
```

Second place, `podinfo/kustomize/deployment.yaml:30` (folder `D:/Development/GKIF/bench/data/real3/podinfo`):

```text
  27|         imagePullPolicy: IfNotPresent
  28|         ports:
  29|         - name: http
  30|           containerPort: 9898
  31|           protocol: TCP
  32|         - name: http-metrics
  33|           containerPort: 9797
```

## R19

Claimed difference (frontend, dependencies): `no cache` in the first place; `cache` in the second.

First place, `podinfo/deploy/otel/README.md:11` (folder `D:/Development/GKIF/bench/data/real3/podinfo`):

```text
   8| 
   9| | Service    | Ports                          | Role                                                |
  10| |------------|--------------------------------|-----------------------------------------------------|
  11| | `frontend` | 9898 (HTTP), 9999 (gRPC)       | podinfo, forwards HTTP and gRPC echo to the backend |
  12| | `backend`  | not published                  | podinfo, answers the frontend                       |
  13| | `lgtm`     | 3000 (Grafana)                 | receives OTLP on 4318 from both podinfo instances   |
  14| 
```

Second place, `podinfo/deploy/bases/frontend/deployment.yaml:37` (folder `D:/Development/GKIF/bench/data/real3/podinfo`):

```text
  34|           containerPort: 9797
  35|           protocol: TCP
  36|         command:
  37|         - ./podinfo
  38|         - --port=9898
  39|         - --port-metrics=9797
  40|         - --level=debug
```

## R20

Claimed difference (lgtm, port): `4318` in the first place; `3000` in the second.

First place, `podinfo/deploy/otel/README.md:19` (folder `D:/Development/GKIF/bench/data/real3/podinfo`):

```text
  16| 
  17| ```yaml
  18| OTEL_SERVICE_NAME: frontend
  19| OTEL_EXPORTER_OTLP_ENDPOINT: http://lgtm:4318
  20| OTEL_METRIC_EXPORT_INTERVAL: "10000"
  21| ```
  22| 
```

Second place, `podinfo/deploy/otel/docker-compose.yaml:26` (folder `D:/Development/GKIF/bench/data/real3/podinfo`):

```text
  23|   lgtm:
  24|     image: grafana/otel-lgtm:0.41.1
  25|     ports:
  26|       - "3000:3000"
  27|     volumes:
  28|       - ./grafana-datasources.yaml:/otel-lgtm/grafana/conf/provisioning/datasources/podinfo.yaml:ro
```

## R21

Claimed difference: `503` in the first place; `400` in the second.

First place, `podinfo/docs/migration-v7.md:58` (folder `D:/Development/GKIF/bench/data/real3/podinfo`):

```text
  55| - `--random-delay`, `--random-error` and fault injection skip the probes, `/metrics`, pprof, `/readyz/*`, `/fault_injection/*` and the web UI. An instance with `--random-delay` or `--random-error` no longer fails its own probes. See [faults](api.md#faults).
  56| - Every HTTP error has the JSON body with the `code` and the `message`. Fault injection answers `{"code": 500, "message": "fault injection enabled"}` instead of `{"status": "fault injection enabled"}`. Unrouted paths and methods answer `404` and `405` with JSON instead of the plain text `404 page not found` and an empty body. Random errors, the `503` of `/healthz` and `/readyz`, and the `404` of a missing cache key, which had no body, have one.
  57| - The metrics port serves only `/metrics`, `/healthz`, `/readyz` and pprof. `/debug/vars`, `/debug/requests` and `/debug/events` are gone, and pprof has no `cmdline` on either port.
  58| - `/healthz` on the metrics port reports the pod state instead of always answering 200: it returns 503 with `--unhealthy` and during shutdown. Its body is `{"status": "OK"}` instead of `OK`.
  59| 
  60| ## JWT
  61| 
```

Second place, `podinfo/docs/api.md:34` (folder `D:/Development/GKIF/bench/data/real3/podinfo`):

```text
  31| * `GET /store/{hash}` returns the content of the file /data/hash if it exists
  32| * `GET/HEAD /artifact` returns the files from `--artifact-path` (default `./kustomize`) as a tar.gz, with the sha256 digest in the `X-Artifact-Digest` header
  33| * `GET /ws/echo` echos content via websockets `podcli ws ws://localhost:9898/ws/echo`
  34| * `GET /chunked/{seconds}` uses `transfer-encoding` type `chunked` to give a partial response and then waits for the specified period, which can exceed `--http-server-timeout`; more than 9223372036 seconds returns `400` before any header is sent
  35| * `GET /swagger/` serves the Swagger UI
  36| * `GET/HEAD /swagger.json` returns the Swagger 2.0 spec, used for Linkerd service profiling and Gloo routes discovery
  37| 
```

## R22

Claimed difference (backend, port): `9899` in the first place; `9797, 9898, 9999` in the second.

First place, `podinfo/docs/spiffe.md:35` (folder `D:/Development/GKIF/bench/data/real3/podinfo`):

```text
  32| 
  33| # frontend
  34| podinfo --secure-port=9899 --spiffe-endpoint-socket=unix:///spiffe-workload-api/spire-agent.sock \
  35|   --backend-url=https://backend:9899/api/echo \
  36|   --spiffe-backend-mtls \
  37|   --spiffe-backend-ids=spiffe://example.org/ns/demo/sa/backend
  38| ```
```

Second place, `podinfo/deploy/bases/backend/deployment.yaml:30` (folder `D:/Development/GKIF/bench/data/real3/podinfo`):

```text
  27|         imagePullPolicy: IfNotPresent
  28|         ports:
  29|         - name: http
  30|           containerPort: 9898
  31|           protocol: TCP
  32|         - name: http-metrics
  33|           containerPort: 9797
```
