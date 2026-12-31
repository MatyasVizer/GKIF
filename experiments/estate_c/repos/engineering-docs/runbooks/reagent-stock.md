# Runbook: reagent-stock

Counts what is on the shelves, warns before a reagent runs out and blocks batches past their date.

## Alert SHELF_COUNT_TIMED_OUT

**Meaning.** The work was not done in time and has been dropped. The variable `SHELF_COUNT_TIMEOUT_MS` in `back-office/infra/production/reagent-stock.tf` sets the limit.

**First step.** Open the dashboard of the services it depends on. In most cases one of them is slow and reagent-stock is only the messenger.

**Do not** raise the limit during an incident. Write down what you saw and raise it the next day, if at all.

## Alert SHELF_BATCH_EXPIRED

**Meaning.** The request was understood and turned down. No restart will change that.

**First step.** Read the rest of the line, it names the entry. Send it to the people who entered it.

## Known pattern

A count below zero means that somebody took a bottle without scanning it. Count the shelf and enter the number; do not correct single movements.

## Baseline

- In production, reagent-stock runs 3 replicas.
- In production, a request is aborted after 11 seconds.
- In staging, a request is aborted after 33 seconds.
- Memory cap per replica: 288 MiB
- Outgoing calls: 2 retries

## Escalation

Finance Systems is the owning team. Call them when the first steps have not helped.
