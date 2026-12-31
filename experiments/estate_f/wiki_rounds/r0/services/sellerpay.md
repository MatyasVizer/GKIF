---
title: sellerpay
origin: derived
derived_from:
  - repos/settlement/README.md
  - repos/settlement/openapi/sellerpay.json
  - repos/settlement/src/Sellerpay/Program.cs
  - repos/settlement/src/Sellerpay/Sellerpay.csproj
  - repos/settlement/src/Sellerpay/appsettings.Production.json
  - repos/settlement/src/Sellerpay/appsettings.Staging.json
  - repos/settlement/infra/sellerpay.production.bicepparam
  - repos/settlement/infra/sellerpay.staging.bicepparam
  - repos/settlement/ownership.yml
  - repos/cloud/README.md
  - repos/docs-site/docs/map/who-calls-whom.md
  - repos/docs-site/docs/on-call/after-the-hammer.md
  - repos/docs-site/docs/why/bidding-never-touches-money.md
---

# sellerpay

Pays sellers, less our commission, once the buyers have paid.

| | |
|---|---|
| Owner | Viridian, `#viridian-help` |
| Version | 2.9.7 (.NET 9) |
| Repository | `settlement`, folder `src/Sellerpay` |
| Address | `http://sellerpay.apps.everscombe.example:9071` |
| Production | 2 replicas, 0.5 CPU and 1 GiB each |
| Staging | 1 replica of the same size |

## Calling it

| Request | Effect | Success |
|---|---|---|
| `POST /v2/payouts` | start a payout | 201 |
| `GET /v2/payouts/{payoutId}` | read a payout | 200 |
| `DELETE /v2/payouts/{payoutId}` | withdraw a payout | 204 |
| `GET /healthz` | health check | 200 |

[gavel](gavel.md) must not call sellerpay. A payout starts from a paid invoice and nothing else. The rule exists because a sale was once annulled after the seller had already been told about the money.

## Limits

- **Time budget:** 48 s in production, 110 s in staging (`BankTransferTimeoutSeconds`). The bank uses most of it.
- **Largest body:** 3 MiB.
- **Quota:** none, because only the accounts department can reach it.
- **Retries:** none, on purpose (`MaxRetries` is 0). The bank does not recognise a transfer it has already seen, so a repeat could pay twice. A person looks first.

## Dependencies

sellerpay calls [hammerbill](hammerbill.md) and [consigndesk](consigndesk.md). No service calls it.

## When it is in trouble

**`BankTransferTimedOut`** (503): the payout was not confirmed. The money may still have gone out.

1. **Do not send it again yet.** First check with the bank whether the transfer went out. The bank's list is the truth; ours is a copy.
2. Check that hammerbill and consigndesk are healthy.
3. If the budget looks wrong, compare `BankTransferTimeoutSeconds` with what is deployed.
4. Not fixed within an hour: page Viridian.

**`PayoutSaleUnpaid`** is a refusal: the buyer of the lot has not paid. Leave it alone.

## Good to know

- Sellers are paid a month after the sale. The date is in the printed terms.
- Test payments go to the bank's practice system, which closes at six in the evening.

See also: [on-call cheat sheet](../on-call.md), [limits and timeouts](../limits-and-timeouts.md).
