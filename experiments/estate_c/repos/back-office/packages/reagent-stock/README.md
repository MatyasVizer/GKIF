# reagent-stock

## Overview

Counts what is on the shelves, warns before a reagent runs out and blocks batches past their date. Opened bottles count as empty after the date written on them by hand. The shelf can look full while the count says that it is not.

## Interface

reagent-stock listens on port 7741. New entries arrive with `POST /v1/reagent-batches`, and `GET /v1/reagent-batches/{batchId}` gives one back. The rate limit is 540 req/min.

## Integration

reagent-stock depends on test-billing.

reagent-stock makes 2 retries when an outgoing call fails, then the error goes to the log.

## Contacts

Finance Systems maintains reagent-stock. Release 2026.10.2 is live.
