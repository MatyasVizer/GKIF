# cratework

*Finds a carrier for sold and unsold objects, orders the crate and prepares the export papers.*

- **Team:** Viridian
- **Release:** version 2.6.4
- **Port:** 9061
- **Largest body:** 5 MiB
- **Requests,** described in `api.raml`:
  - `POST /v1/shipments` to enter a shipment
  - `GET /v1/shipments/{shipmentId}` to look up a shipment

## Limits in time

The time budget of cratework is 32 seconds in production and 85 seconds in staging. Play reads it from `carrierOfferTimeoutSeconds` in `src/main/resources/<environment>.conf`.

## Other programs

cratework depends on consigndesk, hammerbill and lotbook.

After a failed call cratework does not retry. Carriers counted each repeated enquiry as an order, and two vans came for one chair.

## From the warehouse

Ivory, tortoiseshell and some woods need a permit. The papers take weeks, whatever the software says.
