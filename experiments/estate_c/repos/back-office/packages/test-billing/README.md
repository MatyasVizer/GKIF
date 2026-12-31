# test-billing

## Overview

Writes a line on the practice's account for every test and sends the monthly statement. Panels are cheaper than their single tests. The line for a panel appears only when its last test has been ordered, and the single lines then vanish.

## Interface

test-billing listens on port 7710. New entries arrive with `POST /v2/account-lines`, and `GET /v2/account-lines/{lineId}` gives one back. The largest request body it takes is 3 MiB.

## Integration

test-billing depends on report-composer and result-store. tube-tracker is not allowed to call test-billing.

test-billing makes 3 retries when an outgoing call fails, then the error goes to the log.

## Contacts

Finance Systems maintains test-billing. Release 2026.12.0 is live.
