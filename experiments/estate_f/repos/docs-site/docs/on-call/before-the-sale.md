# Before the sale

Weeks of quiet work. Hardly anything here has to be mended at night. Mend it before the catalogue goes to the printer.

## consigndesk

!!! failure "ConsignmentSaveTimedOut"
    The time budget of consigndesk was used up. See whether everything consigndesk asks for answers is healthy.

Write the receipt by hand from the green pad. Save the consignment again in parts, one room of the house at a time.

Production has 3 replicas of consigndesk. Each replica gets 1 GiB of memory and is restarted when it wants more.

The time budget of consigndesk is 9 seconds in production and 42 seconds in staging. If the number looks wrong, compare `consignmentIntakeTimeoutSeconds` with what is deployed.

`ConsignmentTermsMissing` is an answer and no failure. Leave it alone.

Not solved within the hour? Page Umber, the owner of consigndesk.

## provena

!!! failure "RegisterSearchTimedOut"
    The time budget of provena was used up. See whether everything provena asks for answers is healthy.

Find out which register is slow, the message names it. It can be left out for a day, but the lot may not be printed in a catalogue until the search has been made up.

Production has 2 replicas of provena. Each replica gets 2 GiB of memory and is restarted when it wants more.

The time budget of provena is 160 seconds in production. There is no second copy for tests. If the number looks wrong, compare `registerSearchTimeoutSeconds` with what is deployed.

`RegisterEntryFound` is an answer and no failure. Leave it alone.

Not solved within the hour? Page Indigo, the owner of provena.

## guideprice

!!! failure "ComparisonTimedOut"
    The time budget of guideprice was used up. The cause is in guideprice or in its database.

Narrow the search. A request for all furniture of a century compares everything with everything, and the specialist who sent it will gladly name a wood or a maker.

Production has 2 replicas of guideprice. Each replica gets 1.5 GiB of memory and is restarted when it wants more.

The time budget of guideprice is 38 seconds in production and 70 seconds in staging. If the number looks wrong, compare `comparisonTimeoutSeconds` with what is deployed.

`ComparisonTooThin` is an answer and no failure. Leave it alone.

Not solved within the hour? Page Indigo, the owner of guideprice.

## lotbook

!!! failure "LotQueryTimedOut"
    The time budget of lotbook was used up. See whether everything lotbook asks for answers is healthy.

Ask the photographers whether they are loading a new sale. Their upload can wait until the evening, and the studio has a switch to hold it.

Production has 5 replicas of lotbook. Each replica gets 4 GiB of memory and is restarted when it wants more.

The time budget of lotbook is 4 seconds in production and 11 seconds in staging. If the number looks wrong, compare `lotQueryTimeoutSeconds` with what is deployed.

`LotAlreadySold` is an answer and no failure. Leave it alone.

Not solved within the hour? Page Indigo, the owner of lotbook.

---

*Page reviewed 2026-12-22*
