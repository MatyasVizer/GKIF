invoice-press
=============

Turns finished and running contracts into invoices and hands them to the bookkeeping package.

| Data sheet | invoice-press |
|:--|:--|
| Team | money-eng |
| Version | 2.21.6 |
| Port | 4810 |
| New entry | `POST /v1/hire-invoices` |
| One entry | `GET /v1/hire-invoices/{invoiceNo}` |
| Time limit, production | 35 s |
| Time limit, staging | 95 s |
| Setting for the time limit | `invoice_post_timeout_sec` |

Links to others
---------------

Upstreams of invoice-press: hire-desk, price-list and deposit-box. invoice-press must never be called by yard-board.

Retries of invoice-press after a failed call: 3.

Remarks
-------

Invoices are written on the last working day of the month. On all other days there is hardly anything to do.
