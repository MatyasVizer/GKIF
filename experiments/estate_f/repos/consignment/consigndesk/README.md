# consigndesk

*Records what a seller hands in, on which terms, and prints the receipt.*

- **Team:** Umber
- **Release:** version 4.9.1
- **Port:** 9060
- **Largest body:** 30 MiB
- **Requests,** described in `api.raml`:
  - `POST /v2/consignments` to enter a consignment
  - `GET /v2/consignments/{consignmentId}` to look up a consignment
  - `POST /v2/consignments/{consignmentId}/withdrawal` when the owner wants it back

## Limits in time

The time budget of consigndesk is 9 seconds in production and 42 seconds in staging. Play reads it from `consignmentIntakeTimeoutSeconds` in `src/main/resources/<environment>.conf`.

## Other programs

consigndesk depends on guideprice and lotbook.

## From the warehouse

House clearances arrive as one consignment with hundreds of objects. Half of them turn out to be curtains.
