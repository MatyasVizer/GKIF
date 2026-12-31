---
title: On-call cheat sheet
origin: derived
derived_from:
  - repos/engineering-docs/docs/support-rota.md
  - repos/engineering-docs/docs/service-map.md
  - repos/engineering-docs/docs/teams.md
  - repos/engineering-docs/postmortems/2026-03-17-the-quiet-review-queue.md
  - repos/engineering-docs/runbooks/analyser-bridge.md
  - repos/engineering-docs/runbooks/courier-booking.md
  - repos/engineering-docs/runbooks/practice-portal.md
  - repos/engineering-docs/runbooks/reagent-stock.md
  - repos/engineering-docs/runbooks/reference-ranges.md
  - repos/engineering-docs/runbooks/report-composer.md
  - repos/engineering-docs/runbooks/result-store.md
  - repos/engineering-docs/runbooks/review-queue.md
  - repos/engineering-docs/runbooks/sample-registration.md
  - repos/engineering-docs/runbooks/test-billing.md
  - repos/engineering-docs/runbooks/tube-tracker.md
  - repos/specimen-services/sample-registration/src/main/java/example/quillhaven/sampleregistration/SampleRegistrationApplication.java
  - repos/specimen-services/tube-tracker/src/main/java/example/quillhaven/tubetracker/TubeTrackerApplication.java
  - repos/specimen-services/analyser-bridge/src/main/java/example/quillhaven/analyserbridge/AnalyserBridgeApplication.java
  - repos/specimen-services/analyser-bridge/README.md
  - repos/clinical/src/ResultStore/Program.cs
  - repos/clinical/src/ReferenceRanges/Program.cs
  - repos/clinical/src/ReviewQueue/Program.cs
  - repos/practice-web/src/main.ts
  - repos/report-composer/src/main.ts
  - repos/back-office/packages/test-billing/src/main.ts
  - repos/back-office/packages/courier-booking/src/main.ts
  - repos/back-office/packages/reagent-stock/src/main.ts
---

# On-call cheat sheet

One engineer carries the phone for all eleven services, for 7 days. Handover is on Wednesday at noon.

## When the phone rings

1. **Acknowledge within 8 minutes.** The lab bench is standing still.
2. **Look up the code** from the alert in the tables below.
3. **Tell the shift leader in the lab** what you know, in plain words.
4. **Open a ticket for the owning team** afterwards, even if everything has recovered.

**Never raise a time limit during an incident.** Write down what you saw and discuss it the next day.

## The service was too slow

The work was dropped. The service in the alert is often only the messenger, so look at what it depends on.

| Code | Service | Limit in production | Look first at | Team |
|---|---|---|---|---|
| `REGISTRATION_TIMED_OUT` | [sample-registration](services/sample-registration.md) | 8 s | result-store, test-billing | Specimen Desk |
| `RACK_SCAN_TIMED_OUT` | [tube-tracker](services/tube-tracker.md) | 50 s | sample-registration | Specimen Desk |
| `INSTRUMENT_RUN_TIMED_OUT` | [analyser-bridge](services/analyser-bridge.md) | 2 min | result-store, reagent-stock | Specimen Desk |
| `RESULT_QUERY_TIMED_OUT` | [result-store](services/result-store.md) | 1500 ms | its database, the university export | Clinical Data |
| `RANGE_LOOKUP_TIMED_OUT` | [reference-ranges](services/reference-ranges.md) | 600 ms | its database | Clinical Data |
| `REVIEW_STEP_TIMED_OUT` | [review-queue](services/review-queue.md) | 75 s | result-store, reference-ranges | Clinical Data |
| `PORTAL_PAGE_TIMED_OUT` | [practice-portal](services/practice-portal.md) | 14 s | sample-registration, report-composer, courier-booking | Practice Experience |
| `REPORT_BUILD_TIMED_OUT` | [report-composer](services/report-composer.md) | 65 s | result-store, reference-ranges | Practice Experience |
| `ACCOUNT_POSTING_TIMED_OUT` | [test-billing](services/test-billing.md) | 22 s | report-composer | Finance Systems |
| `PICKUP_CONFIRM_TIMED_OUT` | [courier-booking](services/courier-booking.md) | 28 s | sample-registration | Site Logistics |
| `SHELF_COUNT_TIMED_OUT` | [reagent-stock](services/reagent-stock.md) | 11 s | test-billing | Site Logistics |

If several of these fire together, start at the bottom: result-store and reference-ranges depend on nothing but their databases.

## The request was refused

The service works as intended. **A restart will not help.** Read the rest of the log line, which names the entry, and send it to the people who entered it.

| Code | Service | Meaning |
|---|---|---|
| `REGISTRATION_SPECIES_MISSING` | sample-registration | A test was ordered without a species |
| `RACK_SCAN_DUPLICATE_TUBE` | tube-tracker | One tube was seen in two racks |
| `INSTRUMENT_DIALECT_UNKNOWN` | analyser-bridge | No driver for the instrument's dialect |
| `RESULT_REVISION_CONFLICT` | result-store | The revision already exists and is signed |
| `RANGE_TABLE_OVERLAP` | reference-ranges | Two tables cover the same species |
| `REVIEW_NO_VET_QUALIFIED` | review-queue | No vet for this species is signed in |
| `PORTAL_PRACTICE_SUSPENDED` | practice-portal | The practice is suspended |
| `REPORT_SHEET_UNSIGNED` | report-composer | The sheet has no signature |
| `ACCOUNT_MONTH_CLOSED` | test-billing | The month is already closed |
| `PICKUP_OUTSIDE_AREA` | courier-booking | The pickup is outside the depot's area |
| `SHELF_BATCH_EXPIRED` | reagent-stock | The batch is past its date |

## Symptoms and usual causes

| You hear | Try this |
|---|---|
| Queue at reception, service healthy | Replace the ribbon in the label printers |
| A rack has vanished from the map | Wipe the lens of the camera above it |
| One instrument is quiet | Serial cable or clock; it may also just be working |
| All instruments are quiet | Bench network |
| Result sheets are slow | Stop the university export, not the store |
| Every result is abnormal | A range table in the wrong unit; load the previous one |
| Long review queue, few vets | Tell the lab manager |
| Long review queue, many vets | Ours: check result-store |
| One practice sees nothing | Its contract has probably lapsed |
| All practices see nothing | Open the site from outside the building |
| Reports have empty charts | Go back to the previous report-composer image |
| A statement is too high | A panel ordered as single tests; reopen the month and regroup |
| A carrier rejects everything | New contract number, on the wall in the depot |
| Stock count below zero | Count the shelf and enter the total |

## Patient records

Every look at a patient record is written to the audit trail and kept for 400 days. That applies to you on call as well.

See also [ownership and contacts](ownership-and-contacts.md) and [lessons from incidents](lessons-from-incidents.md).
