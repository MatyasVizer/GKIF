# bachmann

Sells day, week and season passes, at the windows and on the web, and writes them on to the cards. In the control room it is the pass office.

| | |
|---|---|
| Steward | grp-perseus |
| Build | 9.4.7 |
| Socket | 6520 |
| Create call | `POST /v2/pass-orders` |
| Read call | `GET /v2/pass-orders/{order_id}` |
| Cancel call | `DELETE /v2/pass-orders/{order_id}` |
| Largest message | 12MB |
| Edge throttle | 840 requests per minute |
| Re-sends | 0 (does not retry) |
| Reaches out to | sheepshank and constrictor |

bachmann must not be called from sheetbend.

> A child's pass is priced by the year of birth, not the age on the day. Parents argue about this each December.

Last looked at: 2026-12-18
