# Service map

- sample-registration depends on result-store and test-billing.
- tube-tracker depends on sample-registration and analyser-bridge.
- analyser-bridge depends on result-store and reagent-stock.
- review-queue depends on result-store and reference-ranges.
- practice-portal depends on sample-registration and report-composer.
- report-composer depends on result-store and reference-ranges.
- test-billing depends on report-composer and result-store.
- courier-booking depends on sample-registration.
- reagent-stock depends on test-billing.

At the bottom of the map are result-store and reference-ranges.

## Calls we have ruled out

1. analyser-bridge is not allowed to call sample-registration.
1. practice-portal is not allowed to call result-store.
1. tube-tracker is not allowed to call test-billing.
1. review-queue is not allowed to call courier-booking.

A rule is lifted by an RFC and in no other way.
