---
title: Web counter
origin: derived
derived_from:
  - repos/web-counter/README.md
  - repos/web-counter/openapi.yaml
  - repos/web-counter/config/production.json
  - repos/web-counter/config/staging.json
  - repos/web-counter/run/production.yaml
  - repos/web-counter/src/server.js
  - repos/web-counter/service.datadog.yaml
  - repos/api-gateway/kong/kong.yml
  - repos/tech-guide/how-to/alerts/backend-reply-timed-out.md
  - repos/tech-guide/choices/2025-06-the-public-pages-do-not-see-the-fleet.md
---

# Web counter

`web-counter` serves the public web pages where builders look for a machine and ask to hire it. Most visitors use a phone on a building site, often with gloves on, hence the large buttons.

| | |
|:--|:--|
| Owner | Web Engineering (`web-eng`, web-eng@wraxholme.example) |
| Code | `web-counter`, Node.js |
| Version | 17.2.0 |
| Address | `http://web-counter.service.consul:3905` |
| Production size | 8 instances, 832 MiB each |
| Runs on | Cloud Run |

It is the only service on Cloud Run. That keeps the spring rush of visitors away from the head office. The minimum and maximum scale are both 8, so it does not grow under load.

Depots that want a text changed should write to the editors, not to the engineers.

## Calling it

| Request | Used by | Success |
|:--|:--|:--|
| `POST /v1/hire-enquiries` | The "I want this one" form | 201 |
| `GET /v1/hire-enquiries/{enquiryId}` | The "My enquiry" page | 200 |
| `DELETE /v1/hire-enquiries/{enquiryId}` | The "Never mind" button | 202 |

Any of these can return 504 with problem type `backend_reply_timed_out`.

To run it locally: `npm install`, then `NODE_ENV=staging npm start`, and open port 3905.

## Limits

- Time limit: 11 s in production, 26 s in staging (`backend_reply_timeout_sec`). When it runs out, the page is sent with gaps where data is missing.
- Through the gateway: 2900 requests per minute per client, bodies up to 6 MiB.
- Failed calls to other services are retried up to 2 times.

## Dependencies

It calls [hire-desk](hire-desk.md), [price-list](price-list.md) and [yard-board](yard-board.md).

It must never call [machine-register](machine-register.md), which holds purchase prices and defects, or [haulage-planner](haulage-planner.md), which holds other customers' addresses. This is why visitors see a model and not the specific machine they will get.

## When it is in trouble

**`backend_reply_timed_out`** means a page went out without its data.

1. Check hire-desk, price-list and yard-board.
2. Switch on the page with the depots' telephone numbers. The switch is on the start page of the editor. Customers prefer ringing to waiting.
3. If it lasts more than about a quarter of the night, wake Web Engineering.

Do not raise the time limit to silence the alert.

**`enquiry_outside_area`** is not a fault. No depot serves the town the enquiry came from.

See also the [on-call cheat sheet](../on-call-cheat-sheet.md).
