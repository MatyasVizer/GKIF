---
title: API reference
origin: derived
derived_from:
  - repos/orders-and-accounts/bannock/src/main/resources/META-INF/openapi.yaml
  - repos/orders-and-accounts/panettone/src/main/resources/META-INF/openapi.yaml
  - repos/orders-and-accounts/panettone/README.md
  - repos/bakehouse/focaccia/openapi.json
  - repos/bakehouse/lavash/openapi.json
  - repos/bakehouse/stollen/openapi.json
  - repos/bakehouse/challah/openapi.json
  - repos/dispatch/injera/api/main.tsp
  - repos/dispatch/farinata/api/main.tsp
  - repos/shopfront/openapi.yaml
  - repos/groundworks/README.md
  - repos/groundworks/gateway/krakend.json
  - repos/night-jobs/pretzel/README.md
  - repos/night-jobs/ciabatta/README.md
  - repos/notebook/src/lookup/addresses.md
  - repos/notebook/src/night/turned-away.md
---

# API reference

## Two ways in

**Inside the network**, call `http://<service>.wrenbury.internal:<port>`. The names are the same in production and staging; each environment resolves them to its own copies.

**From outside**, call the gateway at `api.wrenbury.example`. The paths are the same as inside. Send the header `X-Client-Id` to say which shop, handheld or printer you are; the gateway counts requests per client.

## Endpoints

| Service | Method and path | Purpose | Success | On the gateway |
|---|---|---|---|---|
| [bannock](services/bannock.md) `:17110` | `POST /v4/shop-orders` | Create an order | 201 | yes |
| | `GET /v4/shop-orders/{order_no}` | Read an order | 200 | yes |
| | `POST /v4/shop-orders/{order_no}/cancellation` | Cancel an order | 204 | yes |
| [panettone](services/panettone.md) `:17120` | `POST /v2/statements` | Create a statement | 201 | **no** |
| | `GET /v2/statements/{statement_no}` | Read a statement | 200 | **no** |
| [focaccia](services/focaccia.md) `:17210` | `POST /v3/bake-plans` | Create a plan | 201 | yes |
| | `GET /v3/bake-plans/{plan_no}` | Read a plan | 200 | yes |
| [lavash](services/lavash.md) `:17220` | `POST /v6/recipes` | Create a recipe | 201 | yes |
| | `GET /v6/recipes/{recipe_no}` | Read a recipe | 200 | yes |
| [stollen](services/stollen.md) `:17230` | `POST /v1/goods-in` | Book in a delivery | 201 | yes |
| | `GET /v1/goods-in/{delivery_no}` | Read a delivery | 200 | yes |
| [challah](services/challah.md) `:17240` | `POST /v2/labels` | Create a label | 201 | yes |
| | `GET /v2/labels/{label_no}` | Read a label | 200 | yes |
| [injera](services/injera.md) `:17410` | `POST /v1/delivery-rounds` | Create a round | 201 | yes |
| | `GET /v1/delivery-rounds/{round_no}` | Read a round | 200 | yes |
| | `DELETE /v1/delivery-rounds/{round_no}` | Drop a round | 204 | yes |
| [farinata](services/farinata.md) `:17420` | `POST /v3/crate-scans` | Record a scan | 201 | yes |
| | `GET /v3/crate-scans/{scan_no}` | Read a scan | 200 | yes |
| [chapati](services/chapati.md) `:17510` | `POST /v1/standing-orders` | Create a standing order | 201 | yes |
| | `GET /v1/standing-orders/{standing_order_no}` | Read a standing order | 200 | yes |
| | `DELETE /v1/standing-orders/{standing_order_no}` | Cancel a standing order | 204 | yes |

[pretzel](services/pretzel.md) (`:17310`) and [ciabatta](services/ciabatta.md) (`:17320`) are jobs. Their ports only tell the platform that they are alive.

An endpoint being reachable does not mean that your service may call it. Four calls are forbidden; see [service dependencies](service-dependencies.md).

## Errors

| Status | From | Meaning |
|---|---|---|
| 413 | the service (for chapati, its nginx) | Body too large |
| 429 | the gateway | Too many requests from this client; wait for the next minute |
| 504 | the service | Time limit reached, with a code such as `ORDER-504` |

Services also refuse work for business reasons, with codes such as `ORDER-409`. These are listed in the [on-call cheat sheet](on-call-cheat-sheet.md). The formal API descriptions declare only the success status and the 504, so do not rely on generated clients to know the others.

The values behind these errors are in [limits and timeouts](limits-and-timeouts.md).

## Where the API descriptions are

| Services | File |
|---|---|
| bannock, panettone | `src/main/resources/META-INF/openapi.yaml` |
| focaccia, lavash, stollen, challah | `openapi.json` |
| injera, farinata | `api/main.tsp` (TypeSpec) |
| chapati | `openapi.yaml` |

They describe paths and statuses but say almost nothing about request and response fields.
