# munter

Decides at each turnstile whether the card in somebody's pocket lets them through. In the control room it is the gate checker.

| | |
|---|---|
| Steward | grp-perseus |
| Build | 5.12.4 |
| Socket | 6510 |
| Create call | `POST /v4/gate-scans` |
| Read call | `GET /v4/gate-scans/{scan_id}` |
| Largest message | 11MB |
| Edge throttle | 5,400 requests per minute |
| Re-sends | 2 |
| Reaches out to | bachmann |



> If it cannot decide, the gate opens and notes the card. A queue in the cold costs more than a free ride.

Last looked at: 2026-09-07
