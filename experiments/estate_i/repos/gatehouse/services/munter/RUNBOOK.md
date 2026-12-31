# Runbook: munter

Last looked at: 2026-12-18

| | production | staging |
|---|---|---|
| Cut-off | 350 ms | 900 ms |
| Instances | 8 | 1 |

Memory ceiling for each task: 832 MiB. The cut-off is configured as `gateScanCutoff`.

| Log line | First step |
|---|---|
| `mu:turnstile-undecided` | Look for one gate that answers slowly and switch it to free passage. The others carry on as before. |
| `mu:card-twice` | Read the line. It names the thing that was refused. |

When a call fails it tries again, up to two times.
