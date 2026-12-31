---
title: farinata (crate counter)
origin: derived
derived_from:
  - repos/dispatch/farinata/README.md
  - repos/dispatch/farinata/api/main.tsp
  - repos/dispatch/farinata/config/production.toml
  - repos/dispatch/farinata/config/staging.toml
  - repos/dispatch/farinata/cloudformation.yaml
  - repos/dispatch/farinata/src/problem.rs
  - repos/groundworks/gateway/krakend.json
  - repos/notebook/src/fits/calls.dot
  - repos/notebook/src/fits/keep-apart.md
  - repos/notebook/src/night/too-slow.md
  - repos/notebook/src/night/turned-away.md
---

# farinata, the crate counter

farinata knows where the crates are, from the loading bay to the shop's back door and home again. About one crate in twenty never returns.

| | |
|---|---|
| Owner | Avon squad (`sq-avon`), see [ownership](../ownership-and-contacts.md) |
| Repository | `dispatch`, folder `farinata` (Rust, axum) |
| Release | 7.3.3 |
| Address | `farinata.wrenbury.internal:17420` |
| Production | 3 copies, 512 MiB each |
| Staging | 1 copy, 512 MiB |

## Calling it

| Request | Purpose | Success |
|---|---|---|
| `POST /v3/crate-scans` | Record a scan | 201 |
| `GET /v3/crate-scans/{scan_no}` | Read a scan | 200 |

Both are also available through the [gateway](../api-reference.md).

## Limits and timeouts

| | |
|---|---|
| Time limit | 9 s in production, 23 s in staging (`crate-scan-timeout`) |
| Largest body | 6 MiB |
| Gateway rate limit | 1800 requests per minute per client |
| Retries on failed calls | not applicable, it calls nobody |

## Dependencies

- Calls no other service.
- Called by [injera](injera.md) and [ciabatta](ciabatta.md).
- Must never be called by [bannock](bannock.md): an order must not fail because a crate is missing.

## When it is in trouble

**`CRATE-504` (out of time).** No scans are lost, because the handhelds keep them when they get no answer. Ask the loading bay to carry on, and look at the database in peace.

**`CRATE-404` (refused).** The scan shows a crate that is not one of ours. It does not mean that an endpoint is missing.

**Restarts.** See the [on-call cheat sheet](../on-call-cheat-sheet.md).
