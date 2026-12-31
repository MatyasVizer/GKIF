---
title: hammerbill
origin: derived
derived_from:
  - repos/settlement/README.md
  - repos/settlement/openapi/hammerbill.json
  - repos/settlement/src/Hammerbill/Program.cs
  - repos/settlement/src/Hammerbill/Hammerbill.csproj
  - repos/settlement/src/Hammerbill/appsettings.Production.json
  - repos/settlement/src/Hammerbill/appsettings.Staging.json
  - repos/settlement/infra/hammerbill.production.bicepparam
  - repos/settlement/infra/hammerbill.staging.bicepparam
  - repos/settlement/ownership.yml
  - repos/cloud/apim/hammerbill/policy.xml
  - repos/docs-site/docs/map/who-calls-whom.md
  - repos/docs-site/docs/map/calls-we-do-not-want.md
  - repos/docs-site/docs/on-call/after-the-hammer.md
---

# hammerbill

Buyer invoicing. It adds premium, tax and the artist's resale right to the hammer price and sends the buyer the invoice.

| | |
|---|---|
| Owner | Viridian, `#viridian-help` |
| Version | 8.1.0 (.NET 9) |
| Repository | `settlement`, folder `src/Hammerbill` |
| Address | `http://hammerbill.apps.everscombe.example:9070` |
| Production | 2 replicas, 0.5 CPU and 1 GiB each |
| Staging | 1 replica of the same size |

## Calling it

| Request | Effect | Success |
|---|---|---|
| `POST /v4/buyer-invoices` | issue an invoice | 201 |
| `GET /v4/buyer-invoices/{invoiceId}` | read an invoice | 200 |
| `GET /healthz` | health check | 200 |

An invoice cannot be called back through the API. [frontroom](frontroom.md) must not call hammerbill, because invoices show the buyer's name.

## Limits

- **Time budget:** 13 s in production, 34 s in staging (`InvoiceIssueTimeoutSeconds`).
- **Largest body:** 2 MiB.
- **Quota for outside clients:** 680 requests per minute per client.
- **Retries:** up to four after a failed call, with a growing pause between them (`MaxRetries`).

## Dependencies

hammerbill calls [gavel](gavel.md) and [paddleroll](paddleroll.md). It is called by [cratework](cratework.md) and [sellerpay](sellerpay.md).

## When it is in trouble

**`InvoiceIssueTimedOut`** (503): the invoice was not issued.

1. Wait until the sale is over if you can. Nothing is urgent until the buyer stands at the cash desk, and the desk can print a provisional invoice.
2. Check that gavel and paddleroll are healthy.
3. If the budget looks wrong, compare `InvoiceIssueTimeoutSeconds` with what is deployed.
4. Not fixed within an hour: page Viridian.

**`InvoiceBuyerUnknown`** is a refusal: the invoice names a paddle that nobody held. Leave it alone.

## Good to know

The premium is stepped, and the steps have changed four times. Old invoices keep the steps that applied on their day, so do not recalculate them with today's.

See also: [on-call cheat sheet](../on-call.md), [API reference](../api-reference.md).
