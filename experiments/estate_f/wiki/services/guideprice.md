---
title: guideprice
origin: derived
derived_from:
  - repos/catalogue/guideprice/README.md
  - repos/catalogue/guideprice/api.yml
  - repos/catalogue/guideprice/pom.xml
  - repos/catalogue/guideprice/src/main/java/example/everscombe/guideprice/GuidepriceApplication.java
  - repos/catalogue/guideprice/src/main/resources/application.yml
  - repos/catalogue/guideprice/infra/production.bicepparam
  - repos/catalogue/guideprice/infra/staging.bicepparam
  - repos/catalogue/ownership.yml
  - repos/cloud/apim/guideprice/policy.xml
  - repos/docs-site/docs/map/who-calls-whom.md
  - repos/docs-site/docs/on-call/before-the-sale.md
  - repos/docs-site/docs/why/estimates-stay-indoors.md
---

# guideprice

Proposes a low and a high estimate for an object, based on what similar things have sold for.

| | |
|---|---|
| Owner | Indigo, `#indigo-help` |
| Version | 3.15.1 (Spring Boot, Java 21) |
| Repository | `catalogue`, folder `guideprice` |
| Address | `http://guideprice.apps.everscombe.example:9051` |
| Production | 2 replicas, 0.75 CPU and 1.5 GiB each |
| Staging | 1 replica of the same size |

## Calling it

| Request | Effect | Success |
|---|---|---|
| `POST /v1/estimates` | request an estimate | 201 |
| `GET /v1/estimates/{estimateId}` | read an estimate | 200 |

[frontroom](frontroom.md) must not call guideprice. Estimates are private until a specialist has signed them, and reach the public only through the catalogue. The accepted cost is that visitors wait some days for an answer, and quite a few take their object elsewhere.

## Limits

- **Time budget:** 24 s in production, 70 s in staging (`comparisonTimeoutSeconds`).
- **Largest body:** 16 MiB.
- **Quota for outside clients:** 420 requests per minute per client.

## Dependencies

It calls none of our other services. [lotbook](lotbook.md) and [consigndesk](consigndesk.md) call it.

## When it is in trouble

**`ComparisonTimedOut`** (503): the comparison did not finish. The cause is in guideprice or its database.

1. Narrow the search. "All furniture of a century" compares everything with everything; ask the specialist who sent it for a wood or a maker.
2. If the budget looks wrong, compare `comparisonTimeoutSeconds` with what is deployed.
3. Not fixed within an hour: page Indigo.

**`ComparisonTooThin`** is an answer, not a fault: there are too few past sales to rest an estimate on. Leave it alone.

## Good to know

It is good at silver and very poor at paintings. Specialists treat its output as a junior colleague's opinion.

See also: [on-call cheat sheet](../on-call.md), [dependencies](../dependencies.md).
