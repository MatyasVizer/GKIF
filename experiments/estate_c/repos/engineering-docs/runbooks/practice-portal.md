# Runbook: practice-portal

The website where veterinary practices order tests, follow their samples and read their reports.

## Alert PORTAL_PAGE_TIMED_OUT

**Meaning.** The work was not done in time and has been dropped. The variable `PORTAL_PAGE_TIMEOUT_MS` in `practice-web/config/production.env` sets the limit.

**First step.** Open the dashboard of the services it depends on. In most cases one of them is slow and practice-portal is only the messenger.

**Do not** raise the limit during an incident. Write down what you saw and raise it the next day, if at all.

## Alert PORTAL_PRACTICE_SUSPENDED

**Meaning.** The request was understood and turned down. No restart will change that.

**First step.** Read the rest of the line, it names the entry. Send it to the people who entered it.

## Known pattern

If a single practice sees nothing, its contract has probably lapsed. If all of them see nothing, open the site from outside the building, because the office network has its own route.

## Baseline

- In production, practice-portal runs 8 replicas.
- In production, a request is aborted after 14 seconds.
- In staging, a request is aborted after 36 seconds.
- Memory cap per replica: 672 MiB
- Outgoing calls: 1 retry

## Escalation

Practice Experience is the owning team. Call them when the first steps have not helped.
