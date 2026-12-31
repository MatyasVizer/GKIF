---
title: API reference
origin: derived
derived_from:
  - repos/gatehouse/model/munter.smithy
  - repos/gatehouse/model/bachmann.smithy
  - repos/ropeway/http/bowline.http
  - repos/ropeway/http/carrick.http
  - repos/snowfield/prusik/prusik.wadl
  - repos/snowfield/klemheist/klemheist.wadl
  - repos/guestside/bruno/constrictor/new-rental.bru
  - repos/guestside/bruno/constrictor/look-up-rental.bru
  - repos/guestside/bruno/constrictor/withdraw-rental.bru
  - repos/guestside/bruno/sheepshank/new-message.bru
  - repos/guestside/bruno/sheepshank/look-up-message.bru
  - repos/guestside/bruno/zeppelin/new-visit-plan.bru
  - repos/guestside/bruno/zeppelin/look-up-visit-plan.bru
  - repos/guestside/bruno/zeppelin/withdraw-visit-plan.bru
  - repos/hillhosts/envoy/edge.yaml
---

# API reference

Internal base: `http://<service>.stavelund.internal:<port>`. Edge: `<service>.stavelund.example:8443` where marked.

| Service | Port | Edge | Method and path |
|---|---|---|---|
| [bowline](services/bowline.md) | 6310 | yes | `POST /v1/stop-orders` |
| | | | `GET /v1/stop-orders/{order_id}` |
| | | | `DELETE /v1/stop-orders/{order_id}` |
| [carrick](services/carrick.md) | 6330 | no | `POST /v2/cabin-fixes` |
| | | | `GET /v2/cabins/{cabin_id}` |
| [prusik](services/prusik.md) | 6410 | yes | `POST /v3/gun-runs` |
| | | | `GET /v3/gun-runs/{run_id}` |
| [klemheist](services/klemheist.md) | 6420 | no | `POST /v1/hazard-notes` |
| | | | `GET /v1/hazard-notes/{note_id}` |
| [munter](services/munter.md) | 6510 | yes | `POST /v4/gate-scans` |
| | | | `GET /v4/gate-scans/{scan_id}` |
| [bachmann](services/bachmann.md) | 6520 | yes | `POST /v2/pass-orders` |
| | | | `GET /v2/pass-orders/{order_id}` |
| | | | `DELETE /v2/pass-orders/{order_id}` |
| [zeppelin](services/zeppelin.md) | 6610 | yes | `POST /v5/visit-plans` |
| | | | `GET /v5/visit-plans/{plan_id}` |
| | | | `DELETE /v5/visit-plans/{plan_id}` |
| [constrictor](services/constrictor.md) | 6620 | yes | `POST /v1/rentals` |
| | | | `GET /v1/rentals/{rental_id}` |
| | | | `DELETE /v1/rentals/{rental_id}` |
| [sheepshank](services/sheepshank.md) | 6630 | yes | `POST /v1/outbound-messages` |
| | | | `GET /v1/outbound-messages/{message_id}` |

No API description was found for sheetbend, clovehitch or turkshead. The descriptions give paths, not request bodies.
