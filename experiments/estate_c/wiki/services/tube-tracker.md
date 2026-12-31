---
title: Tube tracker
origin: derived
derived_from:
  - repos/specimen-services/tube-tracker/README.md
  - repos/specimen-services/tube-tracker/catalog-info.yaml
  - repos/specimen-services/tube-tracker/src/main/java/example/quillhaven/tubetracker/TubeTrackerApplication.java
  - repos/delivery/apps/tube-tracker/values.yaml
  - repos/delivery/apps/tube-tracker/values-production.yaml
  - repos/engineering-docs/runbooks/tube-tracker.md
  - repos/engineering-docs/docs/service-map.md
  - repos/specimen-services/tube-tracker/gradle.properties
  - repos/engineering-docs/docs/shipping-a-release.md
---

# Tube tracker

`tube-tracker` processes the scans of the rack cameras and remembers where each tube in the building was last seen.

| | |
|---|---|
| Owner | Specimen Desk (`specimen-desk`) |
| Code | `specimen-services`, folder `tube-tracker` (Java 21, Spring Boot) |
| Port | 6125 |
| Version | 2.16.0 |
| Runs on | Kubernetes, 2 replicas in production, not deployed to staging |

## Calling it

You cannot. It is a worker and publishes no API.

## Limits

| Limit | Value |
|---|---|
| Time limit per scan | 50 s in production (`RACK_SCAN_TIME_LIMIT`) |
| Memory per replica | 480 MiB |
| Retries on outgoing calls | 5 |

It has no ingress, so there is no rate limit or body limit.

## Dependencies

It calls [sample-registration](sample-registration.md). No service calls it. It must not call [test-billing](test-billing.md).

## When it is in trouble

- **`RACK_SCAN_TIMED_OUT`**: a rack was given up with some positions unread; the log line gives the rack and the number of positions. Look at sample-registration first. Do not raise the limit during the incident.
- **`RACK_SCAN_DUPLICATE_TUBE`**: the same tube was seen in two racks. The log line names the tube and both racks; hand it to the people who can check them. A restart changes nothing.
- **A whole rack has vanished from the map**: inspect the camera above it and wipe the lens before you suspect the software.

If that does not help, call Specimen Desk.

## Good to know

A tube counts as missing only after two cameras in a row have failed to see it, so a single dirty lens does not trigger a search.

Because there is no staging deployment, a new version skips the [staging soak](../releases.md).
