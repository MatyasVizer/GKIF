---
title: sheepshank, the guest messenger
origin: derived
derived_from:
  - repos/guestside/sheepshank/README.md
  - repos/guestside/sheepshank/on-call.md
  - repos/guestside/bruno/sheepshank/new-message.bru
  - repos/guestside/bruno/sheepshank/look-up-message.bru
  - repos/guestside/pulumi/Pulumi.production.yaml
  - repos/guestside/pulumi/Pulumi.staging.yaml
  - repos/hillhosts/envoy/edge.yaml
  - repos/hillhosts/consul/allowed-calls.json
  - repos/hillhosts/consul/denied-calls.json
  - repos/fieldguide/duty/draco.md
  - repos/fieldguide/design-notes/007-gates-in-doubt.md
  - repos/whoswho/components/sheepshank/opslevel.yml
  - repos/whoswho/seed/duty_owners.sql
  - repos/fieldguide/map/who-calls-whom.md
---

# sheepshank, the guest messenger

Sends text messages and electronic mail: storm warnings, receipts and the odd lost glove.

| | |
|---|---|
| Also called | guest messenger |
| Owner | grp-draco ([contacts](../ownership-and-contacts.md)) |
| Repository | stavelund/guestside |
| Build | 2.13.6 |
| Port | 6630 |

## How to call it

Inside the network: `sheepshank.stavelund.internal:6630`.

Through the edge proxy: `sheepshank.stavelund.example`, port 8443.

| Call | Purpose |
|---|---|
| `POST /v1/outbound-messages` | add a message |
| `GET /v1/outbound-messages/{message_id}` | read it |

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Cut-off | 32 s | 65 s |
| Instances | 2 | 1 |

- Memory ceiling per instance: 576 MiB.
- Cut-off setting: `MESSAGE_SEND_CUTOFF`, in the Pulumi stack files.
- Largest message: 24 MiB.
- Edge rate limit: 1,950 requests per minute for each API key.
- Retries of a failed call: none configured and none documented.

## Dependencies

- Calls: nothing
- Called by: [prusik](prusik.md), [klemheist](klemheist.md), [bachmann](bachmann.md), [constrictor](constrictor.md)
- **Must not** be called by: [bowline](bowline.md)

## When it is in trouble

`sh:carrier-slow` means the work was abandoned at the cut-off.

Put warnings on the boards at the valley station and on the radio. Receipts can wait. Please do not change the cut-off at night.

`sh:number-refused` is a different matter: the program declining something on purpose.

## Worth knowing

- Foreign telephone numbers without a country code are treated as local, which is wrong about one time in five.
- Messages to visitors are sent by the program that knows why.

See also: [on-call cheat sheet](../on-call.md), [limits and timeouts](../limits-and-timeouts.md), [dependencies](../service-dependencies.md).
