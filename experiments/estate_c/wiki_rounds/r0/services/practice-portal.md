---
title: Practice portal
origin: derived
derived_from:
  - repos/practice-web/README.md
  - repos/practice-web/catalog-info.yaml
  - repos/practice-web/docs/openapi.json
  - repos/practice-web/config/production.env
  - repos/practice-web/config/staging.env
  - repos/practice-web/src/main.ts
  - repos/delivery/apps/practice-portal/values.yaml
  - repos/delivery/apps/practice-portal/values-production.yaml
  - repos/delivery/apps/practice-portal/values-staging.yaml
  - repos/engineering-docs/runbooks/practice-portal.md
  - repos/engineering-docs/rfcs/0004-unsigned-results-stay-inside.md
  - repos/engineering-docs/docs/service-map.md
---

# Practice portal

`practice-portal` is the website for veterinary practices: they order tests, follow samples and read reports there.

| | |
|---|---|
| Owner | Practice Experience (`practice-experience`) |
| Code | `practice-web` (TypeScript) |
| Port | 4300 |
| Version | 12.6.0 |
| Runs on | Kubernetes, 8 replicas in production, 1 in staging |

## Calling it

| Call | Effect |
|---|---|
| `POST /v1/practice-sessions` | Open a session (201) |
| `GET /v1/practice-sessions/{sessionId}` | Read a session (200) |
| `DELETE /v1/practice-sessions/{sessionId}` | Close a session (204) |

A call that runs out of time returns 504 with the code `PORTAL_PAGE_TIMED_OUT`.

To run it locally: `npm ci`, `npm run build`, `npm start`, then open `http://localhost:4300`.

## Limits

| Limit | Value |
|---|---|
| Request timeout | 14 s in production, 36 s in staging (`PORTAL_PAGE_TIMEOUT_MS`) |
| Rate limit | 2100 requests per minute per client |
| Request body | 15 MiB |
| Memory per replica | 672 MiB |
| Retries on outgoing calls | 1 |

Its environment variables are in `practice-web/config/`, not in `delivery`. Replicas, memory and the ingress limits are in `delivery/apps/practice-portal/`. See [configuration](../configuration.md).

## Dependencies

It calls [sample-registration](sample-registration.md), [report-composer](report-composer.md) and [courier-booking](courier-booking.md). No service calls it.

It must not call [result-store](result-store.md), because the store also holds values no vet has signed (RFC 4). To show results, fetch a report.

## When it is in trouble

- **`PORTAL_PAGE_TIMED_OUT`**: the log line names the upstream service that did not reply. Start there. Do not raise the limit during the incident.
- **`PORTAL_PRACTICE_SUSPENDED`**: the practice has been suspended; the log line says since when. A restart does not help.
- **One practice sees nothing**: its contract has probably lapsed.
- **Every practice sees nothing**: open the site from outside the building. The office network has its own route and can mislead you.

If that does not help, call Practice Experience.

## Good to know

The people in a practice share one login. Two carts that seem to overwrite each other are usually two assistants at two desks.
