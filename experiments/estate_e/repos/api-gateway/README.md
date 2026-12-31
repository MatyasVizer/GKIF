# api-gateway

Kong, without a database. Everything from outside the head office passes through it: tablets, partners and the public pages. The services talk to each other directly.

## What a client may do

| Service | Requests per minute | Body at most |
|:--|--:|--:|
| hire-desk | 1600 | 7 MiB |
| machine-register | 3800 | 12 MiB |
| price-list | 5600 | 2 MiB |
| yard-board | 3300 | 1 MiB |
| workshop-queue | 220 | 18 MiB |
| haulage-planner | 210 | 3 MiB |
| invoice-press | unlimited | 9 MiB |
| deposit-box | 750 | 4 MiB |
| web-counter | 2900 | 6 MiB |

A client is a key, not an address. Whoever goes over the limit gets a 429 and can go on in the next minute.

## Changing something

Edit `kong/kong.yml`, let a colleague read it, and merge. Kong is started anew with the new file, one machine after the other.
