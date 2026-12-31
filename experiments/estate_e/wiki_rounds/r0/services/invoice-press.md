---
title: Invoice press
origin: derived
derived_from:
  - repos/tech-guide/explanation/the-path-of-a-hire.md
  - repos/accounts/invoice-press/README.md
  - repos/accounts/invoice-press/api.apib
  - repos/accounts/invoice-press/settings/production.ini
  - repos/accounts/invoice-press/settings/staging.ini
  - repos/accounts/invoice-press/invoice-press.nomad.hcl
  - repos/accounts/invoice-press/invoice_press/app.py
  - repos/accounts/invoice-press/service.datadog.yaml
  - repos/api-gateway/kong/kong.yml
  - repos/tech-guide/how-to/alerts/invoice-post-timed-out.md
  - repos/tech-guide/explanation/closed-doors.md
---

# Invoice press

`invoice-press` turns running and finished contracts into invoices and passes them to the bookkeeping package. Nearly all its work falls on the last working day of the month.

| | |
|:--|:--|
| Owner | Money Engineering (`money-eng`, money-eng@wraxholme.example) |
| Code | `accounts/invoice-press`, Python |
| Version | 2.21.6 |
| Address | `http://invoice-press.service.consul:4810` |
| Production size | 2 instances, 960 MiB each |

## Calling it

| Request | Purpose | Success |
|:--|:--|:--|
| `POST /v1/hire-invoices` | Create an invoice | 201 |
| `GET /v1/hire-invoices/{invoiceNo}` | Fetch an invoice | 200 |

Either can return 504 with problem type `invoice_post_timed_out`. The API is described in API Blueprint (`api.apib`), not OpenAPI.

## Limits

- Time limit: 35 s in production, 95 s in staging (`invoice_post_timeout_sec`).
- Through the gateway: no rate limit, bodies up to 9 MiB.
- **No retries.** The bookkeeping package treats every post as a new invoice, so repeating one risks a duplicate. A person decides whether to send it again.

## Dependencies

It calls [hire-desk](hire-desk.md) and [price-list](price-list.md), and hands its results to the bookkeeping package. No service calls it, and [yard-board](yard-board.md) must never do so.

## When it is in trouble

**`invoice_post_timed_out`** means an invoice was not posted in time.

1. Look at the bookkeeping package first. It closes for its own month end without notice, and invoices go through once it reopens.
2. Check hire-desk and price-list.
3. If it lasts more than about a quarter of the night, wake Money Engineering.

Do not script a retry, and do not raise the time limit to silence the alert.

**`invoice_period_closed`** is not a fault. The invoice belongs to an accounting period that has been closed.

See also the [on-call cheat sheet](../on-call-cheat-sheet.md).
