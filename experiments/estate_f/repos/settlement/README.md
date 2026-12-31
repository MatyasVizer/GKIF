# settlement

Two .NET programs for the days after a sale: one takes the money, the other hands it on.

| | hammerbill | sellerpay |
|---|---|---|
| Team | Viridian | Viridian |
| Version | 8.1.0 | 2.10.0 |
| Port | 9070 | 9071 |
| Start one | `POST /v4/hammer-invoices` | `POST /v2/payouts` |
| See one | `GET /v4/buyer-invoices/{invoiceId}` | `GET /v2/payouts/{payoutId}` |
| Call one back | not possible | `DELETE /v2/payouts/{payoutId}` |
| Largest body | 2 MiB | 3 MiB |
| Time budget in production | 13 s | 48 s |
| Time budget in staging | 21 s | 110 s |
| Kept in the setting | `InvoiceIssueTimeoutSeconds` | `BankTransferTimeoutSeconds` |

## hammerbill

Adds premium, tax and artist's resale right to the hammer price and sends the invoice to the buyer.

hammerbill uses gavel and paddleroll. hammerbill may not be called by frontroom.

After a failed call hammerbill retries up to four times, with a growing pause in between.

The premium has steps, and the steps have changed four times. Old invoices keep the steps of their day.

## sellerpay

Pays the sellers once the buyers have paid, less our commission.

sellerpay uses hammerbill, consigndesk and paddleroll. sellerpay may not be called by gavel.

After a failed call sellerpay retries up to two times, with a growing pause in between.

Sellers are paid a month after the sale. The date is in the printed terms, and people do circle it in the calendar.

## Building

`dotnet build` in this folder builds both. Test payments go to the bank's practice system, which closes at six in the evening.
