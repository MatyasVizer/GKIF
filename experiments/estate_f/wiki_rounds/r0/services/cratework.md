---
title: cratework
origin: derived
derived_from:
  - repos/consignment/cratework/README.md
  - repos/consignment/cratework/api.raml
  - repos/consignment/cratework/build.sbt
  - repos/consignment/cratework/src/main/resources/production.conf
  - repos/consignment/cratework/src/main/resources/staging.conf
  - repos/consignment/cratework/src/main/resources/routes
  - repos/consignment/cratework/src/main/scala/controllers/Cratework.scala
  - repos/consignment/cratework/infra/production.bicepparam
  - repos/consignment/cratework/infra/staging.bicepparam
  - repos/consignment/ownership.yml
  - repos/cloud/apim/cratework/policy.xml
  - repos/docs-site/docs/map/who-calls-whom.md
  - repos/docs-site/docs/map/calls-we-do-not-want.md
  - repos/docs-site/docs/on-call/after-the-hammer.md
---

# cratework

Shipping. It finds a carrier for sold and unsold objects, orders the crate and prepares export papers.

| | |
|---|---|
| Owner | Umber, `#umber-help` |
| Version | 2.6.4 (Play, Scala 3) |
| Repository | `consignment`, folder `cratework` |
| Address | `http://cratework.apps.everscombe.example:9061` |
| Production | 2 replicas, 0.25 CPU and 0.5 GiB each |
| Staging | 1 replica of the same size |

## Calling it

| Request | Effect | Success |
|---|---|---|
| `POST /v1/shipments` | enter a shipment | 201 |
| `GET /v1/shipments/{shipmentId}` | read a shipment | 200 |
| `GET /health` | health check | 200 |

The API has no request to cancel a shipment.

## Limits

- **Time budget:** 32 s in production, 85 s in staging (`carrierOfferTimeoutSeconds`).
- **Largest body:** 5 MiB.
- **Quota for outside clients:** 270 requests per minute per client, the lowest we have.
- **Retries:** up to three after a failed call, with a growing pause between them (`maxRetries`).

## Dependencies

cratework calls [consigndesk](consigndesk.md) and [hammerbill](hammerbill.md). No service calls it. It must not call [paddleroll](paddleroll.md): drivers need an address, not a buyer's spending limit.

## When it is in trouble

**`CarrierOfferTimedOut`** (503): no carrier offer arrived in time.

1. Leave out the art carriers abroad and ask for offers again.
2. If it is urgent, the porters have a list of drivers who come the same day.
3. Check that consigndesk and hammerbill are healthy.
4. If the budget looks wrong, compare `carrierOfferTimeoutSeconds` with what is deployed.
5. Not fixed within an hour: page Umber.

**`ShipmentPermitNeeded`** is a refusal: the shipment contains a material that needs a permit. Leave it alone.

## Good to know

Ivory, tortoiseshell and some woods need a permit, and the papers take weeks whatever the software says.

See also: [on-call cheat sheet](../on-call.md), [dependencies](../dependencies.md).
