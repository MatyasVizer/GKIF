# Something is turned away

A refusal is a program doing its duty. You need not mend it, but you may have to explain it to somebody on the telephone.

## By the program itself

| Program | Code | What it wants to say |
|---|---|---|
| bannock | `ORDER-409` | order … came in after the book for … was closed |
| panettone | `STATEMENT-422` | statement … lists a delivery to … that nobody signed for |
| focaccia | `PLAN-409` | plan … needs oven …, which is out of use |
| lavash | `RECIPE-423` | recipe … is being tasted and is locked by … |
| stollen | `STOCK-422` | delivery … has no lot number for … |
| challah | `LABEL-422` | label … lacks the allergens of recipe … |
| pretzel | `OVEN-416` | oven … reports …, which no oven reaches |
| ciabatta | `FORECAST-422` | forecast … has too few past orders for shop … |
| injera | `ROUND-409` | round … has more crates than van … can carry |
| farinata | `CRATE-404` | scan … shows crate …, which is not one of ours |
| chapati | `PAGE-403` | shop … may not see the page of shop … |

## Because it is too large

The answer is a 413, and the log of the program stays empty.

| Program | Largest body |
|---|---|
| bannock | 2MB |
| panettone | 3MB |
| focaccia | 10MB |
| lavash | 12MB |
| stollen | 5MB |
| challah | 1MB |
| injera | 4MB |
| farinata | 6MB |
| chapati | 7MB |

## Because there is too much of it

The answer is a 429 from the gateway. The list of allowances is in the README of `groundworks`. A handheld that is stuck in a loop is the usual cause, and switching it off is the usual cure.
