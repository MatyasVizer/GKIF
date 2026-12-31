---
title: Ownership and contacts
origin: derived
derived_from:
  - repos/engineering-docs/docs/teams.md
  - repos/engineering-docs/org.yaml
  - repos/engineering-docs/docs/support-rota.md
  - repos/engineering-docs/runbooks/review-queue.md
  - repos/back-office/packages/test-billing/catalog-info.yaml
---

# Ownership and contacts

Five teams share the eleven services. A team answers for its services day and night. All five belong to the parent group `laboratory-software`.

| Team | Group | Field | Services |
|---|---|---|---|
| Specimen Desk | `specimen-desk` | A sample's way from the practice to the instrument | [sample-registration](services/sample-registration.md), [tube-tracker](services/tube-tracker.md), [analyser-bridge](services/analyser-bridge.md) |
| Clinical Data | `clinical-data` | Measured values and the vets' judgement | [result-store](services/result-store.md), [reference-ranges](services/reference-ranges.md), [review-queue](services/review-queue.md) |
| Practice Experience | `practice-experience` | Everything a practice sees | [practice-portal](services/practice-portal.md), [report-composer](services/report-composer.md) |
| Finance Systems | `finance-systems` | Prices, accounts and purchasing | [test-billing](services/test-billing.md) |
| Site Logistics | `site-logistics` | Vans, cool boxes and shelves | [courier-booking](services/courier-booking.md), [reagent-stock](services/reagent-stock.md) |

The `back-office` repository is shared: test-billing belongs to Finance Systems, the other two services to Site Logistics.

## Whom to ask

| Situation | Contact |
|---|---|
| Something is broken now | The engineer on call, who carries the phone for all services |
| First steps have not helped | The owning team |
| A question or change request | The owning team |
| The lab needs to know | The shift leader in the lab |
| Too few vets are signed in | The lab manager |

The source repositories contain no phone numbers, chat channels or names of people, so this page cannot give you any.

## The support rota

A turn lasts 7 days and changes on Wednesday at noon, when both engineers are in the building. Pages are acknowledged within 8 minutes. After an incident, the engineer on call opens a ticket for the owning team. The [on-call cheat sheet](on-call-cheat-sheet.md) has the details.

## Where ownership is recorded

Each service has a `catalog-info.yaml` with an `owner` field. The groups are defined in `engineering-docs/org.yaml`.
