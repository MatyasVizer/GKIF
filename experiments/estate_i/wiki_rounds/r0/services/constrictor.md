---
title: constrictor, the equipment rental counter
origin: derived
derived_from:
  - repos/guestside/constrictor/README.md
  - repos/guestside/constrictor/on-call.md
  - repos/guestside/bruno/constrictor/new-rental.bru
  - repos/guestside/bruno/constrictor/look-up-rental.bru
  - repos/guestside/bruno/constrictor/withdraw-rental.bru
  - repos/guestside/pulumi/Pulumi.production.yaml
  - repos/guestside/pulumi/Pulumi.staging.yaml
  - repos/hillhosts/envoy/edge.yaml
  - repos/hillhosts/consul/allowed-calls.json
  - repos/hillhosts/consul/denied-calls.json
  - repos/fieldguide/duty/draco.md
  - repos/whoswho/components/constrictor/opslevel.yml
  - repos/whoswho/seed/duty_owners.sql
  - repos/fieldguide/map/who-calls-whom.md
---

# constrictor, the equipment rental counter

Books skis, boards, boots and helmets and remembers the binding settings for each skier.

| | |
|---|---|
| Also called | equipment rental counter |
| Owner | grp-draco ([contacts](../ownership-and-contacts.md)) |
| Repository | stavelund/guestside |
| Build | 3.21.0 |
| Port | 6620 |

## How to call it

Inside the network: `constrictor.stavelund.internal:6620`.

Through the edge proxy: `constrictor.stavelund.example`, port 8443.

| Call | Purpose |
|---|---|
| `POST /v1/rentals` | add a rental |
| `GET /v1/rentals/{rental_id}` | read it |
| `DELETE /v1/rentals/{rental_id}` | withdraw it |

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Cut-off | 18 s | 41 s |
| Instances | 3 | 1 |

- Memory ceiling per instance: 2304 MiB.
- Cut-off setting: `rental-booking-cutoff`, in the Pulumi stack files.
- Largest message: 16 MiB.
- Edge rate limit: 270 requests per minute for each API key.
- Retries of a failed call: none configured and none documented.

## Dependencies

- Calls: [bachmann](bachmann.md), [sheepshank](sheepshank.md)
- Called by: [turkshead](turkshead.md)

## When it is in trouble

`co:fitting-not-saved` means the work was abandoned at the cut-off.

Use the paper fitting cards. **Never guess a binding setting from last season's record.** Please do not change the cut-off at night.

`co:stock-gone` is a different matter: the program declining something on purpose.

## Worth knowing

- Binding settings are kept per skier and season. The weight a skier gives is often optimistic.

See also: [on-call cheat sheet](../on-call.md), [limits and timeouts](../limits-and-timeouts.md), [dependencies](../service-dependencies.md).
