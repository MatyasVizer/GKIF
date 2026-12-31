---
title: Pampero
origin: derived
derived_from:
  - repos/commercial/README.md
  - repos/commercial/pampero/config/default.json5
  - repos/commercial/pampero/config/production.json5
  - repos/commercial/pampero/src/main.ts
  - repos/commercial/pampero/src/faults.ts
  - repos/signal-infra/cluster/production.tfvars
  - repos/signal-infra/cluster/staging.tfvars
  - repos/studio-manual/docs/on-call/tango.md
  - repos/studio-manual/docs/lists/waiting.md
---

# Pampero, the royalty clerk

Pampero adds up which songs were played each month and reports them to the collecting societies. A song counts from its thirty-first second, even if the presenter talked over the beginning.

| | |
|---|---|
| Owner | Tango |
| Release | 2.4.7 |
| Repository | `commercial` (TypeScript on Node) |
| Runs in | cluster, 2 copies, **production only** |
| Port | 23320 (health check only) |
| Memory limit | 5120 MiB per copy |

There is no staging copy, because we have no test collecting societies to send reports to.

## Calling it

You cannot. Pampero wakes up by itself on the first of the month.

## Limits and timeouts

The max wait in production is 1800 s (30 minutes), the longest of all services. The setting is `royaltyRunMaxWait`, in milliseconds (1800000). The sources give no retry count for pampero.

## Dependencies

- Calls [chinook](chinook.md) and [tramontana](tramontana.md).
- No other service calls it.

## When it is in trouble

**`ROY3208`: a royalty run was not completed within the max wait.** Nothing is urgent before the tenth of the month. Start the run again for one station at a time and compare the sums with last month's.

**`ROY3219`: the run contains a song without a composer.** This is a refusal. Pass it to whoever sent the request.

## Changing it

The societies want a file in a format from 1994. Leave the code that writes it alone. With no staging copy, a [release](../releases.md) of pampero cannot be tried there first.
