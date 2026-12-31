---
title: lathby (valve controller)
origin: derived
derived_from:
  - repos/field-work/services/lathby/README.md
  - repos/field-work/services/lathby/doc/when-it-breaks.md
  - repos/field-work/services/lathby/doc/api.yaml
  - repos/field-work/services/lathby/cmd/lathby/main.go
  - repos/field-work/services/lathby/manifests/production.yaml
  - repos/field-work/services/lathby/manifests/staging.yaml
  - repos/platform/handbook/who-calls-whom.md
  - repos/platform/handbook/who-does-what.md
  - repos/platform/handbook/patience.md
  - repos/platform/decisions/03-valve-orders-are-sent-once.md
---

# lathby: valve controller

lathby opens and closes valves in the street. It is the one program that can leave a neighbourhood without water.

> **Never send a valve order a second time because nothing seems to happen.** A repeated order can move a valve that has already moved. Call the control room and have someone look at the valve.

| | |
|---|---|
| Owner | crew-thimble |
| Port | 9322 |
| Release | 5.2.6 |
| Time limit (`VALVE_ACK_DEADLINE`) | 60s production, 20s staging |
| Retries | none, on purpose |
| Largest body | 2 MiB |
| Rate limit | none configured |
| Copies | 3 production, 1 staging |
| Memory limit | 256Mi per copy |

lathby is the only service whose limit is *shorter* in staging: the valves there are simulated and answer at once.

## Calling it

| Method and path | Purpose | Success |
|---|---|---|
| `POST /api/v5/valve-orders` | Send an order | 201 |
| `GET /api/v5/valve-orders/{order_id}` | Look one up | 200 |

A 503 means the time limit was exceeded (LAT-E92). It does **not** mean the valve did not move. Do not put automatic retries in a client.

A valve reports its position only once it has stopped, and large valves use most of the time allowed. After the limit, lathby reports the order as open and a person decides (decision 3). The accepted price is a telephone call for every lost answer.

## Dependencies

- Calls: [mossop](mossop.md).
- Called by: no other service.
- **[dunmere](dunmere.md) must never call it.**

## When it is in trouble

| Sign | Meaning | Action |
|---|---|---|
| LAT-E92 | A valve was silent for the whole limit; the line gives its last known position | Call the control room. Do not resend |
| LAT-E97 | Order refused because a fitter has locked the valve | The line names the fitter; the request was not possible |
| Fewer than 3 copies, or a restart | Probably the 256Mi memory limit, which looks like a crash | Count the copies and check memory |

If you are stuck, wake crew-thimble.

See also: [on-call cheat sheet](../on-call-cheat-sheet.md), [limits and timeouts](../limits-and-timeouts.md).
