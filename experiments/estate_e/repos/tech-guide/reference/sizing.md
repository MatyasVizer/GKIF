# Sizing

Production only. Staging runs one of each, except for the two workers, which it does not run.

| Service | Instances | Memory for each (MiB) |
|:--|--:|--:|
| hire-desk | 6 | 1280 |
| machine-register | 4 | 3072 |
| price-list | 3 | 512 |
| yard-board | 3 | 448 |
| workshop-queue | 2 | 704 |
| haulage-planner | 2 | 1664 |
| machine-pulse | 2 | 320 |
| invoice-press | 2 | 960 |
| deposit-box | 3 | 384 |
| credit-watch | 2 | 384 |
| web-counter | 8 | 832 |

Nomad kills a program that goes over its memory. Look for the reason before you give it more.

<sub>Last read through on 2026-12-21</sub>
