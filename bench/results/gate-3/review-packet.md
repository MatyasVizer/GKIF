# Findings to judge

35 items. A program compared documents with other files and says, for each item, that two places state different things about the same matter. Decide for each whether that is so.

## R01

Claimed difference: `21 seconds` in the first place; `34 s` in the second.

First place, `docs-site/docs/on-call/after-the-hammer.md:14` (folder `D:/Development/GKIF/experiments/estate_f/repos/docs-site`):

```text
  11| 
  12| Production has 2 replicas of hammerbill. Each replica gets 1 GiB of memory and is restarted when it wants more.
  13| 
  14| The time budget of hammerbill is 13 seconds in production and 21 seconds in staging. If the number looks wrong, compare `InvoiceIssueTimeoutSeconds` with what is deployed.
  15| 
  16| `InvoiceBuyerUnknown` is an answer and no failure. Leave it alone.
  17| 
```

Second place, `wiki/services/hammerbill.md:45` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  42| 
  43| ## Limits
  44| 
  45| - **Time budget:** 13 s in production, 34 s in staging (`InvoiceIssueTimeoutSeconds`).
  46| - **Largest body:** 2 MiB.
  47| - **Quota for outside clients:** 680 requests per minute per client.
  48| - **Retries:** up to four after a failed call, with a growing pause between them (`MaxRetries`).
```

## R02

Claimed difference (Sellerpay, value): `no retries` in the first place; `2 retries` in the second.

First place, `wiki/limits-and-timeouts.md:52` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  49| | provena | up to 3 |
  50| | cratework | up to 3 |
  51| | frontroom | up to 2 |
  52| | sellerpay | none, on purpose: a repeated bank transfer could pay twice |
  53| 
  54| Pauses grow between attempts. The sources state no retry behaviour for gavel, lotbook and consigndesk. paddleroll and guideprice call no other service.
  55| 
```

Second place, `settlement/src/Sellerpay/appsettings.Production.json:19` (folder `D:/Development/GKIF/experiments/estate_f/repos/settlement`):

```text
  16|   },
  17|   "Sellerpay": {
  18|     "BankTransferTimeoutSeconds": 48,
  19|     "MaxRetries": 2
  20|   },
  21|   "Upstreams": {
  22|     "Hammerbill": "http://hammerbill.apps.everscombe.example:9070",
```

## R03

Claimed difference (guideprice, value): `24 s` in the first place; `38 s` in the second.

First place, `wiki/on-call.md:46` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  43| |---|---|---|---|---|---|
  44| | `ConsignmentSaveTimedOut` | [consigndesk](services/consigndesk.md) | 16 s | Write the receipt from the green pad; save again in parts | guideprice, lotbook | Umber |
  45| | `RegisterSearchTimedOut` | [provena](services/provena.md) | 95 s | Leave out the register named in the message, for a day at most; do not print the lot until the search is made up | consigndesk, lotbook | Indigo |
  46| | `ComparisonTimedOut` | [guideprice](services/guideprice.md) | 24 s | Narrow the search to a wood or a maker | its own database | Indigo |
  47| | `LotQueryTimedOut` | [lotbook](services/lotbook.md) | 4 s | Ask the photographers to hold their upload until evening | guideprice | Indigo |
  48| 
  49| ### After the hammer
```

Second place, `catalogue/guideprice/src/main/resources/application.yml:16` (folder `D:/Development/GKIF/experiments/estate_f/repos/catalogue`):

```text
  13|     activate:
  14|       on-profile: production
  15| guideprice:
  16|   comparisonTimeoutSeconds: 38
  17| logging:
  18|   level:
  19|     root: info
```

## R04

Claimed difference (provena, value): `95 s` in the first place; `160 s` in the second.

First place, `wiki/on-call.md:45` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  42| | Code | Service | Budget | Do first | Then check | Page |
  43| |---|---|---|---|---|---|
  44| | `ConsignmentSaveTimedOut` | [consigndesk](services/consigndesk.md) | 16 s | Write the receipt from the green pad; save again in parts | guideprice, lotbook | Umber |
  45| | `RegisterSearchTimedOut` | [provena](services/provena.md) | 95 s | Leave out the register named in the message, for a day at most; do not print the lot until the search is made up | consigndesk, lotbook | Indigo |
  46| | `ComparisonTimedOut` | [guideprice](services/guideprice.md) | 24 s | Narrow the search to a wood or a maker | its own database | Indigo |
  47| | `LotQueryTimedOut` | [lotbook](services/lotbook.md) | 4 s | Ask the photographers to hold their upload until evening | guideprice | Indigo |
  48| 
```

Second place, `catalogue/provena/src/main/resources/application.yml:17` (folder `D:/Development/GKIF/experiments/estate_f/repos/catalogue`):

```text
  14|     activate:
  15|       on-profile: production
  16| provena:
  17|   registerSearchTimeoutSeconds: 160
  18| logging:
  19|   level:
  20|     root: info
```

## R05

Claimed difference (consigndesk, value): `16 s` in the first place; `9 s` in the second.

First place, `wiki/on-call.md:44` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  41| 
  42| | Code | Service | Budget | Do first | Then check | Page |
  43| |---|---|---|---|---|---|
  44| | `ConsignmentSaveTimedOut` | [consigndesk](services/consigndesk.md) | 16 s | Write the receipt from the green pad; save again in parts | guideprice, lotbook | Umber |
  45| | `RegisterSearchTimedOut` | [provena](services/provena.md) | 95 s | Leave out the register named in the message, for a day at most; do not print the lot until the search is made up | consigndesk, lotbook | Indigo |
  46| | `ComparisonTimedOut` | [guideprice](services/guideprice.md) | 24 s | Narrow the search to a wood or a maker | its own database | Indigo |
  47| | `LotQueryTimedOut` | [lotbook](services/lotbook.md) | 4 s | Ask the photographers to hold their upload until evening | guideprice | Indigo |
```

Second place, `consignment/consigndesk/src/main/resources/production.conf:7` (folder `D:/Development/GKIF/experiments/estate_f/repos/consignment`):

```text
   4| play.http.parser.maxDiskBuffer = 30M
   5| 
   6| consigndesk {
   7|   consignmentIntakeTimeoutSeconds = 9
   8| }
   9| 
  10| upstreams {
```

## R06

Claimed difference (Wantlist, owner): `Ochre` in the first place; `madder` in the second.

First place, `wiki/overview.md:35` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  32| | | [lotbook](services/lotbook.md) | holds the catalogue | Indigo | 9050 |
  33| | During the sale | [gavel](services/gavel.md) | takes and orders bids | Ochre | 9040 |
  34| | | [paddleroll](services/paddleroll.md) | knows who may bid, and how much | Ochre | 9041 |
  35| | | [wantlist](services/wantlist.md) | alerts collectors to new lots | Ochre | 9042 |
  36| | | [frontroom](services/frontroom.md) | the public website | Madder | 3300 |
  37| | After the hammer | [hammerbill](services/hammerbill.md) | invoices buyers | Viridian | 9070 |
  38| | | [sellerpay](services/sellerpay.md) | pays sellers | Viridian | 9071 |
```

Second place, `bidding/ownership.yml:15` (folder `D:/Development/GKIF/experiments/estate_f/repos/bidding`):

```text
  12|     chat: "#ochre-help"
  13|     purpose: Knows who may bid, up to which sum, and which paddle number they hold today.
  14|   - name: wantlist
  15|     owner: madder
  16|     kind: worker
  17|     chat: "#madder-help"
  18|     purpose: Compares new lots with what collectors told us they are looking for, and writes to them.
```

## R07

Claimed difference (cratework, owner): `Umber` in the first place; `viridian` in the second.

First place, `wiki/overview.md:39` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  36| | | [frontroom](services/frontroom.md) | the public website | Madder | 3300 |
  37| | After the hammer | [hammerbill](services/hammerbill.md) | invoices buyers | Viridian | 9070 |
  38| | | [sellerpay](services/sellerpay.md) | pays sellers | Viridian | 9071 |
  39| | | [cratework](services/cratework.md) | arranges shipping | Umber | 9061 |
  40| 
  41| provena and wantlist are background workers without an API. They run in production only.
  42| 
```

Second place, `consignment/ownership.yml:10` (folder `D:/Development/GKIF/experiments/estate_f/repos/consignment`):

```text
   7|     chat: "#umber-help"
   8|     purpose: Records what a seller hands in, on which terms, and prints the receipt.
   9|   - name: cratework
  10|     owner: viridian
  11|     kind: api
  12|     chat: "#viridian-help"
  13|     purpose: Finds a carrier for sold and unsold objects, orders the crate and prepares the export papers.
```

## R08

Claimed difference (Paddleroll, port): `9041` in the first place; `9047` in the second.

First place, `wiki/overview.md:34` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  31| | | [provena](services/provena.md) | searches stolen-art registers | Indigo | 9052 |
  32| | | [lotbook](services/lotbook.md) | holds the catalogue | Indigo | 9050 |
  33| | During the sale | [gavel](services/gavel.md) | takes and orders bids | Ochre | 9040 |
  34| | | [paddleroll](services/paddleroll.md) | knows who may bid, and how much | Ochre | 9041 |
  35| | | [wantlist](services/wantlist.md) | alerts collectors to new lots | Ochre | 9042 |
  36| | | [frontroom](services/frontroom.md) | the public website | Madder | 3300 |
  37| | After the hammer | [hammerbill](services/hammerbill.md) | invoices buyers | Viridian | 9070 |
```

Second place, `bidding/infra/paddleroll.production.bicepparam:6` (folder `D:/Development/GKIF/experiments/estate_f/repos/bidding`):

```text
   3| param name = 'paddleroll'
   4| param containerEnvironment = 'everscombe-production'
   5| param image = 'everscombe.azurecr.example/paddleroll:5.3.2'
   6| param targetPort = 9047
   7| param replicas = 3
   8| param cpu = '0.5'
   9| param memory = '1Gi'
```

## R09

Claimed difference (cratework, owner): `Umber for cratework` in the first place; `viridian` in the second.

First place, `wiki/ownership.md:30` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  27| |---|---|---|---|
  28| | Ochre | everything while a sale is running | [gavel](services/gavel.md), [paddleroll](services/paddleroll.md), [wantlist](services/wantlist.md) | `#ochre-help` |
  29| | Indigo | descriptions, photographs, estimates | [lotbook](services/lotbook.md), [guideprice](services/guideprice.md), [provena](services/provena.md) | `#indigo-help` |
  30| | Umber | objects entering and leaving the building | [consigndesk](services/consigndesk.md), [cratework](services/cratework.md) | `#umber-help` |
  31| | Viridian | money from buyers and to sellers | [hammerbill](services/hammerbill.md), [sellerpay](services/sellerpay.md) | `#viridian-help` |
  32| | Madder | what the public sees | [frontroom](services/frontroom.md) | `#madder-help` |
  33| 
```

Second place, `consignment/ownership.yml:10` (folder `D:/Development/GKIF/experiments/estate_f/repos/consignment`):

```text
   7|     chat: "#umber-help"
   8|     purpose: Records what a seller hands in, on which terms, and prints the receipt.
   9|   - name: cratework
  10|     owner: viridian
  11|     kind: api
  12|     chat: "#viridian-help"
  13|     purpose: Finds a carrier for sold and unsold objects, orders the crate and prepares the export papers.
```

## R10

Claimed difference (Wantlist, owner): `Ochre for Wantlist` in the first place; `madder` in the second.

First place, `wiki/ownership.md:28` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  25| 
  26| | Team | Looks after | Services | Chat |
  27| |---|---|---|---|
  28| | Ochre | everything while a sale is running | [gavel](services/gavel.md), [paddleroll](services/paddleroll.md), [wantlist](services/wantlist.md) | `#ochre-help` |
  29| | Indigo | descriptions, photographs, estimates | [lotbook](services/lotbook.md), [guideprice](services/guideprice.md), [provena](services/provena.md) | `#indigo-help` |
  30| | Umber | objects entering and leaving the building | [consigndesk](services/consigndesk.md), [cratework](services/cratework.md) | `#umber-help` |
  31| | Viridian | money from buyers and to sellers | [hammerbill](services/hammerbill.md), [sellerpay](services/sellerpay.md) | `#viridian-help` |
```

Second place, `bidding/ownership.yml:15` (folder `D:/Development/GKIF/experiments/estate_f/repos/bidding`):

```text
  12|     chat: "#ochre-help"
  13|     purpose: Knows who may bid, up to which sum, and which paddle number they hold today.
  14|   - name: wantlist
  15|     owner: madder
  16|     kind: worker
  17|     chat: "#madder-help"
  18|     purpose: Compares new lots with what collectors told us they are looking for, and writes to them.
```

## R11

Claimed difference (Paddleroll, value): `2.6.4` in the first place; `5.3.2` in the second.

First place, `wiki/releases.md:61` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  58| | Service | Version | Service | Version |
  59| |---|---|---|---|
  60| | gavel | 11.2.4 | consigndesk | 4.9.1 |
  61| | paddleroll | 5.3.2 | cratework | 2.6.4 |
  62| | wantlist | 0.8.6 | hammerbill | 8.1.0 |
  63| | lotbook | 7.0.5 | sellerpay | 2.9.7 |
  64| | guideprice | 3.15.1 | frontroom | 21.4.3 |
```

Second place, `bidding/infra/paddleroll.production.bicepparam:5` (folder `D:/Development/GKIF/experiments/estate_f/repos/bidding`):

```text
   2| 
   3| param name = 'paddleroll'
   4| param containerEnvironment = 'everscombe-production'
   5| param image = 'everscombe.azurecr.example/paddleroll:5.3.2'
   6| param targetPort = 9047
   7| param replicas = 3
   8| param cpu = '0.5'
```

## R12

Claimed difference (guideprice, value): `21.4.3` in the first place; `3.15.1` in the second.

First place, `wiki/releases.md:64` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  61| | paddleroll | 5.3.2 | cratework | 2.6.4 |
  62| | wantlist | 0.8.6 | hammerbill | 8.1.0 |
  63| | lotbook | 7.0.5 | sellerpay | 2.9.7 |
  64| | guideprice | 3.15.1 | frontroom | 21.4.3 |
  65| | provena | 0.27.0 | | |
  66| 
  67| See also: [configuration](configuration.md), [on-call cheat sheet](on-call.md#before-a-sale).
```

Second place, `catalogue/guideprice/pom.xml:11` (folder `D:/Development/GKIF/experiments/estate_f/repos/catalogue`):

```text
   8|   </parent>
   9|   <groupId>example.everscombe</groupId>
  10|   <artifactId>guideprice</artifactId>
  11|   <version>3.15.1</version>
  12|   <properties>
  13|     <java.version>21</java.version>
  14|   </properties>
```

## R13

Claimed difference (lotbook, value): `2.9.7` in the first place; `7.0.5` in the second.

First place, `wiki/releases.md:63` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  60| | gavel | 11.2.4 | consigndesk | 4.9.1 |
  61| | paddleroll | 5.3.2 | cratework | 2.6.4 |
  62| | wantlist | 0.8.6 | hammerbill | 8.1.0 |
  63| | lotbook | 7.0.5 | sellerpay | 2.9.7 |
  64| | guideprice | 3.15.1 | frontroom | 21.4.3 |
  65| | provena | 0.27.0 | | |
  66| 
```

Second place, `catalogue/lotbook/pom.xml:11` (folder `D:/Development/GKIF/experiments/estate_f/repos/catalogue`):

```text
   8|   </parent>
   9|   <groupId>example.everscombe</groupId>
  10|   <artifactId>lotbook</artifactId>
  11|   <version>7.0.5</version>
  12|   <properties>
  13|     <java.version>21</java.version>
  14|   </properties>
```

## R14

Claimed difference (Wantlist, value): `8.1.0` in the first place; `0.8.6` in the second.

First place, `wiki/releases.md:62` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  59| |---|---|---|---|
  60| | gavel | 11.2.4 | consigndesk | 4.9.1 |
  61| | paddleroll | 5.3.2 | cratework | 2.6.4 |
  62| | wantlist | 0.8.6 | hammerbill | 8.1.0 |
  63| | lotbook | 7.0.5 | sellerpay | 2.9.7 |
  64| | guideprice | 3.15.1 | frontroom | 21.4.3 |
  65| | provena | 0.27.0 | | |
```

Second place, `bidding/infra/wantlist.production.bicepparam:5` (folder `D:/Development/GKIF/experiments/estate_f/repos/bidding`):

```text
   2| 
   3| param name = 'wantlist'
   4| param containerEnvironment = 'everscombe-production'
   5| param image = 'everscombe.azurecr.example/wantlist:0.8.6'
   6| param targetPort = 9042
   7| param replicas = 2
   8| param cpu = '0.25'
```

## R15

Claimed difference: `21.4.3` in the first place; `v4` in the second.

First place, `wiki/services/frontroom.md:27` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  24| | | |
  25| |---|---|
  26| | Owner | Madder, `#madder-help` |
  27| | Version | 21.4.3 (TypeScript, Fastify, React) |
  28| | Repository | `frontroom` |
  29| | Address | `http://frontroom.apps.everscombe.example:3300` |
  30| | Production | 6 replicas on Fly.io, 2 shared CPUs and 1 GiB each |
```

Second place, `wiki/configuration.md:72` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  69| 
  70| ## Deployment files
  71| 
  72| - **Azure:** `*.production.bicepparam` and `*.staging.bicepparam` in the repository's or service's `infra/` folder set image, port, replicas, CPU, memory and environment variables. They use version `v4` of the shared module `bicep/container-app`, which lives in `cloud`. The module sets minimum and maximum replicas to the same number.
  73| - **Fly.io:** `fly.production.toml` and `fly.staging.toml` in `frontroom`.
  74| 
  75| ## API Management policies
```

## R16

Claimed difference (provena, value): `95 s` in the first place; `160 s` in the second.

First place, `wiki/services/provena.md:35` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  32| 
  33| ## Limits
  34| 
  35| - **Time budget:** 95 s (`registerSearchTimeoutSeconds`).
  36| - **Retries:** up to three after a failed call, with a growing pause between them (`maxRetries`).
  37| - **Body size and quota:** not applicable.
  38| 
```

Second place, `catalogue/provena/src/main/resources/application.yml:17` (folder `D:/Development/GKIF/experiments/estate_f/repos/catalogue`):

```text
  14|     activate:
  15|       on-profile: production
  16| provena:
  17|   registerSearchTimeoutSeconds: 160
  18| logging:
  19|   level:
  20|     root: info
```

## R17

Claimed difference: `21 seconds` in the first place; `34 s` in the second.

First place, `docs-site/docs/on-call/after-the-hammer.md:14` (folder `D:/Development/GKIF/experiments/estate_f/repos/docs-site`):

```text
  11| 
  12| Production has 2 replicas of hammerbill. Each replica gets 1 GiB of memory and is restarted when it wants more.
  13| 
  14| The time budget of hammerbill is 13 seconds in production and 21 seconds in staging. If the number looks wrong, compare `InvoiceIssueTimeoutSeconds` with what is deployed.
  15| 
  16| `InvoiceBuyerUnknown` is an answer and no failure. Leave it alone.
  17| 
```

Second place, `wiki/services/hammerbill.md:45` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  42| 
  43| ## Limits
  44| 
  45| - **Time budget:** 13 s in production, 34 s in staging (`InvoiceIssueTimeoutSeconds`).
  46| - **Largest body:** 2 MiB.
  47| - **Quota for outside clients:** 680 requests per minute per client.
  48| - **Retries:** up to four after a failed call, with a growing pause between them (`MaxRetries`).
```

## R18

Claimed difference (Sellerpay, value): `no retries` in the first place; `2 retries` in the second.

First place, `wiki/limits-and-timeouts.md:52` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  49| | provena | up to 3 |
  50| | cratework | up to 3 |
  51| | frontroom | up to 2 |
  52| | sellerpay | none, on purpose: a repeated bank transfer could pay twice |
  53| 
  54| Pauses grow between attempts. The sources state no retry behaviour for gavel, lotbook and consigndesk. paddleroll and guideprice call no other service.
  55| 
```

Second place, `settlement/src/Sellerpay/appsettings.Production.json:19` (folder `D:/Development/GKIF/experiments/estate_f/repos/settlement`):

```text
  16|   },
  17|   "Sellerpay": {
  18|     "BankTransferTimeoutSeconds": 48,
  19|     "MaxRetries": 2
  20|   },
  21|   "Upstreams": {
  22|     "Hammerbill": "http://hammerbill.apps.everscombe.example:9070",
```

## R19

Claimed difference (guideprice, value): `24 s` in the first place; `38 s` in the second.

First place, `wiki/on-call.md:46` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  43| |---|---|---|---|---|---|
  44| | `ConsignmentSaveTimedOut` | [consigndesk](services/consigndesk.md) | 16 s | Write the receipt from the green pad; save again in parts | guideprice, lotbook | Umber |
  45| | `RegisterSearchTimedOut` | [provena](services/provena.md) | 95 s | Leave out the register named in the message, for a day at most; do not print the lot until the search is made up | consigndesk, lotbook | Indigo |
  46| | `ComparisonTimedOut` | [guideprice](services/guideprice.md) | 24 s | Narrow the search to a wood or a maker | its own database | Indigo |
  47| | `LotQueryTimedOut` | [lotbook](services/lotbook.md) | 4 s | Ask the photographers to hold their upload until evening | guideprice | Indigo |
  48| 
  49| ### After the hammer
```

Second place, `catalogue/guideprice/src/main/resources/application.yml:16` (folder `D:/Development/GKIF/experiments/estate_f/repos/catalogue`):

```text
  13|     activate:
  14|       on-profile: production
  15| guideprice:
  16|   comparisonTimeoutSeconds: 38
  17| logging:
  18|   level:
  19|     root: info
```

## R20

Claimed difference (provena, value): `95 s` in the first place; `160 s` in the second.

First place, `wiki/on-call.md:45` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  42| | Code | Service | Budget | Do first | Then check | Page |
  43| |---|---|---|---|---|---|
  44| | `ConsignmentSaveTimedOut` | [consigndesk](services/consigndesk.md) | 16 s | Write the receipt from the green pad; save again in parts | guideprice, lotbook | Umber |
  45| | `RegisterSearchTimedOut` | [provena](services/provena.md) | 95 s | Leave out the register named in the message, for a day at most; do not print the lot until the search is made up | consigndesk, lotbook | Indigo |
  46| | `ComparisonTimedOut` | [guideprice](services/guideprice.md) | 24 s | Narrow the search to a wood or a maker | its own database | Indigo |
  47| | `LotQueryTimedOut` | [lotbook](services/lotbook.md) | 4 s | Ask the photographers to hold their upload until evening | guideprice | Indigo |
  48| 
```

Second place, `catalogue/provena/src/main/resources/application.yml:17` (folder `D:/Development/GKIF/experiments/estate_f/repos/catalogue`):

```text
  14|     activate:
  15|       on-profile: production
  16| provena:
  17|   registerSearchTimeoutSeconds: 160
  18| logging:
  19|   level:
  20|     root: info
```

## R21

Claimed difference (consigndesk, value): `16 s` in the first place; `9 s` in the second.

First place, `wiki/on-call.md:44` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  41| 
  42| | Code | Service | Budget | Do first | Then check | Page |
  43| |---|---|---|---|---|---|
  44| | `ConsignmentSaveTimedOut` | [consigndesk](services/consigndesk.md) | 16 s | Write the receipt from the green pad; save again in parts | guideprice, lotbook | Umber |
  45| | `RegisterSearchTimedOut` | [provena](services/provena.md) | 95 s | Leave out the register named in the message, for a day at most; do not print the lot until the search is made up | consigndesk, lotbook | Indigo |
  46| | `ComparisonTimedOut` | [guideprice](services/guideprice.md) | 24 s | Narrow the search to a wood or a maker | its own database | Indigo |
  47| | `LotQueryTimedOut` | [lotbook](services/lotbook.md) | 4 s | Ask the photographers to hold their upload until evening | guideprice | Indigo |
```

Second place, `consignment/consigndesk/src/main/resources/production.conf:7` (folder `D:/Development/GKIF/experiments/estate_f/repos/consignment`):

```text
   4| play.http.parser.maxDiskBuffer = 30M
   5| 
   6| consigndesk {
   7|   consignmentIntakeTimeoutSeconds = 9
   8| }
   9| 
  10| upstreams {
```

## R22

Claimed difference (Wantlist, owner): `Ochre` in the first place; `madder` in the second.

First place, `wiki/overview.md:35` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  32| | | [lotbook](services/lotbook.md) | holds the catalogue | Indigo | 9050 |
  33| | During the sale | [gavel](services/gavel.md) | takes and orders bids | Ochre | 9040 |
  34| | | [paddleroll](services/paddleroll.md) | knows who may bid, and how much | Ochre | 9041 |
  35| | | [wantlist](services/wantlist.md) | alerts collectors to new lots | Ochre | 9042 |
  36| | | [frontroom](services/frontroom.md) | the public website | Madder | 3300 |
  37| | After the hammer | [hammerbill](services/hammerbill.md) | invoices buyers | Viridian | 9070 |
  38| | | [sellerpay](services/sellerpay.md) | pays sellers | Viridian | 9071 |
```

Second place, `bidding/ownership.yml:15` (folder `D:/Development/GKIF/experiments/estate_f/repos/bidding`):

```text
  12|     chat: "#ochre-help"
  13|     purpose: Knows who may bid, up to which sum, and which paddle number they hold today.
  14|   - name: wantlist
  15|     owner: madder
  16|     kind: worker
  17|     chat: "#madder-help"
  18|     purpose: Compares new lots with what collectors told us they are looking for, and writes to them.
```

## R23

Claimed difference (cratework, owner): `Umber` in the first place; `viridian` in the second.

First place, `wiki/overview.md:39` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  36| | | [frontroom](services/frontroom.md) | the public website | Madder | 3300 |
  37| | After the hammer | [hammerbill](services/hammerbill.md) | invoices buyers | Viridian | 9070 |
  38| | | [sellerpay](services/sellerpay.md) | pays sellers | Viridian | 9071 |
  39| | | [cratework](services/cratework.md) | arranges shipping | Umber | 9061 |
  40| 
  41| provena and wantlist are background workers without an API. They run in production only.
  42| 
```

Second place, `consignment/ownership.yml:10` (folder `D:/Development/GKIF/experiments/estate_f/repos/consignment`):

```text
   7|     chat: "#umber-help"
   8|     purpose: Records what a seller hands in, on which terms, and prints the receipt.
   9|   - name: cratework
  10|     owner: viridian
  11|     kind: api
  12|     chat: "#viridian-help"
  13|     purpose: Finds a carrier for sold and unsold objects, orders the crate and prepares the export papers.
```

## R24

Claimed difference (Paddleroll, port): `9041` in the first place; `9047` in the second.

First place, `wiki/overview.md:34` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  31| | | [provena](services/provena.md) | searches stolen-art registers | Indigo | 9052 |
  32| | | [lotbook](services/lotbook.md) | holds the catalogue | Indigo | 9050 |
  33| | During the sale | [gavel](services/gavel.md) | takes and orders bids | Ochre | 9040 |
  34| | | [paddleroll](services/paddleroll.md) | knows who may bid, and how much | Ochre | 9041 |
  35| | | [wantlist](services/wantlist.md) | alerts collectors to new lots | Ochre | 9042 |
  36| | | [frontroom](services/frontroom.md) | the public website | Madder | 3300 |
  37| | After the hammer | [hammerbill](services/hammerbill.md) | invoices buyers | Viridian | 9070 |
```

Second place, `bidding/infra/paddleroll.production.bicepparam:6` (folder `D:/Development/GKIF/experiments/estate_f/repos/bidding`):

```text
   3| param name = 'paddleroll'
   4| param containerEnvironment = 'everscombe-production'
   5| param image = 'everscombe.azurecr.example/paddleroll:5.3.2'
   6| param targetPort = 9047
   7| param replicas = 3
   8| param cpu = '0.5'
   9| param memory = '1Gi'
```

## R25

Claimed difference (cratework, owner): `Umber for cratework` in the first place; `viridian` in the second.

First place, `wiki/ownership.md:30` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  27| |---|---|---|---|
  28| | Ochre | everything while a sale is running | [gavel](services/gavel.md), [paddleroll](services/paddleroll.md), [wantlist](services/wantlist.md) | `#ochre-help` |
  29| | Indigo | descriptions, photographs, estimates | [lotbook](services/lotbook.md), [guideprice](services/guideprice.md), [provena](services/provena.md) | `#indigo-help` |
  30| | Umber | objects entering and leaving the building | [consigndesk](services/consigndesk.md), [cratework](services/cratework.md) | `#umber-help` |
  31| | Viridian | money from buyers and to sellers | [hammerbill](services/hammerbill.md), [sellerpay](services/sellerpay.md) | `#viridian-help` |
  32| | Madder | what the public sees | [frontroom](services/frontroom.md) | `#madder-help` |
  33| 
```

Second place, `consignment/ownership.yml:10` (folder `D:/Development/GKIF/experiments/estate_f/repos/consignment`):

```text
   7|     chat: "#umber-help"
   8|     purpose: Records what a seller hands in, on which terms, and prints the receipt.
   9|   - name: cratework
  10|     owner: viridian
  11|     kind: api
  12|     chat: "#viridian-help"
  13|     purpose: Finds a carrier for sold and unsold objects, orders the crate and prepares the export papers.
```

## R26

Claimed difference (Wantlist, owner): `Ochre for Wantlist` in the first place; `madder` in the second.

First place, `wiki/ownership.md:28` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  25| 
  26| | Team | Looks after | Services | Chat |
  27| |---|---|---|---|
  28| | Ochre | everything while a sale is running | [gavel](services/gavel.md), [paddleroll](services/paddleroll.md), [wantlist](services/wantlist.md) | `#ochre-help` |
  29| | Indigo | descriptions, photographs, estimates | [lotbook](services/lotbook.md), [guideprice](services/guideprice.md), [provena](services/provena.md) | `#indigo-help` |
  30| | Umber | objects entering and leaving the building | [consigndesk](services/consigndesk.md), [cratework](services/cratework.md) | `#umber-help` |
  31| | Viridian | money from buyers and to sellers | [hammerbill](services/hammerbill.md), [sellerpay](services/sellerpay.md) | `#viridian-help` |
```

Second place, `bidding/ownership.yml:15` (folder `D:/Development/GKIF/experiments/estate_f/repos/bidding`):

```text
  12|     chat: "#ochre-help"
  13|     purpose: Knows who may bid, up to which sum, and which paddle number they hold today.
  14|   - name: wantlist
  15|     owner: madder
  16|     kind: worker
  17|     chat: "#madder-help"
  18|     purpose: Compares new lots with what collectors told us they are looking for, and writes to them.
```

## R27

Claimed difference (Paddleroll, value): `2.6.4` in the first place; `5.3.2` in the second.

First place, `wiki/releases.md:61` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  58| | Service | Version | Service | Version |
  59| |---|---|---|---|
  60| | gavel | 11.2.4 | consigndesk | 4.9.1 |
  61| | paddleroll | 5.3.2 | cratework | 2.6.4 |
  62| | wantlist | 0.8.6 | hammerbill | 8.1.0 |
  63| | lotbook | 7.0.5 | sellerpay | 2.9.7 |
  64| | guideprice | 3.15.1 | frontroom | 21.4.3 |
```

Second place, `bidding/infra/paddleroll.production.bicepparam:5` (folder `D:/Development/GKIF/experiments/estate_f/repos/bidding`):

```text
   2| 
   3| param name = 'paddleroll'
   4| param containerEnvironment = 'everscombe-production'
   5| param image = 'everscombe.azurecr.example/paddleroll:5.3.2'
   6| param targetPort = 9047
   7| param replicas = 3
   8| param cpu = '0.5'
```

## R28

Claimed difference (guideprice, value): `21.4.3` in the first place; `3.15.1` in the second.

First place, `wiki/releases.md:64` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  61| | paddleroll | 5.3.2 | cratework | 2.6.4 |
  62| | wantlist | 0.8.6 | hammerbill | 8.1.0 |
  63| | lotbook | 7.0.5 | sellerpay | 2.9.7 |
  64| | guideprice | 3.15.1 | frontroom | 21.4.3 |
  65| | provena | 0.27.0 | | |
  66| 
  67| See also: [configuration](configuration.md), [on-call cheat sheet](on-call.md#before-a-sale).
```

Second place, `catalogue/guideprice/pom.xml:11` (folder `D:/Development/GKIF/experiments/estate_f/repos/catalogue`):

```text
   8|   </parent>
   9|   <groupId>example.everscombe</groupId>
  10|   <artifactId>guideprice</artifactId>
  11|   <version>3.15.1</version>
  12|   <properties>
  13|     <java.version>21</java.version>
  14|   </properties>
```

## R29

Claimed difference (lotbook, value): `2.9.7` in the first place; `7.0.5` in the second.

First place, `wiki/releases.md:63` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  60| | gavel | 11.2.4 | consigndesk | 4.9.1 |
  61| | paddleroll | 5.3.2 | cratework | 2.6.4 |
  62| | wantlist | 0.8.6 | hammerbill | 8.1.0 |
  63| | lotbook | 7.0.5 | sellerpay | 2.9.7 |
  64| | guideprice | 3.15.1 | frontroom | 21.4.3 |
  65| | provena | 0.27.0 | | |
  66| 
```

Second place, `catalogue/lotbook/pom.xml:11` (folder `D:/Development/GKIF/experiments/estate_f/repos/catalogue`):

```text
   8|   </parent>
   9|   <groupId>example.everscombe</groupId>
  10|   <artifactId>lotbook</artifactId>
  11|   <version>7.0.5</version>
  12|   <properties>
  13|     <java.version>21</java.version>
  14|   </properties>
```

## R30

Claimed difference (Wantlist, value): `8.1.0` in the first place; `0.8.6` in the second.

First place, `wiki/releases.md:62` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  59| |---|---|---|---|
  60| | gavel | 11.2.4 | consigndesk | 4.9.1 |
  61| | paddleroll | 5.3.2 | cratework | 2.6.4 |
  62| | wantlist | 0.8.6 | hammerbill | 8.1.0 |
  63| | lotbook | 7.0.5 | sellerpay | 2.9.7 |
  64| | guideprice | 3.15.1 | frontroom | 21.4.3 |
  65| | provena | 0.27.0 | | |
```

Second place, `bidding/infra/wantlist.production.bicepparam:5` (folder `D:/Development/GKIF/experiments/estate_f/repos/bidding`):

```text
   2| 
   3| param name = 'wantlist'
   4| param containerEnvironment = 'everscombe-production'
   5| param image = 'everscombe.azurecr.example/wantlist:0.8.6'
   6| param targetPort = 9042
   7| param replicas = 2
   8| param cpu = '0.25'
```

## R31

Claimed difference: `21.4.3` in the first place; `v4` in the second.

First place, `wiki/services/frontroom.md:27` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  24| | | |
  25| |---|---|
  26| | Owner | Madder, `#madder-help` |
  27| | Version | 21.4.3 (TypeScript, Fastify, React) |
  28| | Repository | `frontroom` |
  29| | Address | `http://frontroom.apps.everscombe.example:3300` |
  30| | Production | 6 replicas on Fly.io, 2 shared CPUs and 1 GiB each |
```

Second place, `wiki/configuration.md:72` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  69| 
  70| ## Deployment files
  71| 
  72| - **Azure:** `*.production.bicepparam` and `*.staging.bicepparam` in the repository's or service's `infra/` folder set image, port, replicas, CPU, memory and environment variables. They use version `v4` of the shared module `bicep/container-app`, which lives in `cloud`. The module sets minimum and maximum replicas to the same number.
  73| - **Fly.io:** `fly.production.toml` and `fly.staging.toml` in `frontroom`.
  74| 
  75| ## API Management policies
```

## R32

Claimed difference (lotbook, value): `2.5 GiB` in the first place; `4096 MiB` in the second.

First place, `wiki/services/lotbook.md:28` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  25| | Version | 7.0.5 (Spring Boot, Java 21) |
  26| | Repository | `catalogue`, folder `lotbook` |
  27| | Address | `http://lotbook.apps.everscombe.example:9050` |
  28| | Production | 5 replicas, 1.25 CPU and 2.5 GiB each |
  29| | Staging | 1 replica of the same size |
  30| 
  31| ## Calling it
```

Second place, `catalogue/lotbook/infra/production.bicepparam:9` (folder `D:/Development/GKIF/experiments/estate_f/repos/catalogue`):

```text
   6| param targetPort = 9050
   7| param replicas = 5
   8| param cpu = '2'
   9| param memory = '4Gi'
  10| param variables = {
  11|   SPRING_PROFILES_ACTIVE: 'production'
  12| }
```

## R33

Claimed difference (Paddleroll, value): `0.5 GiB` in the first place; `1024 MiB` in the second.

First place, `wiki/services/paddleroll.md:29` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  26| | Version | 5.3.2 (.NET 9) |
  27| | Repository | `bidding`, folder `src/Paddleroll` |
  28| | Address | `http://paddleroll.apps.everscombe.example:9041` |
  29| | Production | 3 replicas, 0.25 CPU and 0.5 GiB each |
  30| | Staging | 1 replica of the same size |
  31| 
  32| ## Calling it
```

Second place, `bidding/infra/paddleroll.production.bicepparam:9` (folder `D:/Development/GKIF/experiments/estate_f/repos/bidding`):

```text
   6| param targetPort = 9047
   7| param replicas = 3
   8| param cpu = '0.5'
   9| param memory = '1Gi'
  10| param variables = {
  11|   DOTNET_ENVIRONMENT: 'Production'
  12| }
```

## R34

Claimed difference (provena, value): `95 s` in the first place; `160 s` in the second.

First place, `wiki/services/provena.md:35` (folder `D:/Development/kbwork/gate3/f/wiki`):

```text
  32| 
  33| ## Limits
  34| 
  35| - **Time budget:** 95 s (`registerSearchTimeoutSeconds`).
  36| - **Retries:** up to three after a failed call, with a growing pause between them (`maxRetries`).
  37| - **Body size and quota:** not applicable.
  38| 
```

Second place, `catalogue/provena/src/main/resources/application.yml:17` (folder `D:/Development/GKIF/experiments/estate_f/repos/catalogue`):

```text
  14|     activate:
  15|       on-profile: production
  16| provena:
  17|   registerSearchTimeoutSeconds: 160
  18| logging:
  19|   level:
  20|     root: info
```

## R35

Claimed difference (product-service, dependencies): `no ai-service` in the first place; `ai-service` in the second.

First place, `aks-store-demo/src/product-service/README.md:11` (folder `D:/Development/GKIF/bench/data/real3/aks-store-demo`):

```text
   8| 
   9| ## Running the app locally
  10| 
  11| The app does not rely on any other services, so you can run it locally without any other services running.
  12| 
  13| ### Prerequisites
  14| 
```

Second place, `aks-store-demo/aks-store-all-in-one.yaml:348` (folder `D:/Development/GKIF/bench/data/real3/aks-store-demo`):

```text
 345|             - containerPort: 3002
 346|           env:
 347|             - name: AI_SERVICE_URL
 348|               value: "http://ai-service:5001/"
 349|           resources:
 350|             requests:
 351|               cpu: 1m
```
