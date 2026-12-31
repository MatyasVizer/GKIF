# Runbook: courier-booking

Books the van that fetches cool boxes from the practices, with our own drivers or with a carrier.

## Alert PICKUP_CONFIRM_TIMED_OUT

**Meaning.** The work was not done in time and has been dropped. The variable `PICKUP_CONFIRM_TIMEOUT_MS` in `back-office/infra/production/courier-booking.tf` sets the limit.

**First step.** Open the dashboard of the services it depends on. In most cases one of them is slow and courier-booking is only the messenger.

**Do not** raise the limit during an incident. Write down what you saw and raise it the next day, if at all.

## Alert PICKUP_OUTSIDE_AREA

**Meaning.** The request was understood and turned down. No restart will change that.

**First step.** Read the rest of the line, it names the entry. Send it to the people who entered it.

## Known pattern

If a carrier rejects everything, our contract number has changed. The depot has the new one on the wall.

## Baseline

- In production, courier-booking runs 2 replicas.
- In production, a request is aborted after 18 seconds.
- In staging, a request is aborted after 80 seconds.
- Memory cap per replica: 416 MiB
- Outgoing calls: no retries

## Escalation

Site Logistics is the owning team. Call them when the first steps have not helped.
