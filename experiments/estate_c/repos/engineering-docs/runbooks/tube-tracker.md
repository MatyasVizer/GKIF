# Runbook: tube-tracker

Reads the scans from the rack cameras and keeps the last known place of every tube in the building.

## Alert RACK_SCAN_TIMED_OUT

**Meaning.** The work was not done in time and has been dropped. The variable `RACK_SCAN_TIME_LIMIT` in `delivery/apps/tube-tracker/values-production.yaml` sets the limit.

**First step.** Open the dashboard of the services it depends on. In most cases one of them is slow and tube-tracker is only the messenger.

**Do not** raise the limit during an incident. Write down what you saw and raise it the next day, if at all.

## Alert RACK_SCAN_DUPLICATE_TUBE

**Meaning.** The request was understood and turned down. No restart will change that.

**First step.** Read the rest of the line, it names the entry. Send it to the people who entered it.

## Known pattern

If a whole rack disappears from the map, look at the camera above it. Wiping the lens has solved this more often than any deployment.

## Baseline

- In production, tube-tracker runs 2 replicas.
- In production, a request is aborted after 50 seconds.
- tube-tracker is not deployed to staging.
- Memory cap per replica: 640 MiB
- Outgoing calls: 5 retries

## Escalation

Specimen Desk is the owning team. Call them when the first steps have not helped.
