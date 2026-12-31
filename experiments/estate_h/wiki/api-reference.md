---
title: API reference
origin: derived
derived_from:
  - repos/airchain/postman/airchain.postman_collection.json
  - repos/airchain/cmd/chinook/main.go
  - repos/airchain/cmd/bora/main.go
  - repos/airchain/README.md
  - repos/airchain/docs/khamsin.md
  - repos/editorial/sirocco/schema.yaml
  - repos/editorial/sirocco/README.md
  - repos/editorial/tramontana/schema.yaml
  - repos/editorial/ostro/schema.yaml
  - repos/editorial/harmattan/README.md
  - repos/commercial/levanter/swagger.json
  - repos/commercial/README.md
  - repos/listeners/solano/src/main/resources/openapi/documentation.yaml
  - repos/listeners/solano/README.md
  - repos/listeners/zephyr/src/main/resources/openapi/documentation.yaml
  - repos/signal-infra/edge/haproxy.cfg
---

# API reference

## Addresses

| From | Address | Key |
|---|---|---|
| Inside the network | `http://<service>.calderwick.lan:<port>` | none needed at the edge, which you bypass |
| Outside | `https://<service>.api.calderwick.example` | `X-Radio-Key` header, otherwise 401 |

[Zephyr](services/zephyr.md) has no outside address. A call between services in the cluster also has to be on the [allow list](service-dependencies.md).

## Endpoints

| Service | Port | Request | Purpose | Success |
|---|---|---|---|---|
| [chinook](services/chinook.md) | 21110 | `POST /v2/cues` | create a cue | 201 |
| | | `GET /v2/cues/{cue_id}` | fetch a cue | 200 |
| | | `DELETE /v2/cues/{cue_id}` | withdraw a cue | 204 |
| [bora](services/bora.md) | 21120 | `POST /v1/mounts` | create a mount | 201 |
| | | `GET /v1/mounts/{mount_id}` | fetch a mount | 200 |
| [sirocco](services/sirocco.md) | 22210 | `POST /v5/programmes` | add a programme | 201 |
| | | `GET /v5/programmes/{programme_id}` | fetch a programme | 200 |
| [tramontana](services/tramontana.md) | 22220 | `POST /v3/recordings` | add a recording | 201 |
| | | `GET /v3/recordings/{recording_id}` | fetch a recording | 200 |
| [ostro](services/ostro.md) | 22230 | `POST /v2/episodes` | add an episode | 201 |
| | | `GET /v2/episodes/{episode_id}` | fetch an episode | 200 |
| [levanter](services/levanter.md) | 23310 | `POST /v4/airtime-bookings` | make a booking | 201 |
| | | `GET /v4/airtime-bookings/{booking_id}` | fetch a booking | 200 |
| | | `DELETE /v4/airtime-bookings/{booking_id}` | withdraw a booking | 204 |
| [solano](services/solano.md) | 24410 | `POST /v6/song-requests` | store a song request | 201 |
| | | `GET /v6/song-requests/{request_id}` | fetch a song request | 200 |
| | | `DELETE /v6/song-requests/{request_id}` | drop a song request | 204 |
| [zephyr](services/zephyr.md) | 24420 | `POST /v1/listeners` | store a listener | 201 |
| | | `GET /v1/listeners/{listener_id}` | fetch a listener | 200 |

[Khamsin](services/khamsin.md), [harmattan](services/harmattan.md) and [pampero](services/pampero.md) have no API. Their ports only show that they are alive.

Only cues, bookings and song requests can be deleted. No service has an update request.

## Errors

A service answers 503 when its max wait is over, and logs its code. The edge answers 401, 413 or 429 before the service sees anything. Rates, body sizes and max waits are under [limits and timeouts](limits-and-timeouts.md).

## Where the descriptions live

| Services | File | How it is used or updated |
|---|---|---|
| chinook, bora | `airchain/postman/airchain.postman_collection.json` | import it into Postman |
| sirocco, tramontana, ostro | `editorial/<service>/schema.yaml` | `manage.py spectacular`, then commit |
| levanter | `commercial/levanter/swagger.json` | not stated in the sources |
| solano, zephyr | `listeners/<service>/src/main/resources/openapi/documentation.yaml` | by hand, together with the code |

The descriptions cover paths and status codes. They do not define request or response bodies; ask the [owning team](ownership-and-contacts.md) for those.
