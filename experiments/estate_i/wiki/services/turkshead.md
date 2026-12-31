---
title: turkshead, the takings reconciler
origin: derived
derived_from:
  - repos/gatehouse/services/turkshead/README.md
  - repos/gatehouse/services/turkshead/RUNBOOK.md
  - repos/gatehouse/infra/lib/turkshead-stack.ts
  - repos/gatehouse/infra/bin/app.ts
  - repos/gatehouse/infra/config/production.ts
  - repos/gatehouse/infra/config/staging.ts
  - repos/hillhosts/envoy/edge.yaml
  - repos/hillhosts/consul/allowed-calls.json
  - repos/hillhosts/consul/denied-calls.json
  - repos/fieldguide/duty/perseus.md
  - repos/whoswho/components/turkshead/opslevel.yml
  - repos/whoswho/seed/duty_owners.sql
  - repos/fieldguide/map/who-calls-whom.md
---

# turkshead, the takings reconciler

Compares at night what the windows, the web shop and the hire counter say they took with what the bank says.

| | |
|---|---|
| Also called | takings reconciler |
| Owner | grp-perseus ([contacts](../ownership-and-contacts.md)) |
| Repository | stavelund/gatehouse |
| Build | 1.6.13 |
| Port | 6530 |

## How to call it

Inside the network: `turkshead.stavelund.internal:6530`.

It has no route on the edge proxy.

The sources describe no API of its own.

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Cut-off | 2400 s | not deployed |
| Instances | 1 | not deployed |

- Memory ceiling per instance: 6144 MiB.
- Cut-off setting: `takingsCloseCutoff`, in `gatehouse/infra/config/production.ts`.
- Largest message: not stated.
- Edge rate limit: none configured (not on the edge).
- Retries of a failed call: up to 6.

## Dependencies

- Calls: [bachmann](bachmann.md), [constrictor](constrictor.md)
- Called by: nothing

## When it is in trouble

`tu:books-open` means the work was abandoned at the cut-off.

Nothing has to be done at night. In the morning, run it for one till at a time and find the one that differs.

`tu:till-differs` is a different matter: the program refusing something. The line names what was refused.

## Worth knowing

- Cash from the mountain restaurant arrives a day late, on the first cabin down. That is expected.
- There is no staging configuration, so the stack is not created there.

See also: [on-call cheat sheet](../on-call.md), [limits and timeouts](../limits-and-timeouts.md), [dependencies](../service-dependencies.md).
