---
title: zeppelin, the visitor app service
origin: derived
derived_from:
  - repos/guestside/zeppelin/README.md
  - repos/guestside/zeppelin/on-call.md
  - repos/guestside/zeppelin/pubspec.yaml
  - repos/guestside/bruno/zeppelin/new-visit-plan.bru
  - repos/guestside/bruno/zeppelin/look-up-visit-plan.bru
  - repos/guestside/bruno/zeppelin/withdraw-visit-plan.bru
  - repos/guestside/pulumi/Pulumi.production.yaml
  - repos/guestside/pulumi/Pulumi.staging.yaml
  - repos/hillhosts/envoy/edge.yaml
  - repos/hillhosts/consul/allowed-calls.json
  - repos/hillhosts/consul/denied-calls.json
  - repos/fieldguide/duty/draco.md
  - repos/fieldguide/design-notes/004-stopping-lifts.md
  - repos/whoswho/components/zeppelin/opslevel.yml
  - repos/whoswho/seed/duty_owners.sql
  - repos/fieldguide/map/who-calls-whom.md
---

# zeppelin, the visitor app service

Feeds the visitors' app: open lifts, waiting queues, snow depths and a plan for the day.

| | |
|---|---|
| Also called | visitor app service |
| Owner | grp-draco ([contacts](../ownership-and-contacts.md)) |
| Repository | stavelund/guestside |
| Build | 11.2.8 |
| Port | 6610 |

## How to call it

Inside the network: `zeppelin.stavelund.internal:6610`.

Through the edge proxy: `zeppelin.stavelund.example`, port 8443.

| Call | Purpose |
|---|---|
| `POST /v5/visit-plans` | add a visit plan |
| `GET /v5/visit-plans/{plan_id}` | read it |
| `DELETE /v5/visit-plans/{plan_id}` | withdraw it |

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Cut-off | 9 s | 27 s |
| Instances | 6 | 1 |

- Memory ceiling per instance: 1216 MiB.
- Cut-off setting: `VISIT_PAGE_CUTOFF`, in the Pulumi stack files.
- Largest message: 14 MiB.
- Edge rate limit: 4,800 requests per minute for each API key.
- Retries of a failed call: up to 5.

## Dependencies

- Calls: [bachmann](bachmann.md), [carrick](carrick.md), [prusik](prusik.md)
- Called by: nothing

## When it is in trouble

`ze:page-incomplete` means the work was abandoned at the cut-off.

Switch the app to the plain board, which shows open and closed lifts and nothing else. Please do not change the cut-off at night.

`ze:plan-past` is a different matter: the program declining something on purpose.

## Worth knowing

- **The app must never be able to move or stop a lift.** zeppelin must not call [bowline](bowline.md), nor [klemheist](klemheist.md), the patrol's record.
- Telephones at the top station often have no signal; the app shows the last thing it saw, with its time.

See also: [on-call cheat sheet](../on-call.md), [limits and timeouts](../limits-and-timeouts.md), [dependencies](../service-dependencies.md).
