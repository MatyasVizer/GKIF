---
title: Sample registration
origin: derived
derived_from:
  - repos/specimen-services/sample-registration/README.md
  - repos/specimen-services/sample-registration/catalog-info.yaml
  - repos/specimen-services/sample-registration/src/main/java/example/quillhaven/sampleregistration/SampleRegistrationApplication.java
  - repos/specimen-services/contracts/sample-registration.openapi.yaml
  - repos/delivery/apps/sample-registration/values.yaml
  - repos/delivery/apps/sample-registration/values-production.yaml
  - repos/delivery/apps/sample-registration/values-staging.yaml
  - repos/engineering-docs/runbooks/sample-registration.md
  - repos/engineering-docs/docs/service-map.md
  - repos/engineering-docs/rfcs/0009-instruments-repeat-the-bridge-does-not.md
  - repos/specimen-services/sample-registration/gradle.properties
  - repos/delivery/apps/tube-tracker/values-production.yaml
  - repos/back-office/infra/production/courier-booking.tf
---

# Sample registration

`sample-registration` is where a tube enters the platform. It assigns the laboratory number and links the tube to the animal, its owner and the ordered tests.

| | |
|---|---|
| Owner | Specimen Desk (`specimen-desk`) |
| Code | `specimen-services`, folder `sample-registration` (Java 21, Spring Boot) |
| Port | 6110 |
| Version | 7.3.1 |
| Runs on | Kubernetes, 6 replicas in production, 1 in staging |

## Calling it

| Call | Effect |
|---|---|
| `POST /v2/samples` | Register a sample (201) |
| `GET /v2/samples/{sampleId}` | Read a sample (200) |
| `POST /v2/samples/{sampleId}/withdrawal` | Take a sample back (204); only possible until the first test has begun |

There is no `DELETE`; withdrawal is the way to undo a registration. A call that runs out of time returns 504 with the code `REGISTRATION_TIMED_OUT`.

Inside the cluster the address is `http://sample-registration.specimen-services.svc:6110`. From the back office on ECS it is `http://sample-registration.k8s.quillhaven.internal:6110`.

## Limits

| Limit | Value |
|---|---|
| Request timeout | 8 s in production, 24 s in staging (`REGISTRATION_TIME_LIMIT`) |
| Rate limit | 1300 requests per minute per client |
| Request body | 12 MiB |
| Memory per replica | 960 MiB |
| Retries on outgoing calls | 2 |

## Dependencies

It calls [result-store](result-store.md) and [test-billing](test-billing.md). It is called by [tube-tracker](tube-tracker.md), [practice-portal](practice-portal.md) and [courier-booking](courier-booking.md).

[analyser-bridge](analyser-bridge.md) must not call it: an instrument is not allowed to create samples. See [service dependencies](../service-dependencies.md#forbidden-calls).

## When it is in trouble

- **`REGISTRATION_TIMED_OUT`**: the sample was not saved. The log line names the upstream service that stayed silent. Check the dashboards of result-store and test-billing first, and leave the limit alone during the incident.
- **`REGISTRATION_SPECIES_MISSING`**: an order asks for a test without giving a species. Restarting does not help; pass the order number and test code to whoever entered the order.
- **Queue at reception, service healthy**: check the ribbon in the label printers. A sample cannot be saved until its label is confirmed.

If that does not help, call Specimen Desk.

## Good to know

The number is printed before the sample is saved, so gaps (numbers with no sample) are normal. A number is never reused.
