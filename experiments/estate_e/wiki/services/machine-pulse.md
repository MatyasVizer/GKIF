---
title: Machine pulse
origin: derived
derived_from:
  - repos/api-gateway/kong/kong.yml
  - repos/depot-ops/apps/machine_pulse/README.md
  - repos/depot-ops/apps/machine_pulse/machine-pulse.nomad.hcl
  - repos/depot-ops/apps/machine_pulse/lib/machine_pulse.ex
  - repos/depot-ops/apps/machine_pulse/service.datadog.yaml
  - repos/depot-ops/config/production.exs
  - repos/tech-guide/how-to/alerts/pulse-batch-timed-out.md
  - repos/tech-guide/how-to/release.md
  - repos/tech-guide/explanation/closed-doors.md
---

# Machine pulse

`machine-pulse` is a background worker. It collects engine hours, fuel levels and fault codes from the boxes fitted to the machines, and orders a repair when one is due.

| | |
|:--|:--|
| Owner | Fleet Engineering (`fleet-eng`, fleet-eng@wraxholme.example) |
| Code | `depot-ops/apps/machine_pulse`, Elixir |
| Version | 0.42.3 |
| Port | 4740, for the Nomad health check only |
| Production size | 2 instances, 320 MiB each |
| Staging | None |

The code is in the `depot-ops` repository, but the owner is Fleet Engineering, not Depot Engineering.

## Calling it

You cannot. It has no API and no gateway route. The open port only answers Nomad's TCP check.

## Limits

- Time limit: 80 s per batch in production (`pulse_batch_timeout`).
- Failed calls to other services are retried up to 5 times, more than any other service.

## Dependencies

It calls [machine-register](machine-register.md) and [workshop-queue](workshop-queue.md). It must never call [hire-desk](hire-desk.md).

## When it is in trouble

**`pulse_batch_timed_out`** means a batch was only partly read.

1. Check machine-register and workshop-queue.
2. Find out which machine has just come back into reception. Boxes in tunnels and basements are silent for weeks and then send everything at once. You can skip the backlog, since only the latest reading decides whether a repair is needed.
3. If it lasts more than about a quarter of the night, wake Fleet Engineering.

Do not raise the time limit to silence the alert.

**`pulse_unknown_box`** is not a fault. The box is not fitted to any known machine.

As there is no staging, changes go straight to production: read them twice. See [releases](../releases.md) and the [on-call cheat sheet](../on-call-cheat-sheet.md).
