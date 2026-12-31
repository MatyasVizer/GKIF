---
title: dunmere (customer portal)
origin: derived
derived_from:
  - repos/dunmere/README.md
  - repos/dunmere/docs/operations.md
  - repos/dunmere/openapi.yml
  - repos/dunmere/src/server.js
  - repos/dunmere/compose.yaml
  - repos/dunmere/compose.staging.yaml
  - repos/platform/handbook/who-calls-whom.md
  - repos/platform/handbook/who-does-what.md
  - repos/platform/decisions/03-valve-orders-are-sent-once.md
  - repos/platform/decisions/09-the-portal-stays-out-of-the-archive.md
---

# dunmere: customer portal

Members use dunmere to look at their consumption, download invoices and book a visit. It is the only program with a login page.

| | |
|---|---|
| Owner | crew-cobalt |
| Port | 3070 |
| Release | 6.8.4 |
| Time limit (`PORTAL_UPSTREAM_DEADLINE`) | 10s production, 28s staging |
| Retries | up to 2 |
| Largest body | 3 MiB |
| Rate limit | 1100 requests a minute |
| Copies | 7 production, 1 staging |
| Memory limit | 576Mi per copy |
| Deployment | Compose files, not Kubernetes manifests |

## Calling it

| Method and path | Purpose | Success |
|---|---|---|
| `POST /api/v6/portal-logins` | Start a login | 201 |
| `GET /api/v6/portal-logins/{login_id}` | Look at one | 200 |
| `DELETE /api/v6/portal-logins/{login_id}` | End one | 204 |

A 503 means the time limit was exceeded (DUN-E05).

## Dependencies

- Calls: [corvane](corvane.md), [tambrel](tambrel.md), [yarrick](yarrick.md).
- Called by: no other service.
- **Must never call [ostwick](ostwick.md)**: portal charts once brought the archive to a halt (decision 9). The portal shows what the invoices already contain.
- **Must never call [lathby](lathby.md)**: a member may ask for a valve to be closed, but a person sends the order (decision 3).

## When it is in trouble

| Sign | Meaning | Action |
|---|---|---|
| DUN-E05 | A page was given up; the line names the upstream it was waiting for | Look at that upstream first |
| DUN-E11 | A member may not see a household | The refusal is correct; nothing to fix |
| Member reports an empty page | Possibly a household without a meter | Open the same page as a test member. If that works, pass the household to the office |
| Memory limit reached | Has happened twice, both times a leak and not traffic | Suspect a leak |
| "Today's consumption is missing" | Data runs to the previous evening | By design; the help page says so |

See also: [on-call cheat sheet](../on-call-cheat-sheet.md), [limits and timeouts](../limits-and-timeouts.md).
