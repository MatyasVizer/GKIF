---
title: Deposit box
origin: derived
derived_from:
  - repos/accounts/deposit-box/README.md
  - repos/accounts/deposit-box/api.apib
  - repos/accounts/deposit-box/settings/production.ini
  - repos/accounts/deposit-box/settings/staging.ini
  - repos/accounts/deposit-box/deposit-box.nomad.hcl
  - repos/accounts/deposit-box/deposit_box/app.py
  - repos/accounts/deposit-box/service.datadog.yaml
  - repos/api-gateway/kong/kong.yml
  - repos/tech-guide/how-to/alerts/card-hold-timed-out.md
  - repos/tech-guide/choices/2025-03-only-the-hire-desk-touches-deposits.md
  - repos/tech-guide/explanation/the-path-of-a-hire.md
---

# Deposit box

`deposit-box` reserves the deposit on a customer's card and releases it when the machine comes back undamaged. It never sees a card number; it stores only the reference the bank returns.

| | |
|:--|:--|
| Owner | Money Engineering (`money-eng`, money-eng@wraxholme.example) |
| Code | `accounts/deposit-box`, Python |
| Version | 5.6.1 |
| Address | `http://deposit-box.service.consul:4820` |
| Production size | 3 instances, 384 MiB each |

## Calling it

| Request | Purpose | Success |
|:--|:--|:--|
| `POST /v4/deposit-holds` | Create a hold | 201 |
| `GET /v4/deposit-holds/{holdRef}` | Fetch a hold | 200 |
| `DELETE /v4/deposit-holds/{holdRef}` | End a hold | 202 |

Any of these can return 504 with problem type `card_hold_timed_out`. The API is described in API Blueprint (`api.apib`), not OpenAPI.

## Limits

- Time limit: 18 s in production, 45 s in staging (`card_hold_timeout_sec`). This is the time allowed for the bank to answer.
- Through the gateway: 750 requests per minute per client, bodies up to 4 MiB.

## Dependencies

It calls none of our services, but it does rely on the card bank. Only [hire-desk](hire-desk.md) calls it. [workshop-queue](workshop-queue.md) asked to deduct repair costs directly and was refused in March 2025; that decision still stands.

## When it is in trouble

**`card_hold_timed_out`** means the hold was not confirmed in time. None of our other services can be the cause.

1. Telephone the card bank.
2. Meanwhile, depots may take deposits in cash. There is a form for it.
3. If it lasts more than about a quarter of the night, wake Money Engineering.

Do not raise the time limit to silence the alert.

**`card_hold_refused`** is not a fault. The bank turned the hold down.

See also the [on-call cheat sheet](../on-call-cheat-sheet.md).
