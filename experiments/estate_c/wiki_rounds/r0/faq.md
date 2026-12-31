---
title: Frequently asked questions
origin: derived
derived_from:
  - repos/engineering-docs/docs/support-rota.md
  - repos/engineering-docs/docs/shipping-a-release.md
  - repos/engineering-docs/docs/timeouts-and-quotas.md
  - repos/engineering-docs/docs/service-map.md
  - repos/engineering-docs/docs/teams.md
  - repos/engineering-docs/rfcs/0004-unsigned-results-stay-inside.md
  - repos/engineering-docs/rfcs/0009-instruments-repeat-the-bridge-does-not.md
  - repos/engineering-docs/rfcs/0013-each-service-sets-its-own-body-limit.md
  - repos/engineering-docs/runbooks/analyser-bridge.md
  - repos/engineering-docs/runbooks/reagent-stock.md
  - repos/engineering-docs/runbooks/test-billing.md
  - repos/specimen-services/sample-registration/README.md
  - repos/specimen-services/tube-tracker/README.md
  - repos/specimen-services/analyser-bridge/README.md
  - repos/clinical/src/ResultStore/README.md
  - repos/clinical/src/ReferenceRanges/README.md
  - repos/clinical/src/ReviewQueue/README.md
  - repos/practice-web/README.md
  - repos/report-composer/README.md
  - repos/back-office/packages/test-billing/README.md
  - repos/back-office/packages/courier-booking/README.md
  - repos/back-office/packages/reagent-stock/README.md
  - repos/delivery/README.md
  - repos/delivery/apps/practice-portal/values-production.yaml
  - repos/engineering-docs/runbooks/practice-portal.md
  - repos/engineering-docs/runbooks/report-composer.md
  - repos/delivery/apps/practice-portal/values.yaml
---

# Frequently asked questions

## Calling services

### Can the portal read a value straight from result-store?

No. The store also holds values no vet has signed, and RFC 4 forbids the call. Get a report from [report-composer](services/report-composer.md) instead.

### I read a sheet and my correction is missing. Why?

[result-store](services/result-store.md) returns the latest revision a vet has signed. Yours is probably still unsigned. Ask for drafts if you need to see it.

### How do I undo a sample registration?

Call `POST /v2/samples/{sampleId}/withdrawal` on [sample-registration](services/sample-registration.md), port 6110. It works only until the first test has begun. There is no `DELETE`.

### How do I cancel a pickup?

Call `DELETE /v3/pickups/{pickupId}` on [courier-booking](services/courier-booking.md), port 7726.

### How do I call review-queue or tube-tracker?

You do not. Both are workers without an API. Port 5238 of review-queue serves only its health check.

### Do I have to use gRPC for result-store and reference-ranges?

No. The same calls are open over HTTP, on ports 5210 and 5224. See the [API reference](api-reference.md#grpc).

### My call to test-billing timed out. Can I send it again?

Not blindly. A line posted twice is charged twice. Check whether the line exists first. [test-billing](services/test-billing.md) itself makes no retries for the same reason.

### The range came back with a remark. Can I ignore it?

No. It means there was no range for the breed and you got the one for the species. For breeds such as greyhounds that difference matters.

## Limits

### How large can a request be?

It depends on the service, from 1 MiB for reference-ranges to 25 MiB for analyser-bridge. The [full list](limits-and-timeouts.md#rate-limits-and-body-sizes) has them all.

### I need a larger body limit. Whom do I ask?

Open a pull request on the deployment file and explain the reason there. Each service sets its own limit (RFC 13).

### Why did my call work in staging and time out in production?

Production limits are shorter. For result-store it is 1500 ms against 4000 ms. Staging gets more time because its database is small.

### Which services have no rate limit?

Among those with an API, only test-billing. The strictest is courier-booking with 150 requests per minute per client.

### Why does report-composer need 3072 MiB?

It draws charts in a headless browser.

## Configuration and releases

### Where do I change a timeout?

For Kubernetes services, in `delivery/apps/<service>/values-production.yaml`. For the back office, in `back-office/infra/production/<service>.tf`. For the portal, in `practice-web/config/production.env`. [Configuration](configuration.md) has the variable names.

### I changed the portal's values in `delivery` but the timeout is the same. Why?

The portal's environment variables come from `practice-web/config/`. In `delivery` you find only its replicas, image, memory and ingress limits.

### How long must a release stay in staging?

36 hours, so that it goes through one night of instrument runs. tube-tracker and review-queue skip this because they are not in staging. See [releases](releases.md).

### Where do I have to change the version number?

In the build file, the deployment and the README, all in one pull request.

### How soon is a merge in `delivery` live?

Within minutes. Argo CD applies it.

## On call

### How quickly must I acknowledge a page?

Within 8 minutes.

### Can I raise the timeout to stop the alerts?

Not during the incident. Note what you saw and propose a change the next day.

### Will a restart help?

Not when the code reports a refused request, such as `REPORT_SHEET_UNSIGNED` or `ACCOUNT_MONTH_CLOSED`. The [cheat sheet](on-call-cheat-sheet.md) lists these codes separately.

### May I open a patient record while investigating?

If you do, it is recorded in the audit trail for 400 days. That holds for the engineer on call too.

### Who owns the service that is broken?

See [ownership and contacts](ownership-and-contacts.md). Take care with `back-office`, where two teams share one repository.

## In the lab

### There are laboratory numbers without a sample. Is that a bug?

No. The number is printed before the sample is saved. An unused number is never given out again.

### An instrument has sent nothing for hours. Is it broken?

Not necessarily, as instruments report only when a run is finished. If the others are sending, check its serial cable and its clock.

### Why does analyser-bridge not retry?

The instruments already do. When both repeated, one run was stored three times (RFC 9).

### Why has a tube not been reported missing?

[tube-tracker](services/tube-tracker.md) waits until two cameras in a row have not seen it.

### Why does an urgent case wait behind others in the review queue?

Urgent cases overtake only within the same species.

### The shelf is full but the count says it is empty. Who is right?

Probably the count. Opened bottles count as empty after the date written on them by hand. If the count is below zero, somebody took a bottle without scanning it.

### Two carts in the portal overwrite each other. Is that a bug?

Usually not. A practice shares one login, so it is most likely two assistants at two desks.

### Why is a practice's statement higher than expected?

Almost always because a panel was ordered as single tests. Reopen the month in test-billing and have the lines grouped again.
