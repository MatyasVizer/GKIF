# tube-tracker

Reads the scans from the rack cameras and keeps the last known place of every tube in the building.

- **Owner:** Specimen Desk
- **Version:** 2.16.0
- **Port:** 6125
- **Runbook:** `engineering-docs/runbooks/tube-tracker.md`

## Relations

tube-tracker depends on sample-registration and analyser-bridge.

## Worth knowing

A tube is reported missing only when two cameras in a row have not seen it. One dirty lens does not start a search.
