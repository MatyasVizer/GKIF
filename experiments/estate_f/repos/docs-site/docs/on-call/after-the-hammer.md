# After the hammer

Money and vans. Slow is fine, twice is not.

## hammerbill

!!! failure "InvoiceIssueTimedOut"
    The time budget of hammerbill was used up. See whether everything hammerbill asks for answers is healthy.

Wait until the sale is over if you can. Invoices are not urgent before the buyer stands at the cash desk, and the desk can print a provisional one.

Production has 2 replicas of hammerbill. Each replica gets 1 GiB of memory and is restarted when it wants more.

The time budget of hammerbill is 13 seconds in production and 21 seconds in staging. If the number looks wrong, compare `InvoiceIssueTimeoutSeconds` with what is deployed.

`InvoiceBuyerUnknown` is an answer and no failure. Leave it alone.

Not solved within the hour? Page Viridian, the owner of hammerbill.

## sellerpay

!!! failure "BankTransferTimedOut"
    The time budget of sellerpay was used up. See whether everything sellerpay asks for answers is healthy.

Check with the bank whether the transfer has gone out before you do anything else. The bank's list is the truth, ours is a copy.

Production has 2 replicas of sellerpay. Each replica gets 1 GiB of memory and is restarted when it wants more.

The time budget of sellerpay is 48 seconds in production and 110 seconds in staging. If the number looks wrong, compare `BankTransferTimeoutSeconds` with what is deployed.

`PayoutSaleUnpaid` is an answer and no failure. Leave it alone.

Not solved within the hour? Page Viridian, the owner of sellerpay.

## cratework

!!! failure "CarrierOfferTimedOut"
    The time budget of cratework was used up. See whether everything cratework asks for answers is healthy.

Leave out the art carriers abroad and ask for offers again. The porters keep a list of drivers who come on the same day.

Production has 2 replicas of cratework. Each replica gets 0.5 GiB of memory and is restarted when it wants more.

The time budget of cratework is 32 seconds in production and 85 seconds in staging. If the number looks wrong, compare `carrierOfferTimeoutSeconds` with what is deployed.

`ShipmentPermitNeeded` is an answer and no failure. Leave it alone.

Not solved within the hour? Page Viridian, the owner of cratework.

---

*Page reviewed 2026-12-22*
