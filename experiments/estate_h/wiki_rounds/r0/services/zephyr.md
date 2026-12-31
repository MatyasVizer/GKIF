---
title: Zephyr
origin: derived
derived_from:
  - repos/listeners/zephyr/README.md
  - repos/listeners/zephyr/src/main/resources/openapi/documentation.yaml
  - repos/listeners/zephyr/src/main/resources/application.yaml
  - repos/listeners/zephyr/src/main/resources/application-production.yaml
  - repos/listeners/zephyr/src/main/resources/application-staging.yaml
  - repos/listeners/zephyr/src/main/kotlin/Faults.kt
  - repos/signal-infra/cluster/production.tfvars
  - repos/signal-infra/cluster/staging.tfvars
  - repos/studio-manual/docs/lists/edge.md
  - repos/studio-manual/docs/on-call/kilo.md
  - repos/studio-manual/docs/picture/calls-we-do-not-make.md
  - repos/studio-manual/docs/picture/from-microphone-to-ear.md
---

# Zephyr, listener accounts

Zephyr knows who has signed up, which stations they like and whether they want our letter. Names are optional and about a third of listeners leave theirs out, so do not rely on the field.

| | |
|---|---|
| Owner | Kilo |
| Release | 8.0.3 |
| Repository | `listeners` (Kotlin, Ktor) |
| Runs in | cluster, 4 copies in production, 1 in staging |
| Port | 24420 |
| Memory limit | 640 MiB per copy |

## Calling it

Inside the network only: `http://zephyr.calderwick.lan:24420`. The edge does not route to zephyr, since the accounts are nobody else's business.

| Request | Purpose | Success |
|---|---|---|
| `POST /v1/listeners` | store a listener | 201 |
| `GET /v1/listeners/{listener_id}` | read a listener | 200 |

When the max wait is over, the answer is 503.

## Limits and timeouts

| | Production | Staging |
|---|---|---|
| Max wait (`signInMaxWait`) | 1100 ms | 3200 ms |

- Largest request body: 4 MiB. Zephyr checks this itself (`maxBodyBytes`, 4194304).
- No request rate limit at the edge, because no outside traffic arrives.

## Dependencies

- Needs no other service.
- Called by [solano](solano.md).
- [Levanter](levanter.md) must not call it. Advertisers never get to know who listens.

## When it is in trouble

**`LSN4101`: a listener was not signed in within the max wait.** The station is in no danger, since the app plays without an account. Check whether the letter is being sent, because that reads all accounts in one go.

**`LSN4113`: the listener has asked to be forgotten.** This is a refusal. Pass it to whoever sent the request.
