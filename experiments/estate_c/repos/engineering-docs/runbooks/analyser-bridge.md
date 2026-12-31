# Runbook: analyser-bridge

Speaks the dialects of the instruments on the bench and turns what they print into runs that the rest of the platform understands.

## Alert INSTRUMENT_RUN_TIMED_OUT

**Meaning.** The work was not done in time and has been dropped. The variable `INSTRUMENT_RUN_TIME_LIMIT` in `delivery/apps/analyser-bridge/values-production.yaml` sets the limit.

**First step.** Open the dashboard of the services it depends on. In most cases one of them is slow and analyser-bridge is only the messenger.

**Do not** raise the limit during an incident. Write down what you saw and raise it the next day, if at all.

## Alert INSTRUMENT_DIALECT_UNKNOWN

**Meaning.** The request was understood and turned down. No restart will change that.

**First step.** Read the rest of the line, it names the entry. Send it to the people who entered it.

## Known pattern

When one instrument stays quiet and the others do not, its serial cable or its clock is to blame. When all are quiet, look at the bench network before you look at the bridge.

## Baseline

- In production, analyser-bridge runs 3 replicas.
- In production, a request is aborted after 200 seconds.
- In staging, a request is aborted after 3 minutes.
- Memory cap per replica: 1344 MiB
- Outgoing calls: no retries

## Escalation

Clinical Data is the owning team. Call them when the first steps have not helped.
