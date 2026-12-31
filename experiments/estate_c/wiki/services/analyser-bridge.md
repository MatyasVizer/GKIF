---
title: Analyser bridge
origin: derived
derived_from:
  - repos/specimen-services/analyser-bridge/README.md
  - repos/specimen-services/analyser-bridge/catalog-info.yaml
  - repos/specimen-services/analyser-bridge/src/main/java/example/quillhaven/analyserbridge/AnalyserBridgeApplication.java
  - repos/specimen-services/contracts/analyser-bridge.openapi.yaml
  - repos/delivery/apps/analyser-bridge/values.yaml
  - repos/delivery/apps/analyser-bridge/values-production.yaml
  - repos/delivery/apps/analyser-bridge/values-staging.yaml
  - repos/engineering-docs/runbooks/analyser-bridge.md
  - repos/engineering-docs/rfcs/0009-instruments-repeat-the-bridge-does-not.md
  - repos/engineering-docs/rfcs/0013-each-service-sets-its-own-body-limit.md
  - repos/specimen-services/analyser-bridge/gradle.properties
  - repos/engineering-docs/docs/service-map.md
---

# Analyser bridge

`analyser-bridge` sits between the bench instruments and the platform. It understands each instrument's dialect and converts the output into runs the other services can use.

| | |
|---|---|
| Owner | Specimen Desk (`specimen-desk`) |
| Code | `specimen-services`, folder `analyser-bridge` (Java 21, Spring Boot) |
| Port | 6140 |
| Version | 5.4.3 |
| Runs on | Kubernetes, 3 replicas in production, 1 in staging |

## Calling it

| Call | Effect |
|---|---|
| `POST /v5/instrument-runs` | Deliver a run (201) |
| `GET /v5/instrument-runs/{runId}` | Read a run (200) |

A call that runs out of time returns 504 with the code `INSTRUMENT_RUN_TIMED_OUT`.

## Limits

| Limit | Value |
|---|---|
| Request timeout | 120 s in production, 180 s in staging (`INSTRUMENT_RUN_TIME_LIMIT`) |
| Rate limit | 3600 requests per minute per client |
| Request body | 25 MiB, the largest on the platform, because instruments may send curves |
| Memory per replica | 1344 MiB |
| Retries on outgoing calls | none |

## Dependencies

It calls [result-store](result-store.md) and [reagent-stock](reagent-stock.md). It must not call [sample-registration](sample-registration.md).

## Why it does not retry

A network fault once caused one run to be stored three times, by the instrument and by our own retries. RFC 9 settled it: the instrument keeps a run until it is accepted and sends it again itself, and the bridge never repeats. Duplicates cannot be found by checksum, because instruments round differently.

The same RFC forbids creating samples from here. A run with an unknown laboratory number is set aside for a person.

## When it is in trouble

- **`INSTRUMENT_RUN_TIMED_OUT`**: the run was not accepted in time. Check result-store and reagent-stock first, and do not raise the limit during the incident.
- **`INSTRUMENT_DIALECT_UNKNOWN`**: no driver is loaded for the dialect the instrument used. The log line names both. A restart does not help.
- **One instrument is quiet**: suspect its serial cable or its clock.
- **All instruments are quiet**: look at the bench network before the bridge.

If that does not help, call Specimen Desk.

## Good to know

Instruments report only when a run is finished. One that has been silent for half a morning may just be working.
