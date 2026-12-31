# @quillhaven/practice-portal

The website where veterinary practices order tests, follow their samples and read their reports.

## Getting started

```sh
npm ci
npm run build
npm start        # http://localhost:4300
```

The current version of practice-portal is 12.6.0.

## Environment variables

| Variable | Production | Staging |
|---|---|---|
| `PORTAL_PAGE_TIMEOUT_MS` | 14000 | 36000 |
| `OUTBOUND_RETRIES` | 1 | 1 |

A variable that ends in `_MS` is in milliseconds.

## HTTP interface

```
POST /v1/practice-sessions
GET /v1/practice-sessions/{sessionId}
DELETE /v1/practice-sessions/{sessionId}
```

Quota: 2700 requests per minute for each client. Maximum body size: 15 MiB.

## Working with other services

practice-portal depends on sample-registration and report-composer.

Several people in a practice share one login. Two carts that seem to fight each other are two assistants at two desks.

## Maintainers

This repository belongs to Practice Experience.
