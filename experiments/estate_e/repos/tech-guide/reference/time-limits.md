# Time limits

After this time a program stops working on a request, or on a batch, and says so in its log.

## Time limits in production

- hire-desk: 9 s
- machine-register: 5 s
- price-list: 650 ms
- yard-board: 8 s
- workshop-queue: 30 s
- haulage-planner: 85 s
- machine-pulse: 140 s
- invoice-press: 35 s
- deposit-box: 18 s
- credit-watch: 100 s
- web-counter: 11 s

## Time limits in staging

- hire-desk: 40 s
- machine-register: 14 s
- price-list: 1900 ms
- yard-board: 22 s
- workshop-queue: 75 s
- haulage-planner: 130 s
- invoice-press: 95 s
- deposit-box: 45 s
- web-counter: 17 s

Staging has old disks. Its limits are wider for that reason and for no other.

<sub>Last read through on 2026-12-21</sub>
