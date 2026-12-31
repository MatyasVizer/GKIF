---
title: bachmann, the pass office
origin: derived
derived_from:
  - repos/gatehouse/services/bachmann/README.md
  - repos/gatehouse/services/bachmann/RUNBOOK.md
  - repos/gatehouse/model/bachmann.smithy
  - repos/gatehouse/infra/lib/bachmann-stack.ts
  - repos/gatehouse/infra/config/production.ts
  - repos/gatehouse/infra/config/staging.ts
  - repos/hillhosts/envoy/edge.yaml
  - repos/hillhosts/consul/allowed-calls.json
  - repos/hillhosts/consul/denied-calls.json
  - repos/fieldguide/duty/perseus.md
  - repos/whoswho/components/bachmann/opslevel.yml
  - repos/whoswho/seed/duty_owners.sql
  - repos/fieldguide/map/who-calls-whom.md
---

# bachmann, the pass office

Sells day, week and season passes, at the windows and on the web, and writes them on to the cards.

| | |
|---|---|
| Also called | pass office |
| Owner | grp-perseus ([contacts](../ownership-and-contacts.md)) |
| Repository | stavelund/gatehouse |
| Build | 9.4.7 |
| Port | 6520 |

## How to call it

Inside the network: `bachmann.stavelund.internal:6520`.

Through the edge proxy: `bachmann.stavelund.example`, port 8443.

| Call | Purpose |
|---|---|
| `POST /v2/pass-orders` | create a pass order (201) |
| `GET /v2/pass-orders/{order_id}` | read it (200) |
| `DELETE /v2/pass-orders/{order_id}` | cancel it (204) |

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Cut-off | 12 s | 29 s |
| Instances | 5 | 1 |

- Memory ceiling per instance: 1664 MiB.
- Cut-off setting: `passSaleCutoff`, in `gatehouse/infra/config/`.
- Largest message: 12 MiB.
- Edge rate limit: 840 requests per minute for each API key.
- Retries of a failed call: up to 4.

## Dependencies

- Calls: [sheepshank](sheepshank.md)
- Called by: [munter](munter.md), [turkshead](turkshead.md), [zeppelin](zeppelin.md), [constrictor](constrictor.md)
- **Must not** be called by: [sheetbend](sheetbend.md)

## When it is in trouble

`ba:sale-unsettled` means the work was abandoned at the cut-off.

Check the card printer before anything else. Sell paper vouchers at the windows and turn them into passes later.

`ba:card-spoiled` is a different matter: the program refusing something. The line names what was refused.

## Worth knowing

- A child's pass is priced by year of birth, not age on the day. Parents argue about this each December.

See also: [on-call cheat sheet](../on-call.md), [limits and timeouts](../limits-and-timeouts.md), [dependencies](../service-dependencies.md).
