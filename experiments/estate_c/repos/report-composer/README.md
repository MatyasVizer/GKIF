# @quillhaven/report-composer

Builds the PDF that a practice receives, with the values, the normal span beside them and the vet's comment.

## Getting started

```sh
npm ci
npm run build
npm start        # http://localhost:4415
```

The current version of report-composer is 4.0.9.

## Environment variables

| Variable | Production | Staging |
|---|---|---|
| `REPORT_BUILD_TIMEOUT_MS` | 90000 | 150000 |
| `OUTBOUND_RETRIES` | 4 | 4 |

A variable that ends in `_MS` is in milliseconds.

## HTTP interface

```
POST /v4/reports
GET /v4/reports/{reportId}/document
```

Quota: 300 requests per minute for each client. Maximum body size: 6 MiB.

## Working with other services

report-composer depends on result-store and reference-ranges.

Charts are drawn in a headless browser. That is why this small program needs so much room.

## Maintainers

This repository belongs to Practice Experience.
