---
title: munter, the gate checker
origin: derived
derived_from:
  - repos/gatehouse/services/munter/README.md
  - repos/gatehouse/services/munter/RUNBOOK.md
  - repos/gatehouse/model/munter.smithy
  - repos/gatehouse/infra/lib/munter-stack.ts
  - repos/gatehouse/infra/config/production.ts
  - repos/gatehouse/infra/config/staging.ts
  - repos/hillhosts/envoy/edge.yaml
  - repos/hillhosts/consul/allowed-calls.json
  - repos/hillhosts/consul/denied-calls.json
  - repos/fieldguide/duty/perseus.md
  - repos/fieldguide/design-notes/007-gates-in-doubt.md
  - repos/fieldguide/postmortems/queue-at-the-gates.md
  - repos/whoswho/components/munter/opslevel.yml
  - repos/whoswho/seed/duty_owners.sql
  - repos/fieldguide/map/who-calls-whom.md
---

# munter, the gate checker

Decides at each turnstile whether the card in somebody's pocket lets them through.

| | |
|---|---|
| Also called | gate checker |
| Owner | grp-perseus ([contacts](../ownership-and-contacts.md)) |
| Repository | stavelund/gatehouse |
| Build | 5.12.4 |
| Port | 6510 |

## How to call it

Inside the network: `munter.stavelund.internal:6510`.

Through the edge proxy: `munter.stavelund.example`, port 8443.

| Call | Purpose |
|---|---|
| `POST /v4/gate-scans` | create a gate scan (201) |
| `GET /v4/gate-scans/{scan_id}` | read it (200) |

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Cut-off | 350 ms | 900 ms |
| Instances | 8 | 1 |

- Memory ceiling per instance: 448 MiB.
- Cut-off setting: `gateScanCutoff`, in `gatehouse/infra/config/`.
- Largest message: 11 MiB.
- Edge rate limit: 5,400 requests per minute for each API key.
- Retries of a failed call: up to 2.

## Dependencies

- Calls: [bachmann](bachmann.md)
- Called by: [carrick](carrick.md)

## When it is in trouble

`mu:turnstile-undecided` means the work was abandoned at the cut-off.

Look for the one gate that answers slowly and switch it to free passage. The others carry on as before.

`mu:card-twice` is a different matter: the program refusing something. The line names what was refused.

## Worth knowing

- **Gates open when in doubt.** If it cannot decide, the gate opens and notes the card: a queue in the cold costs more than a free ride.
- It must not call [prusik](prusik.md).
- See the [28 December queue](../lessons-from-incidents.md).

See also: [on-call cheat sheet](../on-call.md), [limits and timeouts](../limits-and-timeouts.md), [dependencies](../service-dependencies.md).
