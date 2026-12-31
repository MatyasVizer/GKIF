# Findings to judge

61 items. A program compared documents with other files and says, for each item, that two places state different things about the same matter. Decide for each whether that is so.

## R01

Claimed difference (stollen, value): `5MB` in the first place; `5 MiB` in the second.

First place, `notebook/src/night/turned-away.md:31` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  28| | panettone | 3MB |
  29| | focaccia | 10MB |
  30| | lavash | 12MB |
  31| | stollen | 5MB |
  32| | challah | 1MB |
  33| | injera | 4MB |
  34| | farinata | 6MB |
```

Second place, `bakehouse/stollen/settings.toml:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/bakehouse`):

```text
   1| [default]
   2| port = 17230
   3| max-body-bytes = 5242880
   4| max-retries = 2
   5| 
   6| [default.services]
```

## R02

Claimed difference (farinata, value): `6MB` in the first place; `6 MiB` in the second.

First place, `notebook/src/night/turned-away.md:34` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  31| | stollen | 5MB |
  32| | challah | 1MB |
  33| | injera | 4MB |
  34| | farinata | 6MB |
  35| | chapati | 7MB |
  36| 
  37| ## Because there is too much of it
```

Second place, `dispatch/farinata/config/production.toml:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/dispatch`):

```text
   1| listen = "0.0.0.0:17460"
   2| crate-scan-timeout = "9s"
   3| body-limit = "6 MiB"
```

## R03

Claimed difference (bannock, value): `2MB` in the first place; `2 MiB` in the second.

First place, `notebook/src/night/turned-away.md:27` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  24| 
  25| | Program | Largest body |
  26| |---|---|
  27| | bannock | 2MB |
  28| | panettone | 3MB |
  29| | focaccia | 10MB |
  30| | lavash | 12MB |
```

Second place, `orders-and-accounts/bannock/src/main/resources/application.properties:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/orders-and-accounts`):

```text
   1| quarkus.application.name=bannock
   2| quarkus.http.port=17110
   3| quarkus.http.limits.max-body-size=2M
   4| 
   5| %production.bannock.order-save-timeout=1600ms
   6| %staging.bannock.order-save-timeout=4200ms
```

## R04

Claimed difference (lavash, value): `12MB` in the first place; `12 MiB` in the second.

First place, `notebook/src/night/turned-away.md:30` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  27| | bannock | 2MB |
  28| | panettone | 3MB |
  29| | focaccia | 10MB |
  30| | lavash | 12MB |
  31| | stollen | 5MB |
  32| | challah | 1MB |
  33| | injera | 4MB |
```

Second place, `bakehouse/lavash/settings.toml:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/bakehouse`):

```text
   1| [default]
   2| port = 17220
   3| max-body-bytes = 12582912
   4| 
   5| [production]
   6| recipe-read-timeout = 3  # seconds
```

## R05

Claimed difference (injera, value): `4MB` in the first place; `4 MiB` in the second.

First place, `notebook/src/night/turned-away.md:33` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  30| | lavash | 12MB |
  31| | stollen | 5MB |
  32| | challah | 1MB |
  33| | injera | 4MB |
  34| | farinata | 6MB |
  35| | chapati | 7MB |
  36| 
```

Second place, `dispatch/injera/config/production.toml:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/dispatch`):

```text
   1| listen = "0.0.0.0:17410"
   2| round-plan-timeout = "16s"
   3| body-limit = "4 MiB"
   4| max-retries = 3
   5| 
   6| [services]
```

## R06

Claimed difference (focaccia, value): `10MB` in the first place; `10 MiB` in the second.

First place, `notebook/src/night/turned-away.md:29` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  26| |---|---|
  27| | bannock | 2MB |
  28| | panettone | 3MB |
  29| | focaccia | 10MB |
  30| | lavash | 12MB |
  31| | stollen | 5MB |
  32| | challah | 1MB |
```

Second place, `bakehouse/focaccia/settings.toml:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/bakehouse`):

```text
   1| [default]
   2| port = 17210
   3| max-body-bytes = 10485760
   4| 
   5| [default.services]
   6| bannock = "http://bannock.wrenbury.internal:17110"
```

## R07

Claimed difference (panettone, value): `3MB` in the first place; `3 MiB` in the second.

First place, `notebook/src/night/turned-away.md:28` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  25| | Program | Largest body |
  26| |---|---|
  27| | bannock | 2MB |
  28| | panettone | 3MB |
  29| | focaccia | 10MB |
  30| | lavash | 12MB |
  31| | stollen | 5MB |
```

Second place, `orders-and-accounts/panettone/src/main/resources/application.properties:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/orders-and-accounts`):

```text
   1| quarkus.application.name=panettone
   2| quarkus.http.port=17120
   3| quarkus.http.limits.max-body-size=3M
   4| 
   5| %production.panettone.statement-run-timeout=17s
   6| %staging.panettone.statement-run-timeout=26s
```

## R08

Claimed difference (challah, value): `1MB` in the first place; `1 MiB` in the second.

First place, `notebook/src/night/turned-away.md:32` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  29| | focaccia | 10MB |
  30| | lavash | 12MB |
  31| | stollen | 5MB |
  32| | challah | 1MB |
  33| | injera | 4MB |
  34| | farinata | 6MB |
  35| | chapati | 7MB |
```

Second place, `bakehouse/challah/settings.toml:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/bakehouse`):

```text
   1| [default]
   2| port = 17240
   3| max-body-bytes = 1048576
   4| max-retries = 0
   5| 
   6| [default.services]
```

## R09

Claimed difference (farinata, port): `17420` in the first place; `17460` in the second.

First place, `wiki/api-reference.md:51` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  48| | [injera](services/injera.md) `:17410` | `POST /v1/delivery-rounds` | Create a round | 201 | yes |
  49| | | `GET /v1/delivery-rounds/{round_no}` | Read a round | 200 | yes |
  50| | | `DELETE /v1/delivery-rounds/{round_no}` | Drop a round | 204 | yes |
  51| | [farinata](services/farinata.md) `:17420` | `POST /v3/crate-scans` | Record a scan | 201 | yes |
  52| | | `GET /v3/crate-scans/{scan_no}` | Read a scan | 200 | yes |
  53| | [chapati](services/chapati.md) `:17510` | `POST /v1/standing-orders` | Create a standing order | 201 | yes |
  54| | | `GET /v1/standing-orders/{standing_order_no}` | Read a standing order | 200 | yes |
```

Second place, `dispatch/farinata/Dockerfile:9` (folder `D:/Development/GKIF/experiments/estate_g/repos/dispatch`):

```text
   6| FROM debian:bookworm-slim
   7| COPY --from=build /src/target/release/farinata /usr/local/bin/farinata
   8| COPY config /etc/farinata
   9| EXPOSE 17460
  10| CMD ["farinata"]
```

## R10

Claimed difference (bannock, endpoint): `POST /v4/shop-orders/{order_no}/cancellation` in the first place; `no POST /v4/shop-orders/{order_no}/cancellation` in the second.

First place, `wiki/faq.md:67` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  64| It is for internal use only and left out on purpose. Inside the network it is at `panettone.wrenbury.internal:17120`.
  65| 
  66| **How do I cancel an order?**
  67| `POST /v4/shop-orders/{order_no}/cancellation` on [bannock](services/bannock.md). Standing orders are different: `DELETE /v1/standing-orders/{standing_order_no}` on [chapati](services/chapati.md).
  68| 
  69| **Which address do I use in staging?**
  70| The same as in production. Names resolve in each environment to its own copies.
```

Second place, `orders-and-accounts/bannock/src/main/resources/META-INF/openapi.yaml:0` (folder `D:/Development/GKIF/experiments/estate_g/repos/orders-and-accounts`):

```text
   1| openapi: 3.1.0
   2| info:
   3|   title: bannock
   4|   summary: Takes the daily orders of the shops and closes the book before the first dough is mixed.
```

## R11

Claimed difference: `40 hours` in the first place; `5 hours` in the second.

First place, `wiki/faq.md:92` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  89| ## Changing things
  90| 
  91| **When may I release?**
  92| In the morning. Staging comes first, then 40 hours in Nantwich alone, then everywhere. See [releases](releases.md).
  93| 
  94| **How do I test ciabatta without staging?**
  95| Compare its new forecast with the old one by hand.
```

Second place, `notebook/src/doing/day-of-an-order.md:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
   1| # The day of an order
   2| 
   3| Shops may order at any time of the day. The order cut-off is 5 hours before the first bake. Whatever comes later is for the next night.
   4| 
   5| The bakehouse can hold the book open for a while, for instance when the telephones were down. The shift leader does this with a key switch, and there is no command for it.
   6| 
```

## R12

Claimed difference (panettone, value): `no retries` in the first place; `2 retries` in the second.

First place, `wiki/lessons-from-incidents.md:38` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  35| | What happened | What we do now |
  36| |---|---|
  37| | Amazon stood still on a bank holiday weekend, and the shops could not even read the notice about it | [chapati](services/chapati.md) runs with an outside host (settled 12 May 2026) |
  38| | A retry gave a village shop two statements for one week, and it paid both | [panettone](services/panettone.md) makes no retries |
  39| | The forecast was allowed to see the stock, and the rye ran out | [ciabatta](services/ciabatta.md) must never call [stollen](services/stollen.md) |
  40| | Somebody ordered eleven tonnes of poppy seed from a laptop | Use the flour from the test silo when trying things out |
  41| 
```

Second place, `orders-and-accounts/panettone/src/main/resources/application.properties:7` (folder `D:/Development/GKIF/experiments/estate_g/repos/orders-and-accounts`):

```text
   4| 
   5| %production.panettone.statement-run-timeout=17s
   6| %staging.panettone.statement-run-timeout=26s
   7| panettone.max-retries=2
   8| 
   9| quarkus.rest-client.bannock.url=http://bannock.wrenbury.internal:17110
  10| quarkus.rest-client.injera.url=http://injera.wrenbury.internal:17410
```

## R13

Claimed difference: `4 MiB` in the first place; `4MB` in the second.

First place, `wiki/limits-and-timeouts.md:62` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  59| | challah | 1 MiB | 1350 | 4 |
  60| | pretzel | job, no API | job, no API | 5 |
  61| | ciabatta | job, no API | job, no API | not set or documented |
  62| | injera | 4 MiB | 240 | 3 |
  63| | farinata | 6 MiB | 1800 | calls nobody |
  64| | chapati | 7 MiB | 3600 | 2 |
  65| 
```

Second place, `notebook/src/night/turned-away.md:33` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  30| | lavash | 12MB |
  31| | stollen | 5MB |
  32| | challah | 1MB |
  33| | injera | 4MB |
  34| | farinata | 6MB |
  35| | chapati | 7MB |
  36| 
```

## R14

Claimed difference: `7 MiB` in the first place; `7MB` in the second.

First place, `wiki/limits-and-timeouts.md:64` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  61| | ciabatta | job, no API | job, no API | not set or documented |
  62| | injera | 4 MiB | 240 | 3 |
  63| | farinata | 6 MiB | 1800 | calls nobody |
  64| | chapati | 7 MiB | 3600 | 2 |
  65| 
  66| - **Too large a body** gets a 413, and the service's log stays empty.
  67| - **Too many requests** get a 429 from the gateway. Wait for the next minute. The gateway counts each client separately, by the `X-Client-Id` header. Calls inside the network do not pass through the gateway and are not counted.
```

Second place, `notebook/src/night/turned-away.md:35` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  32| | challah | 1MB |
  33| | injera | 4MB |
  34| | farinata | 6MB |
  35| | chapati | 7MB |
  36| 
  37| ## Because there is too much of it
  38| 
```

## R15

Claimed difference: `10 MiB` in the first place; `10MB` in the second.

First place, `wiki/limits-and-timeouts.md:56` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  53| |---|---|---|---|
  54| | bannock | 2 MiB | 5200 | 3 |
  55| | panettone | 3 MiB | not on the gateway | 0, on purpose |
  56| | focaccia | 10 MiB | 310 | not set or documented |
  57| | lavash | 12 MiB | 2900 | calls nobody |
  58| | stollen | 5 MiB | 760 | 2 |
  59| | challah | 1 MiB | 1350 | 4 |
```

Second place, `notebook/src/night/turned-away.md:29` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  26| |---|---|
  27| | bannock | 2MB |
  28| | panettone | 3MB |
  29| | focaccia | 10MB |
  30| | lavash | 12MB |
  31| | stollen | 5MB |
  32| | challah | 1MB |
```

## R16

Claimed difference: `2 MiB` in the first place; `2MB` in the second.

First place, `wiki/limits-and-timeouts.md:54` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  51| 
  52| | Service | Largest body | Requests per minute per client | Retries on failed calls |
  53| |---|---|---|---|
  54| | bannock | 2 MiB | 5200 | 3 |
  55| | panettone | 3 MiB | not on the gateway | 0, on purpose |
  56| | focaccia | 10 MiB | 310 | not set or documented |
  57| | lavash | 12 MiB | 2900 | calls nobody |
```

Second place, `notebook/src/night/turned-away.md:27` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  24| 
  25| | Program | Largest body |
  26| |---|---|
  27| | bannock | 2MB |
  28| | panettone | 3MB |
  29| | focaccia | 10MB |
  30| | lavash | 12MB |
```

## R17

Claimed difference: `6 MiB` in the first place; `6MB` in the second.

First place, `wiki/limits-and-timeouts.md:63` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  60| | pretzel | job, no API | job, no API | 5 |
  61| | ciabatta | job, no API | job, no API | not set or documented |
  62| | injera | 4 MiB | 240 | 3 |
  63| | farinata | 6 MiB | 1800 | calls nobody |
  64| | chapati | 7 MiB | 3600 | 2 |
  65| 
  66| - **Too large a body** gets a 413, and the service's log stays empty.
```

Second place, `notebook/src/night/turned-away.md:34` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  31| | stollen | 5MB |
  32| | challah | 1MB |
  33| | injera | 4MB |
  34| | farinata | 6MB |
  35| | chapati | 7MB |
  36| 
  37| ## Because there is too much of it
```

## R18

Claimed difference (injera, value): `28 s` in the first place; `16 s` in the second.

First place, `wiki/on-call-cheat-sheet.md:40` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  37| | `LABEL-504` | [challah](services/challah.md) | 6 s | lavash | Find the printer with the red lamp. Usually paper. |
  38| | `OVEN-504` | [pretzel](services/pretzel.md) | 130 s | focaccia | Send somebody with a thermometer to the oven named; take it out of the round until its gateway has been restarted. |
  39| | `FORECAST-504` | [ciabatta](services/ciabatta.md) | 420 s | bannock, farinata | Leave it until morning. |
  40| | `ROUND-504` | [injera](services/injera.md) | 28 s | bannock, farinata | Give out yesterday's sheets. |
  41| | `CRATE-504` | [farinata](services/farinata.md) | 9 s | nothing below it | Handhelds keep their scans. Loading bay carries on; look at the database. |
  42| | `PAGE-504` | [chapati](services/chapati.md) | 12 s | bannock, challah, panettone | Put up the notice that sends shops to the telephone line. |
  43| 
```

Second place, `dispatch/injera/config/production.toml:2` (folder `D:/Development/GKIF/experiments/estate_g/repos/dispatch`):

```text
   1| listen = "0.0.0.0:17410"
   2| round-plan-timeout = "16s"
   3| body-limit = "4 MiB"
   4| max-retries = 3
   5| 
```

## R19

Claimed difference (ciabatta, owner): `Wye for ciabatta` in the first place; `sq-tamar` in the second.

First place, `wiki/ownership-and-contacts.md:24` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  21| | Squad | In files and the pager | Field | Services |
  22| |---|---|---|---|
  23| | Tamar | `sq-tamar` | What the shops order and what they owe | [bannock](services/bannock.md), [panettone](services/panettone.md) |
  24| | Wye | `sq-wye` | The bakehouse floor, from the plan to the last oven | [focaccia](services/focaccia.md), [pretzel](services/pretzel.md), [ciabatta](services/ciabatta.md) |
  25| | Teme | `sq-teme` | Recipes and everything that goes into them | [lavash](services/lavash.md), [stollen](services/stollen.md), [challah](services/challah.md) |
  26| | Avon | `sq-avon` | Vans, rounds and crates | [injera](services/injera.md), [farinata](services/farinata.md) |
  27| | Nene | `sq-nene` | The pages that shopkeepers see | [chapati](services/chapati.md) |
```

Second place, `notebook/register/programs.csv:5` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
   2| bannock,order office,api,sq-tamar,orders-and-accounts
   3| challah,label printer,api,sq-wye,bakehouse
   4| chapati,shopkeeper portal,api,sq-nene,shopfront
   5| ciabatta,demand forecaster,job,sq-tamar,night-jobs
   6| farinata,crate counter,api,sq-avon,dispatch
   7| focaccia,bake planner,api,sq-wye,bakehouse
   8| injera,round planner,api,sq-avon,dispatch
```

## R20

Claimed difference (challah, owner): `Teme for challah` in the first place; `sq-wye` in the second.

First place, `wiki/ownership-and-contacts.md:25` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  22| |---|---|---|---|
  23| | Tamar | `sq-tamar` | What the shops order and what they owe | [bannock](services/bannock.md), [panettone](services/panettone.md) |
  24| | Wye | `sq-wye` | The bakehouse floor, from the plan to the last oven | [focaccia](services/focaccia.md), [pretzel](services/pretzel.md), [ciabatta](services/ciabatta.md) |
  25| | Teme | `sq-teme` | Recipes and everything that goes into them | [lavash](services/lavash.md), [stollen](services/stollen.md), [challah](services/challah.md) |
  26| | Avon | `sq-avon` | Vans, rounds and crates | [injera](services/injera.md), [farinata](services/farinata.md) |
  27| | Nene | `sq-nene` | The pages that shopkeepers see | [chapati](services/chapati.md) |
  28| 
```

Second place, `notebook/register/programs.csv:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
   1| program,said_aloud,kind,squad,repository
   2| bannock,order office,api,sq-tamar,orders-and-accounts
   3| challah,label printer,api,sq-wye,bakehouse
   4| chapati,shopkeeper portal,api,sq-nene,shopfront
   5| ciabatta,demand forecaster,job,sq-tamar,night-jobs
   6| farinata,crate counter,api,sq-avon,dispatch
```

## R21

Claimed difference (challah, dependencies): `no stollen` in the first place; `stollen` in the second.

First place, `wiki/services/challah.md:49` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  46| 
  47| ## Dependencies
  48| 
  49| - Calls [lavash](lavash.md).
  50| - Called by [chapati](chapati.md).
  51| 
  52| ## When it is in trouble
```

Second place, `bakehouse/challah/settings.toml:8` (folder `D:/Development/GKIF/experiments/estate_g/repos/bakehouse`):

```text
   5| 
   6| [default.services]
   7| lavash = "http://lavash.wrenbury.internal:17220"
   8| stollen = "http://stollen.wrenbury.internal:17230"
   9| 
  10| [production]
  11| label-print-timeout = 6  # seconds
```

## R22

Claimed difference (chapati, dependencies): `challah` in the first place; `no challah` in the second.

First place, `wiki/services/chapati.md:66` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  63| 
  64| ## Dependencies
  65| 
  66| - Calls [bannock](bannock.md), [challah](challah.md) and [panettone](panettone.md).
  67| - No service calls it.
  68| - Must never call [lavash](lavash.md): recipes stay away from anything reachable from the internet.
  69| 
```

Second place, `notebook/src/fits/calls.dot:0` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
   1| digraph calls {
   2|   rankdir = LR;
   3|   node [shape = box, fontname = "Helvetica"];
   4| 
```

## R23

Claimed difference (farinata, value): `512 MiB` in the first place; `1024 MiB` in the second.

First place, `wiki/services/farinata.md:28` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  25| | Repository | `dispatch`, folder `farinata` (Rust, axum) |
  26| | Release | 7.3.3 |
  27| | Address | `farinata.wrenbury.internal:17420` |
  28| | Production | 3 copies, 512 MiB each |
  29| | Staging | 1 copy, 512 MiB |
  30| 
  31| ## Calling it
```

Second place, `dispatch/farinata/cloudformation.yaml:24` (folder `D:/Development/GKIF/experiments/estate_g/repos/dispatch`):

```text
  21|       RequiresCompatibilities:
  22|         - FARGATE
  23|       Cpu: 512
  24|       Memory: 1024
  25|       ContainerDefinitions:
  26|         - Name: farinata
  27|           Image: registry.wrenbury.example/farinata:7.3.3
```

## R24

Claimed difference (farinata, value): `512 MiB` in the first place; `1024 MiB` in the second.

First place, `wiki/services/farinata.md:29` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  26| | Release | 7.3.3 |
  27| | Address | `farinata.wrenbury.internal:17420` |
  28| | Production | 3 copies, 512 MiB each |
  29| | Staging | 1 copy, 512 MiB |
  30| 
  31| ## Calling it
  32| 
```

Second place, `dispatch/farinata/cloudformation.yaml:24` (folder `D:/Development/GKIF/experiments/estate_g/repos/dispatch`):

```text
  21|       RequiresCompatibilities:
  22|         - FARGATE
  23|       Cpu: 512
  24|       Memory: 1024
  25|       ContainerDefinitions:
  26|         - Name: farinata
  27|           Image: registry.wrenbury.example/farinata:7.3.3
```

## R25

Claimed difference (injera, value): `28 s` in the first place; `16 s` in the second.

First place, `wiki/services/injera.md:46` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  43| 
  44| | | |
  45| |---|---|
  46| | Time limit | 28 s in production, 75 s in staging (`round-plan-timeout`) |
  47| | Largest body | 4 MiB |
  48| | Gateway rate limit | 240 requests per minute per client, the lowest of all |
  49| | Retries on failed calls | 3 |
```

Second place, `dispatch/injera/config/production.toml:2` (folder `D:/Development/GKIF/experiments/estate_g/repos/dispatch`):

```text
   1| listen = "0.0.0.0:17410"
   2| round-plan-timeout = "16s"
   3| body-limit = "4 MiB"
   4| max-retries = 3
   5| 
```

## R26

Claimed difference (panettone, value): `44 s` in the first place; `26 s` in the second.

First place, `wiki/services/panettone.md:42` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  39| 
  40| | | |
  41| |---|---|
  42| | Time limit | 17 s in production, 44 s in staging (`statement-run-timeout`) |
  43| | Largest body | 3 MiB |
  44| | Gateway rate limit | none, not on the gateway |
  45| | Retries on failed calls | **0, on purpose** |
```

Second place, `orders-and-accounts/panettone/src/main/resources/application.properties:6` (folder `D:/Development/GKIF/experiments/estate_g/repos/orders-and-accounts`):

```text
   3| quarkus.http.limits.max-body-size=3M
   4| 
   5| %production.panettone.statement-run-timeout=17s
   6| %staging.panettone.statement-run-timeout=26s
   7| panettone.max-retries=2
   8| 
   9| quarkus.rest-client.bannock.url=http://bannock.wrenbury.internal:17110
```

## R27

Claimed difference (panettone, dependencies): `no farinata` in the first place; `farinata` in the second.

First place, `wiki/services/panettone.md:51` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  48| 
  49| ## Dependencies
  50| 
  51| - Calls [bannock](bannock.md) and [injera](injera.md).
  52| - Called by [chapati](chapati.md).
  53| 
  54| ## When it is in trouble
```

Second place, `orders-and-accounts/panettone/src/main/resources/application.properties:11` (folder `D:/Development/GKIF/experiments/estate_g/repos/orders-and-accounts`):

```text
   8| 
   9| quarkus.rest-client.bannock.url=http://bannock.wrenbury.internal:17110
  10| quarkus.rest-client.injera.url=http://injera.wrenbury.internal:17410
  11| quarkus.rest-client.farinata.url=http://farinata.wrenbury.internal:17460
  12| 
  13| quarkus.log.level=INFO
  14| %staging.quarkus.log.level=DEBUG
```

## R28

Claimed difference (stollen, value): `5MB` in the first place; `5 MiB` in the second.

First place, `notebook/src/night/turned-away.md:31` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  28| | panettone | 3MB |
  29| | focaccia | 10MB |
  30| | lavash | 12MB |
  31| | stollen | 5MB |
  32| | challah | 1MB |
  33| | injera | 4MB |
  34| | farinata | 6MB |
```

Second place, `bakehouse/stollen/settings.toml:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/bakehouse`):

```text
   1| [default]
   2| port = 17230
   3| max-body-bytes = 5242880
   4| max-retries = 2
   5| 
   6| [default.services]
```

## R29

Claimed difference (farinata, value): `6MB` in the first place; `6 MiB` in the second.

First place, `notebook/src/night/turned-away.md:34` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  31| | stollen | 5MB |
  32| | challah | 1MB |
  33| | injera | 4MB |
  34| | farinata | 6MB |
  35| | chapati | 7MB |
  36| 
  37| ## Because there is too much of it
```

Second place, `dispatch/farinata/config/production.toml:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/dispatch`):

```text
   1| listen = "0.0.0.0:17460"
   2| crate-scan-timeout = "9s"
   3| body-limit = "6 MiB"
```

## R30

Claimed difference (bannock, value): `2MB` in the first place; `2 MiB` in the second.

First place, `notebook/src/night/turned-away.md:27` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  24| 
  25| | Program | Largest body |
  26| |---|---|
  27| | bannock | 2MB |
  28| | panettone | 3MB |
  29| | focaccia | 10MB |
  30| | lavash | 12MB |
```

Second place, `orders-and-accounts/bannock/src/main/resources/application.properties:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/orders-and-accounts`):

```text
   1| quarkus.application.name=bannock
   2| quarkus.http.port=17110
   3| quarkus.http.limits.max-body-size=2M
   4| 
   5| %production.bannock.order-save-timeout=1600ms
   6| %staging.bannock.order-save-timeout=4200ms
```

## R31

Claimed difference (lavash, value): `12MB` in the first place; `12 MiB` in the second.

First place, `notebook/src/night/turned-away.md:30` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  27| | bannock | 2MB |
  28| | panettone | 3MB |
  29| | focaccia | 10MB |
  30| | lavash | 12MB |
  31| | stollen | 5MB |
  32| | challah | 1MB |
  33| | injera | 4MB |
```

Second place, `bakehouse/lavash/settings.toml:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/bakehouse`):

```text
   1| [default]
   2| port = 17220
   3| max-body-bytes = 12582912
   4| 
   5| [production]
   6| recipe-read-timeout = 3  # seconds
```

## R32

Claimed difference (injera, value): `4MB` in the first place; `4 MiB` in the second.

First place, `notebook/src/night/turned-away.md:33` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  30| | lavash | 12MB |
  31| | stollen | 5MB |
  32| | challah | 1MB |
  33| | injera | 4MB |
  34| | farinata | 6MB |
  35| | chapati | 7MB |
  36| 
```

Second place, `dispatch/injera/config/production.toml:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/dispatch`):

```text
   1| listen = "0.0.0.0:17410"
   2| round-plan-timeout = "16s"
   3| body-limit = "4 MiB"
   4| max-retries = 3
   5| 
   6| [services]
```

## R33

Claimed difference (focaccia, value): `10MB` in the first place; `10 MiB` in the second.

First place, `notebook/src/night/turned-away.md:29` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  26| |---|---|
  27| | bannock | 2MB |
  28| | panettone | 3MB |
  29| | focaccia | 10MB |
  30| | lavash | 12MB |
  31| | stollen | 5MB |
  32| | challah | 1MB |
```

Second place, `bakehouse/focaccia/settings.toml:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/bakehouse`):

```text
   1| [default]
   2| port = 17210
   3| max-body-bytes = 10485760
   4| 
   5| [default.services]
   6| bannock = "http://bannock.wrenbury.internal:17110"
```

## R34

Claimed difference (panettone, value): `3MB` in the first place; `3 MiB` in the second.

First place, `notebook/src/night/turned-away.md:28` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  25| | Program | Largest body |
  26| |---|---|
  27| | bannock | 2MB |
  28| | panettone | 3MB |
  29| | focaccia | 10MB |
  30| | lavash | 12MB |
  31| | stollen | 5MB |
```

Second place, `orders-and-accounts/panettone/src/main/resources/application.properties:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/orders-and-accounts`):

```text
   1| quarkus.application.name=panettone
   2| quarkus.http.port=17120
   3| quarkus.http.limits.max-body-size=3M
   4| 
   5| %production.panettone.statement-run-timeout=17s
   6| %staging.panettone.statement-run-timeout=26s
```

## R35

Claimed difference (challah, value): `1MB` in the first place; `1 MiB` in the second.

First place, `notebook/src/night/turned-away.md:32` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  29| | focaccia | 10MB |
  30| | lavash | 12MB |
  31| | stollen | 5MB |
  32| | challah | 1MB |
  33| | injera | 4MB |
  34| | farinata | 6MB |
  35| | chapati | 7MB |
```

Second place, `bakehouse/challah/settings.toml:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/bakehouse`):

```text
   1| [default]
   2| port = 17240
   3| max-body-bytes = 1048576
   4| max-retries = 0
   5| 
   6| [default.services]
```

## R36

Claimed difference (farinata, port): `17420` in the first place; `17460` in the second.

First place, `wiki/api-reference.md:51` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  48| | [injera](services/injera.md) `:17410` | `POST /v1/delivery-rounds` | Create a round | 201 | yes |
  49| | | `GET /v1/delivery-rounds/{round_no}` | Read a round | 200 | yes |
  50| | | `DELETE /v1/delivery-rounds/{round_no}` | Drop a round | 204 | yes |
  51| | [farinata](services/farinata.md) `:17420` | `POST /v3/crate-scans` | Record a scan | 201 | yes |
  52| | | `GET /v3/crate-scans/{scan_no}` | Read a scan | 200 | yes |
  53| | [chapati](services/chapati.md) `:17510` | `POST /v1/standing-orders` | Create a standing order | 201 | yes |
  54| | | `GET /v1/standing-orders/{standing_order_no}` | Read a standing order | 200 | yes |
```

Second place, `dispatch/farinata/Dockerfile:9` (folder `D:/Development/GKIF/experiments/estate_g/repos/dispatch`):

```text
   6| FROM debian:bookworm-slim
   7| COPY --from=build /src/target/release/farinata /usr/local/bin/farinata
   8| COPY config /etc/farinata
   9| EXPOSE 17460
  10| CMD ["farinata"]
```

## R37

Claimed difference (bannock, endpoint): `POST /v4/shop-orders/{order_no}/cancellation` in the first place; `no POST /v4/shop-orders/{order_no}/cancellation` in the second.

First place, `wiki/faq.md:67` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  64| It is for internal use only and left out on purpose. Inside the network it is at `panettone.wrenbury.internal:17120`.
  65| 
  66| **How do I cancel an order?**
  67| `POST /v4/shop-orders/{order_no}/cancellation` on [bannock](services/bannock.md). Standing orders are different: `DELETE /v1/standing-orders/{standing_order_no}` on [chapati](services/chapati.md).
  68| 
  69| **Which address do I use in staging?**
  70| The same as in production. Names resolve in each environment to its own copies.
```

Second place, `orders-and-accounts/bannock/src/main/resources/META-INF/openapi.yaml:0` (folder `D:/Development/GKIF/experiments/estate_g/repos/orders-and-accounts`):

```text
   1| openapi: 3.1.0
   2| info:
   3|   title: bannock
   4|   summary: Takes the daily orders of the shops and closes the book before the first dough is mixed.
```

## R38

Claimed difference: `40 hours` in the first place; `5 hours` in the second.

First place, `wiki/faq.md:92` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  89| ## Changing things
  90| 
  91| **When may I release?**
  92| In the morning. Staging comes first, then 40 hours in Nantwich alone, then everywhere. See [releases](releases.md).
  93| 
  94| **How do I test ciabatta without staging?**
  95| Compare its new forecast with the old one by hand.
```

Second place, `notebook/src/doing/day-of-an-order.md:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
   1| # The day of an order
   2| 
   3| Shops may order at any time of the day. The order cut-off is 5 hours before the first bake. Whatever comes later is for the next night.
   4| 
   5| The bakehouse can hold the book open for a while, for instance when the telephones were down. The shift leader does this with a key switch, and there is no command for it.
   6| 
```

## R39

Claimed difference (panettone, value): `no retries` in the first place; `2 retries` in the second.

First place, `wiki/lessons-from-incidents.md:38` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  35| | What happened | What we do now |
  36| |---|---|
  37| | Amazon stood still on a bank holiday weekend, and the shops could not even read the notice about it | [chapati](services/chapati.md) runs with an outside host (settled 12 May 2026) |
  38| | A retry gave a village shop two statements for one week, and it paid both | [panettone](services/panettone.md) makes no retries |
  39| | The forecast was allowed to see the stock, and the rye ran out | [ciabatta](services/ciabatta.md) must never call [stollen](services/stollen.md) |
  40| | Somebody ordered eleven tonnes of poppy seed from a laptop | Use the flour from the test silo when trying things out |
  41| 
```

Second place, `orders-and-accounts/panettone/src/main/resources/application.properties:7` (folder `D:/Development/GKIF/experiments/estate_g/repos/orders-and-accounts`):

```text
   4| 
   5| %production.panettone.statement-run-timeout=17s
   6| %staging.panettone.statement-run-timeout=26s
   7| panettone.max-retries=2
   8| 
   9| quarkus.rest-client.bannock.url=http://bannock.wrenbury.internal:17110
  10| quarkus.rest-client.injera.url=http://injera.wrenbury.internal:17410
```

## R40

Claimed difference: `4 MiB` in the first place; `4MB` in the second.

First place, `wiki/limits-and-timeouts.md:62` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  59| | challah | 1 MiB | 1350 | 4 |
  60| | pretzel | job, no API | job, no API | 5 |
  61| | ciabatta | job, no API | job, no API | not set or documented |
  62| | injera | 4 MiB | 240 | 3 |
  63| | farinata | 6 MiB | 1800 | calls nobody |
  64| | chapati | 7 MiB | 3600 | 2 |
  65| 
```

Second place, `notebook/src/night/turned-away.md:33` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  30| | lavash | 12MB |
  31| | stollen | 5MB |
  32| | challah | 1MB |
  33| | injera | 4MB |
  34| | farinata | 6MB |
  35| | chapati | 7MB |
  36| 
```

## R41

Claimed difference: `7 MiB` in the first place; `7MB` in the second.

First place, `wiki/limits-and-timeouts.md:64` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  61| | ciabatta | job, no API | job, no API | not set or documented |
  62| | injera | 4 MiB | 240 | 3 |
  63| | farinata | 6 MiB | 1800 | calls nobody |
  64| | chapati | 7 MiB | 3600 | 2 |
  65| 
  66| - **Too large a body** gets a 413, and the service's log stays empty.
  67| - **Too many requests** get a 429 from the gateway. Wait for the next minute. The gateway counts each client separately, by the `X-Client-Id` header. Calls inside the network do not pass through the gateway and are not counted.
```

Second place, `notebook/src/night/turned-away.md:35` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  32| | challah | 1MB |
  33| | injera | 4MB |
  34| | farinata | 6MB |
  35| | chapati | 7MB |
  36| 
  37| ## Because there is too much of it
  38| 
```

## R42

Claimed difference: `10 MiB` in the first place; `10MB` in the second.

First place, `wiki/limits-and-timeouts.md:56` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  53| |---|---|---|---|
  54| | bannock | 2 MiB | 5200 | 3 |
  55| | panettone | 3 MiB | not on the gateway | 0, on purpose |
  56| | focaccia | 10 MiB | 310 | not set or documented |
  57| | lavash | 12 MiB | 2900 | calls nobody |
  58| | stollen | 5 MiB | 760 | 2 |
  59| | challah | 1 MiB | 1350 | 4 |
```

Second place, `notebook/src/night/turned-away.md:29` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  26| |---|---|
  27| | bannock | 2MB |
  28| | panettone | 3MB |
  29| | focaccia | 10MB |
  30| | lavash | 12MB |
  31| | stollen | 5MB |
  32| | challah | 1MB |
```

## R43

Claimed difference: `2 MiB` in the first place; `2MB` in the second.

First place, `wiki/limits-and-timeouts.md:54` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  51| 
  52| | Service | Largest body | Requests per minute per client | Retries on failed calls |
  53| |---|---|---|---|
  54| | bannock | 2 MiB | 5200 | 3 |
  55| | panettone | 3 MiB | not on the gateway | 0, on purpose |
  56| | focaccia | 10 MiB | 310 | not set or documented |
  57| | lavash | 12 MiB | 2900 | calls nobody |
```

Second place, `notebook/src/night/turned-away.md:27` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  24| 
  25| | Program | Largest body |
  26| |---|---|
  27| | bannock | 2MB |
  28| | panettone | 3MB |
  29| | focaccia | 10MB |
  30| | lavash | 12MB |
```

## R44

Claimed difference: `6 MiB` in the first place; `6MB` in the second.

First place, `wiki/limits-and-timeouts.md:63` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  60| | pretzel | job, no API | job, no API | 5 |
  61| | ciabatta | job, no API | job, no API | not set or documented |
  62| | injera | 4 MiB | 240 | 3 |
  63| | farinata | 6 MiB | 1800 | calls nobody |
  64| | chapati | 7 MiB | 3600 | 2 |
  65| 
  66| - **Too large a body** gets a 413, and the service's log stays empty.
```

Second place, `notebook/src/night/turned-away.md:34` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
  31| | stollen | 5MB |
  32| | challah | 1MB |
  33| | injera | 4MB |
  34| | farinata | 6MB |
  35| | chapati | 7MB |
  36| 
  37| ## Because there is too much of it
```

## R45

Claimed difference (panettone, value): `no retries` in the first place; `2 retries` in the second.

First place, `wiki/limits-and-timeouts.md:68` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  65| 
  66| - **Too large a body** gets a 413, and the service's log stays empty.
  67| - **Too many requests** get a 429 from the gateway. Wait for the next minute. The gateway counts each client separately, by the `X-Client-Id` header. Calls inside the network do not pass through the gateway and are not counted.
  68| - **panettone never retries**, because a second attempt once billed a shop twice.
  69| 
  70| Production and staging have the same body limits and retries.
  71| 
```

Second place, `orders-and-accounts/panettone/src/main/resources/application.properties:7` (folder `D:/Development/GKIF/experiments/estate_g/repos/orders-and-accounts`):

```text
   4| 
   5| %production.panettone.statement-run-timeout=17s
   6| %staging.panettone.statement-run-timeout=26s
   7| panettone.max-retries=2
   8| 
   9| quarkus.rest-client.bannock.url=http://bannock.wrenbury.internal:17110
  10| quarkus.rest-client.injera.url=http://injera.wrenbury.internal:17410
```

## R46

Claimed difference (injera, value): `28 s` in the first place; `16 s` in the second.

First place, `wiki/on-call-cheat-sheet.md:40` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  37| | `LABEL-504` | [challah](services/challah.md) | 6 s | lavash | Find the printer with the red lamp. Usually paper. |
  38| | `OVEN-504` | [pretzel](services/pretzel.md) | 130 s | focaccia | Send somebody with a thermometer to the oven named; take it out of the round until its gateway has been restarted. |
  39| | `FORECAST-504` | [ciabatta](services/ciabatta.md) | 420 s | bannock, farinata | Leave it until morning. |
  40| | `ROUND-504` | [injera](services/injera.md) | 28 s | bannock, farinata | Give out yesterday's sheets. |
  41| | `CRATE-504` | [farinata](services/farinata.md) | 9 s | nothing below it | Handhelds keep their scans. Loading bay carries on; look at the database. |
  42| | `PAGE-504` | [chapati](services/chapati.md) | 12 s | bannock, challah, panettone | Put up the notice that sends shops to the telephone line. |
  43| 
```

Second place, `dispatch/injera/config/production.toml:2` (folder `D:/Development/GKIF/experiments/estate_g/repos/dispatch`):

```text
   1| listen = "0.0.0.0:17410"
   2| round-plan-timeout = "16s"
   3| body-limit = "4 MiB"
   4| max-retries = 3
   5| 
```

## R47

Claimed difference (chapati, dependencies): `challah` in the first place; `no challah` in the second.

First place, `wiki/on-call-cheat-sheet.md:42` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  39| | `FORECAST-504` | [ciabatta](services/ciabatta.md) | 420 s | bannock, farinata | Leave it until morning. |
  40| | `ROUND-504` | [injera](services/injera.md) | 28 s | bannock, farinata | Give out yesterday's sheets. |
  41| | `CRATE-504` | [farinata](services/farinata.md) | 9 s | nothing below it | Handhelds keep their scans. Loading bay carries on; look at the database. |
  42| | `PAGE-504` | [chapati](services/chapati.md) | 12 s | bannock, challah, panettone | Put up the notice that sends shops to the telephone line. |
  43| 
  44| ## Something keeps restarting
  45| 
```

Second place, `notebook/src/fits/calls.dot:0` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
   1| digraph calls {
   2|   rankdir = LR;
   3|   node [shape = box, fontname = "Helvetica"];
   4| 
```

## R48

Claimed difference (ciabatta, owner): `Wye for ciabatta` in the first place; `sq-tamar` in the second.

First place, `wiki/ownership-and-contacts.md:24` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  21| | Squad | In files and the pager | Field | Services |
  22| |---|---|---|---|
  23| | Tamar | `sq-tamar` | What the shops order and what they owe | [bannock](services/bannock.md), [panettone](services/panettone.md) |
  24| | Wye | `sq-wye` | The bakehouse floor, from the plan to the last oven | [focaccia](services/focaccia.md), [pretzel](services/pretzel.md), [ciabatta](services/ciabatta.md) |
  25| | Teme | `sq-teme` | Recipes and everything that goes into them | [lavash](services/lavash.md), [stollen](services/stollen.md), [challah](services/challah.md) |
  26| | Avon | `sq-avon` | Vans, rounds and crates | [injera](services/injera.md), [farinata](services/farinata.md) |
  27| | Nene | `sq-nene` | The pages that shopkeepers see | [chapati](services/chapati.md) |
```

Second place, `notebook/register/programs.csv:5` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
   2| bannock,order office,api,sq-tamar,orders-and-accounts
   3| challah,label printer,api,sq-wye,bakehouse
   4| chapati,shopkeeper portal,api,sq-nene,shopfront
   5| ciabatta,demand forecaster,job,sq-tamar,night-jobs
   6| farinata,crate counter,api,sq-avon,dispatch
   7| focaccia,bake planner,api,sq-wye,bakehouse
   8| injera,round planner,api,sq-avon,dispatch
```

## R49

Claimed difference (challah, owner): `Teme for challah` in the first place; `sq-wye` in the second.

First place, `wiki/ownership-and-contacts.md:25` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  22| |---|---|---|---|
  23| | Tamar | `sq-tamar` | What the shops order and what they owe | [bannock](services/bannock.md), [panettone](services/panettone.md) |
  24| | Wye | `sq-wye` | The bakehouse floor, from the plan to the last oven | [focaccia](services/focaccia.md), [pretzel](services/pretzel.md), [ciabatta](services/ciabatta.md) |
  25| | Teme | `sq-teme` | Recipes and everything that goes into them | [lavash](services/lavash.md), [stollen](services/stollen.md), [challah](services/challah.md) |
  26| | Avon | `sq-avon` | Vans, rounds and crates | [injera](services/injera.md), [farinata](services/farinata.md) |
  27| | Nene | `sq-nene` | The pages that shopkeepers see | [chapati](services/chapati.md) |
  28| 
```

Second place, `notebook/register/programs.csv:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
   1| program,said_aloud,kind,squad,repository
   2| bannock,order office,api,sq-tamar,orders-and-accounts
   3| challah,label printer,api,sq-wye,bakehouse
   4| chapati,shopkeeper portal,api,sq-nene,shopfront
   5| ciabatta,demand forecaster,job,sq-tamar,night-jobs
   6| farinata,crate counter,api,sq-avon,dispatch
```

## R50

Claimed difference (challah, owner): `Teme for challah` in the first place; `sq-wye` in the second.

First place, `wiki/ownership-and-contacts.md:34` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  31| | Repository | Holds | Squad |
  32| |---|---|---|
  33| | `orders-and-accounts` | bannock, panettone | Tamar |
  34| | `bakehouse` | focaccia, lavash, stollen, challah | Teme, but **focaccia is Wye** |
  35| | `night-jobs` | pretzel, ciabatta | Wye |
  36| | `dispatch` | injera, farinata | Avon |
  37| | `shopfront` | chapati | Nene |
```

Second place, `notebook/register/programs.csv:3` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
   1| program,said_aloud,kind,squad,repository
   2| bannock,order office,api,sq-tamar,orders-and-accounts
   3| challah,label printer,api,sq-wye,bakehouse
   4| chapati,shopkeeper portal,api,sq-nene,shopfront
   5| ciabatta,demand forecaster,job,sq-tamar,night-jobs
   6| farinata,crate counter,api,sq-avon,dispatch
```

## R51

Claimed difference (ciabatta, owner): `Wye for ciabatta` in the first place; `sq-tamar` in the second.

First place, `wiki/ownership-and-contacts.md:35` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  32| |---|---|---|
  33| | `orders-and-accounts` | bannock, panettone | Tamar |
  34| | `bakehouse` | focaccia, lavash, stollen, challah | Teme, but **focaccia is Wye** |
  35| | `night-jobs` | pretzel, ciabatta | Wye |
  36| | `dispatch` | injera, farinata | Avon |
  37| | `shopfront` | chapati | Nene |
  38| | `groundworks` | The gateway "and a few things that no squad wanted" | none named |
```

Second place, `notebook/register/programs.csv:5` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
   2| bannock,order office,api,sq-tamar,orders-and-accounts
   3| challah,label printer,api,sq-wye,bakehouse
   4| chapati,shopkeeper portal,api,sq-nene,shopfront
   5| ciabatta,demand forecaster,job,sq-tamar,night-jobs
   6| farinata,crate counter,api,sq-avon,dispatch
   7| focaccia,bake planner,api,sq-wye,bakehouse
   8| injera,round planner,api,sq-avon,dispatch
```

## R52

Claimed difference (bannock, value): `2048 MiB` in the first place; `3072 MiB` in the second.

First place, `wiki/services/bannock.md:31` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  28| | Repository | `orders-and-accounts`, folder `bannock` (Java, Quarkus) |
  29| | Release | 9.4.1 |
  30| | Address | `bannock.wrenbury.internal:17110` |
  31| | Production | 6 copies, 2048 MiB each |
  32| | Staging | 1 copy, 2048 MiB |
  33| 
  34| ## Calling it
```

Second place, `orders-and-accounts/bannock/cloudformation.yaml:24` (folder `D:/Development/GKIF/experiments/estate_g/repos/orders-and-accounts`):

```text
  21|       RequiresCompatibilities:
  22|         - FARGATE
  23|       Cpu: 1024
  24|       Memory: 3072
  25|       ContainerDefinitions:
  26|         - Name: bannock
  27|           Image: registry.wrenbury.example/bannock:9.4.1
```

## R53

Claimed difference (bannock, value): `2048 MiB` in the first place; `3072 MiB` in the second.

First place, `wiki/services/bannock.md:32` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  29| | Release | 9.4.1 |
  30| | Address | `bannock.wrenbury.internal:17110` |
  31| | Production | 6 copies, 2048 MiB each |
  32| | Staging | 1 copy, 2048 MiB |
  33| 
  34| ## Calling it
  35| 
```

Second place, `orders-and-accounts/bannock/cloudformation.yaml:24` (folder `D:/Development/GKIF/experiments/estate_g/repos/orders-and-accounts`):

```text
  21|       RequiresCompatibilities:
  22|         - FARGATE
  23|       Cpu: 1024
  24|       Memory: 3072
  25|       ContainerDefinitions:
  26|         - Name: bannock
  27|           Image: registry.wrenbury.example/bannock:9.4.1
```

## R54

Claimed difference (challah, dependencies): `no stollen` in the first place; `stollen` in the second.

First place, `wiki/services/challah.md:49` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  46| 
  47| ## Dependencies
  48| 
  49| - Calls [lavash](lavash.md).
  50| - Called by [chapati](chapati.md).
  51| 
  52| ## When it is in trouble
```

Second place, `bakehouse/challah/settings.toml:8` (folder `D:/Development/GKIF/experiments/estate_g/repos/bakehouse`):

```text
   5| 
   6| [default.services]
   7| lavash = "http://lavash.wrenbury.internal:17220"
   8| stollen = "http://stollen.wrenbury.internal:17230"
   9| 
  10| [production]
  11| label-print-timeout = 6  # seconds
```

## R55

Claimed difference (chapati, dependencies): `challah` in the first place; `no challah` in the second.

First place, `wiki/services/chapati.md:66` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  63| 
  64| ## Dependencies
  65| 
  66| - Calls [bannock](bannock.md), [challah](challah.md) and [panettone](panettone.md).
  67| - No service calls it.
  68| - Must never call [lavash](lavash.md): recipes stay away from anything reachable from the internet.
  69| 
```

Second place, `notebook/src/fits/calls.dot:0` (folder `D:/Development/GKIF/experiments/estate_g/repos/notebook`):

```text
   1| digraph calls {
   2|   rankdir = LR;
   3|   node [shape = box, fontname = "Helvetica"];
   4| 
```

## R56

Claimed difference (farinata, value): `512 MiB` in the first place; `1024 MiB` in the second.

First place, `wiki/services/farinata.md:28` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  25| | Repository | `dispatch`, folder `farinata` (Rust, axum) |
  26| | Release | 7.3.3 |
  27| | Address | `farinata.wrenbury.internal:17420` |
  28| | Production | 3 copies, 512 MiB each |
  29| | Staging | 1 copy, 512 MiB |
  30| 
  31| ## Calling it
```

Second place, `dispatch/farinata/cloudformation.yaml:24` (folder `D:/Development/GKIF/experiments/estate_g/repos/dispatch`):

```text
  21|       RequiresCompatibilities:
  22|         - FARGATE
  23|       Cpu: 512
  24|       Memory: 1024
  25|       ContainerDefinitions:
  26|         - Name: farinata
  27|           Image: registry.wrenbury.example/farinata:7.3.3
```

## R57

Claimed difference (farinata, value): `512 MiB` in the first place; `1024 MiB` in the second.

First place, `wiki/services/farinata.md:29` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  26| | Release | 7.3.3 |
  27| | Address | `farinata.wrenbury.internal:17420` |
  28| | Production | 3 copies, 512 MiB each |
  29| | Staging | 1 copy, 512 MiB |
  30| 
  31| ## Calling it
  32| 
```

Second place, `dispatch/farinata/cloudformation.yaml:24` (folder `D:/Development/GKIF/experiments/estate_g/repos/dispatch`):

```text
  21|       RequiresCompatibilities:
  22|         - FARGATE
  23|       Cpu: 512
  24|       Memory: 1024
  25|       ContainerDefinitions:
  26|         - Name: farinata
  27|           Image: registry.wrenbury.example/farinata:7.3.3
```

## R58

Claimed difference (injera, value): `28 s` in the first place; `16 s` in the second.

First place, `wiki/services/injera.md:46` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  43| 
  44| | | |
  45| |---|---|
  46| | Time limit | 28 s in production, 75 s in staging (`round-plan-timeout`) |
  47| | Largest body | 4 MiB |
  48| | Gateway rate limit | 240 requests per minute per client, the lowest of all |
  49| | Retries on failed calls | 3 |
```

Second place, `dispatch/injera/config/production.toml:2` (folder `D:/Development/GKIF/experiments/estate_g/repos/dispatch`):

```text
   1| listen = "0.0.0.0:17410"
   2| round-plan-timeout = "16s"
   3| body-limit = "4 MiB"
   4| max-retries = 3
   5| 
```

## R59

Claimed difference (panettone, value): `44 s` in the first place; `26 s` in the second.

First place, `wiki/services/panettone.md:42` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  39| 
  40| | | |
  41| |---|---|
  42| | Time limit | 17 s in production, 44 s in staging (`statement-run-timeout`) |
  43| | Largest body | 3 MiB |
  44| | Gateway rate limit | none, not on the gateway |
  45| | Retries on failed calls | **0, on purpose** |
```

Second place, `orders-and-accounts/panettone/src/main/resources/application.properties:6` (folder `D:/Development/GKIF/experiments/estate_g/repos/orders-and-accounts`):

```text
   3| quarkus.http.limits.max-body-size=3M
   4| 
   5| %production.panettone.statement-run-timeout=17s
   6| %staging.panettone.statement-run-timeout=26s
   7| panettone.max-retries=2
   8| 
   9| quarkus.rest-client.bannock.url=http://bannock.wrenbury.internal:17110
```

## R60

Claimed difference (panettone, dependencies): `no farinata` in the first place; `farinata` in the second.

First place, `wiki/services/panettone.md:51` (folder `D:/Development/kbwork/gate4/g/wiki`):

```text
  48| 
  49| ## Dependencies
  50| 
  51| - Calls [bannock](bannock.md) and [injera](injera.md).
  52| - Called by [chapati](chapati.md).
  53| 
  54| ## When it is in trouble
```

Second place, `orders-and-accounts/panettone/src/main/resources/application.properties:11` (folder `D:/Development/GKIF/experiments/estate_g/repos/orders-and-accounts`):

```text
   8| 
   9| quarkus.rest-client.bannock.url=http://bannock.wrenbury.internal:17110
  10| quarkus.rest-client.injera.url=http://injera.wrenbury.internal:17410
  11| quarkus.rest-client.farinata.url=http://farinata.wrenbury.internal:17460
  12| 
  13| quarkus.log.level=INFO
  14| %staging.quarkus.log.level=DEBUG
```

## R61

Claimed difference (ledgerwriter, dependencies): `no contacts, transactionhistory, userservice` in the first place; `contacts, transactionhistory, userservice` in the second.

First place, `bank-of-anthos/src/ledger/ledgerwriter/README.md:34` (folder `D:/Development/GKIF/bench/data/real3/bank-of-anthos`):

```text
  31| 
  32| - ConfigMap `service-api-config`
  33|   - `BALANCES_API_ADDR`
  34|     - the address and port of the `balancereader` service
  35| 
  36| - ConfigMap `ledger-db-config`:
  37|   - `SPRING_DATASOURCE_URL`
```

Second place, `bank-of-anthos/extras/cloudsql/kubernetes-manifests/config.yaml:32` (folder `D:/Development/GKIF/bench/data/real3/bank-of-anthos`):

```text
  29|   BALANCES_API_ADDR: "balancereader:8080"
  30|   HISTORY_API_ADDR: "transactionhistory:8080"
  31|   CONTACTS_API_ADDR: "contacts:8080"
  32|   USERSERVICE_API_ADDR: "userservice:8080"
  33| ---
  34| apiVersion: v1
  35| kind: ConfigMap
```
