# Runbook: test-billing

Writes a line on the practice's account for every test and sends the monthly statement.

## Alert ACCOUNT_POSTING_TIMED_OUT

**Meaning.** The work was not done in time and has been dropped. The variable `ACCOUNT_POSTING_TIMEOUT_MS` in `back-office/infra/production/test-billing.tf` sets the limit.

**First step.** Open the dashboard of the services it depends on. In most cases one of them is slow and test-billing is only the messenger.

**Do not** raise the limit during an incident. Write down what you saw and raise it the next day, if at all.

## Alert ACCOUNT_MONTH_CLOSED

**Meaning.** The request was understood and turned down. No restart will change that.

**First step.** Read the rest of the line, it names the entry. Send it to the people who entered it.

## Known pattern

A statement that looks too high is almost always a panel that was ordered as single tests. Reopen the month and let the lines be grouped anew.

## Baseline

- In production, test-billing runs 2 replicas.
- In production, a request is aborted after 22 seconds.
- In staging, a request is aborted after 45 seconds.
- Memory cap per replica: 544 MiB
- Outgoing calls: 3 retries

## Escalation

Finance Systems is the owning team. Call them when the first steps have not helped.
