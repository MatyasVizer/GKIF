# Runbook: report-composer

Builds the PDF that a practice receives, with the values, the normal span beside them and the vet's comment.

## Alert REPORT_BUILD_TIMED_OUT

**Meaning.** The work was not done in time and has been dropped. The variable `REPORT_BUILD_TIMEOUT_MS` in `delivery/apps/report-composer/values-production.yaml` sets the limit.

**First step.** Open the dashboard of the services it depends on. In most cases one of them is slow and report-composer is only the messenger.

**Do not** raise the limit during an incident. Write down what you saw and raise it the next day, if at all.

## Alert REPORT_SHEET_UNSIGNED

**Meaning.** The request was understood and turned down. No restart will change that.

**First step.** Read the rest of the line, it names the entry. Send it to the people who entered it.

## Known pattern

Reports with empty charts come from fonts that are missing in the image. Go back to the previous image and tell the owners.

## Baseline

- In production, report-composer runs 3 replicas.
- In production, a request is aborted after 90 seconds.
- In staging, a request is aborted after 150 seconds.
- Memory cap per replica: 3072 MiB
- Outgoing calls: 4 retries

## Escalation

Practice Experience is the owning team. Call them when the first steps have not helped.
