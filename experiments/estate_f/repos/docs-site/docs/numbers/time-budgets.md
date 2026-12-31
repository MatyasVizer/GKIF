# Time budgets

A program that has used up its budget stops, answers with 503 and writes a code that ends in `TimedOut`.

| Program | Budget in production | Budget in staging | Setting |
|---|---|---|---|
| consigndesk | 9 s | 42 s | `consignmentIntakeTimeoutSeconds` |
| cratework | 32 s | 85 s | `carrierOfferTimeoutSeconds` |
| frontroom | 10 s | 27 s | `upstreamAnswerTimeoutSeconds` |
| gavel | 1200 ms | 3500 ms | `BidAcceptTimeoutMs` |
| guideprice | 38 s | 70 s | `comparisonTimeoutSeconds` |
| hammerbill | 13 s | 21 s | `InvoiceIssueTimeoutSeconds` |
| lotbook | 4 s | 11 s | `lotQueryTimeoutSeconds` |
| paddleroll | 7 s | 19 s | `BidderCheckTimeoutSeconds` |
| provena | 160 s | does not run | `registerSearchTimeoutSeconds` |
| sellerpay | 48 s | 110 s | `BankTransferTimeoutSeconds` |
| wantlist | 150 s | does not run | `AlertRunTimeoutSeconds` |

The staging budgets are generous because the test database is a small one.

---

*Page reviewed 2026-12-22*
