# Runbook: result-store

Holds one sheet per sample with all measured values, including those that no vet has looked at yet.

## Alert RESULT_QUERY_TIMED_OUT

**Meaning.** The work was not done in time and has been dropped. The variable `RESULT_QUERY_TIMEOUT_MS` in `delivery/apps/result-store/values-production.yaml` sets the limit.

**First step.** Open the dashboard of its database. Nothing else stands behind this service.

**Do not** raise the limit during an incident. Write down what you saw and raise it the next day, if at all.

## Alert RESULT_REVISION_CONFLICT

**Meaning.** The request was understood and turned down. No restart will change that.

**First step.** Read the rest of the line, it names the entry. Send it to the people who entered it.

## Known pattern

Slow sheets go together with the nightly export to the university. Stop the export, not the store.

## Baseline

- In production, result-store runs 5 replicas.
- In production, a request is aborted after 1500 milliseconds.
- In staging, a request is aborted after 4000 milliseconds.
- Memory cap per replica: 7168 MiB

## Escalation

Clinical Data is the owning team. Call them when the first steps have not helped.
