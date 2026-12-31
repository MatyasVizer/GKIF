---
title: API reference
origin: derived
derived_from:
  - repos/telemetry/apps/tambrel/api/openapi.yaml
  - repos/telemetry/apps/ostwick/api/openapi.yaml
  - repos/billing/brackle/openapi.json
  - repos/billing/corvane/openapi.json
  - repos/dunmere/openapi.yml
  - repos/field-work/services/yarrick/doc/api.yaml
  - repos/field-work/services/lathby/doc/api.yaml
  - repos/fenwright/openapi.json
  - repos/telemetry/apps/skerrow/main.go
  - repos/field-work/services/mossop/cmd/mossop/main.go
  - repos/billing/wendle/src/errors.py
  - repos/telemetry/apps/tambrel/README.md
  - repos/telemetry/apps/ostwick/README.md
  - repos/billing/brackle/README.md
  - repos/billing/corvane/README.md
  - repos/dunmere/README.md
  - repos/field-work/services/yarrick/README.md
  - repos/field-work/services/lathby/README.md
  - repos/field-work/services/mossop/README.md
  - repos/telemetry/apps/skerrow/README.md
  - repos/fenwright/README.md
  - repos/billing/README.md
  - repos/platform/handbook/who-calls-whom.md
---

# API reference

Eight services have a described HTTP API. Each has the same pattern: `POST` creates (201), `GET` fetches one (200), and `DELETE`, where it exists, withdraws (204). A 503 always means that the service's own time limit was exceeded.

| Service | Port | Method and path | Success | 503 code |
|---|---|---|---|---|
| [tambrel](services/tambrel.md) | 8110 | `POST /api/v1/meter-readings` | 201 | TAM-E17 |
| | | `GET /api/v1/meter-readings/{reading_id}` | 200 | |
| [ostwick](services/ostwick.md) | 8131 | `POST /api/v3/archive-entries` | 201 | OST-E09 |
| | | `GET /api/v3/archive-entries/{entry_id}` | 200 | |
| [brackle](services/brackle.md) | 8230 | `POST /api/v2/tariff-tables` | 201 | BRK-E44 |
| | | `GET /api/v2/tariff-tables/{table_id}` | 200 | |
| [corvane](services/corvane.md) | 8242 | `POST /api/v4/invoices` | 201 | CRV-E60 |
| | | `GET /api/v4/invoices/{invoice_no}` | 200 | |
| | | `DELETE /api/v4/invoices/{invoice_no}/draft` | 204 | |
| [dunmere](services/dunmere.md) | 3070 | `POST /api/v6/portal-logins` | 201 | DUN-E05 |
| | | `GET /api/v6/portal-logins/{login_id}` | 200 | |
| | | `DELETE /api/v6/portal-logins/{login_id}` | 204 | |
| [yarrick](services/yarrick.md) | 9310 | `POST /api/v2/field-visits` | 201 | YAR-E81 |
| | | `GET /api/v2/field-visits/{visit_id}` | 200 | |
| | | `DELETE /api/v2/field-visits/{visit_id}` | 204 | |
| [lathby](services/lathby.md) | 9322 | `POST /api/v5/valve-orders` | 201 | LAT-E92 |
| | | `GET /api/v5/valve-orders/{order_id}` | 200 | |
| [fenwright](services/fenwright.md) | 8460 | `POST /api/v3/letters` | 201 | FEN-E33 |
| | | `GET /api/v3/letters/{letter_id}` | 200 | |

[skerrow](services/skerrow.md) (8124), [wendle](services/wendle.md) (8255) and [mossop](services/mossop.md) (9337) listen on a port but have no API description. mossop is called by skerrow and lathby all the same; ask crew-gannet about its interface.

## Before you write a client

- Check that the call is allowed: [forbidden calls](service-dependencies.md#forbidden-calls).
- **Do not retry `POST /api/v5/valve-orders`.** A 503 there does not mean the valve stayed where it was.
- `DELETE` on an invoice works only while it is a draft.
- ostwick returns a corrected reading together with the original unless you ask for the latest only.
- The API descriptions list only the success status and 503. They give no request or response fields, no authentication and no status for oversized or too frequent requests, so ask the [owning crew](ownership-and-contacts.md).
- The API version in the path is separate from the release version: yarrick is release 2.9.3 with `/api/v2`, for example.

Body sizes and rate limits are in [limits and timeouts](limits-and-timeouts.md#body-size-and-rate-limits).
