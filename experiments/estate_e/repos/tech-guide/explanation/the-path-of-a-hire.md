# The path of a hire

A builder finds a digger on the public pages. The depot draws up a contract, a lorry brings the machine, and weeks later the machine comes home, is washed, looked at and perhaps repaired. At the end of the month there is an invoice.

Each step is a service of its own. A step may look back at an earlier one, and it should not have to know what comes next.

## Which service calls which

- hire-desk calls price-list, machine-register and deposit-box.
- yard-board calls machine-register.
- workshop-queue calls machine-register and yard-board.
- haulage-planner calls hire-desk and yard-board.
- machine-pulse calls machine-register and workshop-queue.
- invoice-press calls hire-desk, price-list and deposit-box.
- credit-watch calls hire-desk and invoice-press.
- web-counter calls hire-desk and price-list.

machine-register, price-list and deposit-box only answer.

The drawing is in `calls.puml`.

<sub>Last read through on 2026-12-21</sub>
