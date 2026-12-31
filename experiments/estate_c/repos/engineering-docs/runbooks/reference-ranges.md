# Runbook: reference-ranges

Knows which values are normal for which species, breed and age.

## Alert RANGE_LOOKUP_TIMED_OUT

**Meaning.** The work was not done in time and has been dropped. The variable `RANGE_LOOKUP_TIMEOUT_MS` in `delivery/apps/reference-ranges/values-production.yaml` sets the limit.

**First step.** Open the dashboard of its database. Nothing else stands behind this service.

**Do not** raise the limit during an incident. Write down what you saw and raise it the next day, if at all.

## Alert RANGE_TABLE_OVERLAP

**Meaning.** The request was understood and turned down. No restart will change that.

**First step.** Read the rest of the line, it names the entry. Send it to the people who entered it.

## Known pattern

Suddenly everything is abnormal? Someone has loaded a table in the wrong unit. The change log names the person; load the table before it once more.

## Baseline

- In production, reference-ranges runs 4 replicas.
- In production, a request is aborted after 600 milliseconds.
- In staging, a request is aborted after 1800 milliseconds.
- Memory cap per replica: 352 MiB

## Escalation

Clinical Data is the owning team. Call them when the first steps have not helped.
