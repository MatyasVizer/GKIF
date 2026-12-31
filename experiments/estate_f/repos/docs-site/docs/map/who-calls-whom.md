# Who calls whom

An object comes in at the consignment desk, gets an estimate and a place in the catalogue, is sold, paid for and driven away. The programs follow that order, and most calls go backwards along it.

| Program | Calls |
|---|---|
| gavel | lotbook and paddleroll |
| wantlist | lotbook and paddleroll |
| lotbook | guideprice |
| provena | consigndesk and lotbook |
| consigndesk | guideprice and lotbook |
| cratework | consigndesk, hammerbill and lotbook |
| hammerbill | gavel and paddleroll |
| sellerpay | hammerbill, consigndesk and paddleroll |
| frontroom | lotbook and gavel |

paddleroll and guideprice wait to be asked and ask nobody.

The same picture for Structurizr is in `workspace.dsl`.

---

*Page reviewed 2026-12-22*
