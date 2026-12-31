---
title: Service dependencies
origin: derived
derived_from:
  - repos/engineering-docs/docs/service-map.md
  - repos/engineering-docs/rfcs/0004-unsigned-results-stay-inside.md
  - repos/engineering-docs/rfcs/0009-instruments-repeat-the-bridge-does-not.md
  - repos/engineering-docs/runbooks/result-store.md
  - repos/engineering-docs/runbooks/reference-ranges.md
---

# Service dependencies

## Who calls whom

| Service | Calls | Is called by |
|---|---|---|
| [sample-registration](services/sample-registration.md) | result-store, test-billing | tube-tracker, practice-portal, courier-booking |
| [tube-tracker](services/tube-tracker.md) | sample-registration | – |
| [analyser-bridge](services/analyser-bridge.md) | result-store, reagent-stock | instruments |
| [result-store](services/result-store.md) | – | sample-registration, analyser-bridge, review-queue, report-composer |
| [reference-ranges](services/reference-ranges.md) | – | review-queue, report-composer |
| [review-queue](services/review-queue.md) | result-store, reference-ranges | – |
| [practice-portal](services/practice-portal.md) | sample-registration, report-composer, courier-booking | practices |
| [report-composer](services/report-composer.md) | result-store, reference-ranges | practice-portal, test-billing |
| [test-billing](services/test-billing.md) | report-composer | sample-registration, reagent-stock |
| [courier-booking](services/courier-booking.md) | sample-registration | practice-portal |
| [reagent-stock](services/reagent-stock.md) | test-billing | analyser-bridge |

result-store and reference-ranges are at the bottom: behind them are only their own databases.

## Forbidden calls

| Caller | Must not call | Reason |
|---|---|---|
| practice-portal | result-store | The store holds unsigned values, and practices may only see signed ones (RFC 4) |
| analyser-bridge | sample-registration | An instrument must not create samples; unknown numbers go to a person (RFC 9) |
| tube-tracker | test-billing | No reason recorded |
| review-queue | courier-booking | No reason recorded |

Only an RFC can lift a ban. A pull request, however good, is not enough.

## How trouble spreads

**A slow result-store** reaches almost everything. Four services call it directly. The portal, test-billing, reagent-stock, courier-booking and tube-tracker feel it through others.

**A slow reference-ranges** affects the review queue and reports directly, then whatever waits for a report.

**A slow report-composer** affects more than reports. test-billing calls it, and sample-registration and reagent-stock call test-billing, so problems at the reception desk can start in the PDF service.

When several alerts fire at once, find the service lowest in the chain and start there. The [on-call cheat sheet](on-call-cheat-sheet.md) lists what to check for each code.
