# Runbook: sample-registration

Gives every tube that arrives a laboratory number and ties it to an animal, an owner and the tests that were ordered.

## Alert REGISTRATION_TIMED_OUT

**Meaning.** The work was not done in time and has been dropped. The variable `REGISTRATION_TIME_LIMIT` in `delivery/apps/sample-registration/values-production.yaml` sets the limit.

**First step.** Open the dashboard of the services it depends on. In most cases one of them is slow and sample-registration is only the messenger.

**Do not** raise the limit during an incident. Write down what you saw and raise it the next day, if at all.

## Alert REGISTRATION_SPECIES_MISSING

**Meaning.** The request was understood and turned down. No restart will change that.

**First step.** Read the rest of the line, it names the entry. Send it to the people who entered it.

## Known pattern

Queues at the reception desk with a healthy service usually mean that the label printers are out of ribbon. The desk cannot save a sample until its label has been confirmed.

## Baseline

- In production, sample-registration runs 6 replicas.
- In production, a request is aborted after 8 seconds.
- In staging, a request is aborted after 15 seconds.
- Memory cap per replica: 960 MiB
- Outgoing calls: 2 retries

## Escalation

Specimen Desk is the owning team. Call them when the first steps have not helped.
