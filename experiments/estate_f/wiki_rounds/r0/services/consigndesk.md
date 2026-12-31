---
title: consigndesk
origin: derived
derived_from:
  - repos/consignment/consigndesk/README.md
  - repos/consignment/consigndesk/api.raml
  - repos/consignment/consigndesk/build.sbt
  - repos/consignment/consigndesk/src/main/resources/production.conf
  - repos/consignment/consigndesk/src/main/resources/staging.conf
  - repos/consignment/consigndesk/src/main/resources/routes
  - repos/consignment/consigndesk/src/main/scala/controllers/Consigndesk.scala
  - repos/consignment/consigndesk/infra/production.bicepparam
  - repos/consignment/consigndesk/infra/staging.bicepparam
  - repos/consignment/ownership.yml
  - repos/cloud/apim/consigndesk/policy.xml
  - repos/docs-site/docs/map/who-calls-whom.md
  - repos/docs-site/docs/on-call/before-the-sale.md
---

# consigndesk

Where objects enter the house. It records what a seller hands in and on which terms, and prints the receipt.

| | |
|---|---|
| Owner | Umber, `#umber-help` |
| Version | 4.9.1 (Play, Scala 3) |
| Repository | `consignment`, folder `consigndesk` |
| Address | `http://consigndesk.apps.everscombe.example:9060` |
| Production | 3 replicas, 0.5 CPU and 1 GiB each |
| Staging | 1 replica of the same size |

## Calling it

| Request | Effect | Success |
|---|---|---|
| `POST /v2/consignments` | enter a consignment | 201 |
| `GET /v2/consignments/{consignmentId}` | read a consignment | 200 |
| `POST /v2/consignments/{consignmentId}/withdrawal` | the owner takes it back | 204 |
| `GET /health` | health check | 200 |

Withdrawal is a `POST` to its own path. There is no `DELETE`.

## Limits

- **Time budget:** 16 s in production, 42 s in staging (`consignmentSaveTimeoutSeconds`).
- **Largest body:** 30 MiB, the highest of all services.
- **Quota for outside clients:** 360 requests per minute per client.

## Dependencies

consigndesk calls [guideprice](guideprice.md) and [lotbook](lotbook.md). It is called by [provena](provena.md), [cratework](cratework.md) and [sellerpay](sellerpay.md).

## When it is in trouble

**`ConsignmentSaveTimedOut`** (503): the consignment was not saved.

1. Write the receipt by hand from the green pad so the seller is not kept waiting.
2. Save the consignment again in parts, one room of the house at a time.
3. Check that guideprice and lotbook are healthy.
4. If the budget looks wrong, compare `consignmentSaveTimeoutSeconds` with what is deployed.
5. Not fixed within an hour: page Umber.

**`ConsignmentTermsMissing`** is a refusal: the seller has not signed terms. Leave it alone.

## Good to know

A house clearance arrives as a single consignment with hundreds of objects.

See also: [on-call cheat sheet](../on-call.md), [API reference](../api-reference.md).
