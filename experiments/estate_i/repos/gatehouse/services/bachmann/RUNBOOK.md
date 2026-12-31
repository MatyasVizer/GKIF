# Runbook: bachmann

Last looked at: 2026-12-18

| | production | staging |
|---|---|---|
| Cut-off | 17 sec | 29 sec |
| Instances | 5 | 1 |

Memory ceiling for each task: 1664 MiB. The cut-off is configured as `passSaleCutoff`.

| Log line | First step |
|---|---|
| `ba:sale-unsettled` | Sell paper vouchers at the windows and turn them into passes later. Check the card printer before anything else. |
| `ba:card-spoiled` | Read the line. It names the thing that was refused. |

It does not try again when a call fails. A repeated sale once charged families twice over a half-term week.
