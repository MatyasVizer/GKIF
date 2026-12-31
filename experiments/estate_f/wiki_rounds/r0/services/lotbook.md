---
title: lotbook
origin: derived
derived_from:
  - repos/catalogue/lotbook/README.md
  - repos/catalogue/lotbook/api.yml
  - repos/catalogue/lotbook/pom.xml
  - repos/catalogue/lotbook/src/main/java/example/everscombe/lotbook/LotbookApplication.java
  - repos/catalogue/lotbook/src/main/resources/application.yml
  - repos/catalogue/lotbook/infra/production.bicepparam
  - repos/catalogue/lotbook/infra/staging.bicepparam
  - repos/catalogue/ownership.yml
  - repos/cloud/apim/lotbook/policy.xml
  - repos/docs-site/docs/map/who-calls-whom.md
  - repos/docs-site/docs/on-call/before-the-sale.md
---

# lotbook

The catalogue: description, photographs and condition report of everything we sell or have sold.

| | |
|---|---|
| Owner | Indigo, `#indigo-help` |
| Version | 7.0.5 (Spring Boot, Java 21) |
| Repository | `catalogue`, folder `lotbook` |
| Address | `http://lotbook.apps.everscombe.example:9050` |
| Production | 5 replicas, 1.25 CPU and 2.5 GiB each |
| Staging | 1 replica of the same size |

## Calling it

| Request | Effect | Success |
|---|---|---|
| `POST /v5/lots` | add a lot | 201 |
| `GET /v5/lots/{lotId}` | read a lot | 200 |

## Limits

- **Time budget:** 4 s in production, 11 s in staging (`lotQueryTimeoutSeconds`).
- **Largest body:** 24 MiB.
- **Quota for outside clients:** 4,400 requests per minute per client.

## Dependencies

lotbook calls [guideprice](guideprice.md). Five services call lotbook, more than any other: [gavel](gavel.md), [wantlist](wantlist.md), [provena](provena.md), [consigndesk](consigndesk.md) and [frontroom](frontroom.md).

## When it is in trouble

**`LotQueryTimedOut`** (503): a lot could not be read in time.

1. Ask the photographers whether they are loading a new sale. The upload can wait until evening, and the studio has a switch to hold it.
2. Check that guideprice is healthy.
3. If the budget looks wrong, compare `lotQueryTimeoutSeconds` with what is deployed.
4. Not fixed within an hour: page Indigo.

**`LotAlreadySold`** is a refusal: the lot has already gone under the hammer. Leave it alone.

## Good to know

Descriptions are written by specialists and form part of the contract of sale. Nobody else may correct them, even for a spelling mistake.

See also: [on-call cheat sheet](../on-call.md), [API reference](../api-reference.md).
