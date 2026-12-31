# Runbook: review-queue

Finds results that a machine should not release on its own and puts them in front of a vet.

## Alert REVIEW_STEP_TIMED_OUT

**Meaning.** The work was not done in time and has been dropped. The variable `REVIEW_CASE_TIMEOUT_MS` in `delivery/apps/review-queue/values-production.yaml` sets the limit.

**First step.** Open the dashboard of the services it depends on. In most cases one of them is slow and review-queue is only the messenger.

**Do not** raise the limit during an incident. Write down what you saw and raise it the next day, if at all.

## Alert REVIEW_NO_VET_QUALIFIED

**Meaning.** The request was understood and turned down. No restart will change that.

**First step.** Read the rest of the line, it names the entry. Send it to the people who entered it.

## Known pattern

A long queue with few vets signed in is a matter for the lab manager. A long queue with many vets signed in is a matter for us.

## Baseline

- In production, review-queue runs 2 replicas.
- In production, a request is aborted after 75 seconds.
- review-queue is not deployed to staging.
- Memory cap per replica: 832 MiB
- Outgoing calls: 3 retries

## Escalation

Clinical Data is the owning team. Call them when the first steps have not helped.
