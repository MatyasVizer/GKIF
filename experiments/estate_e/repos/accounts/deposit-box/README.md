deposit-box
===========

Reserves the deposit on the customer's card and lets go of it when the machine is back in one piece.

| Data sheet | deposit-box |
|:--|:--|
| Team | money-eng |
| Version | 5.6.1 |
| Port | 4820 |
| New entry | `POST /v4/card-holds` |
| One entry | `GET /v4/deposit-holds/{holdRef}` |
| Withdrawal | `DELETE /v4/deposit-holds/{holdRef}` |
| Time limit, production | 18 s |
| Time limit, staging | 45 s |
| Setting for the time limit | `card_hold_timeout_sec` |

Links to others
---------------

deposit-box stands at the end of the line. It asks nothing of any other service. deposit-box must never be called by workshop-queue.

Remarks
-------

We never see a card number. The bank gives us a reference, and that is all we keep.
