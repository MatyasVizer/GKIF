# Runbook: turkshead

Last looked at: 2026-09-07

| | production |
|---|---|
| Cut-off | 2400 sec |
| Instances | 1 |

Memory ceiling for each task: 6144 MiB. The cut-off is configured as `takingsCloseCutoff`.

| Log line | First step |
|---|---|
| `tu:books-open` | Nothing has to be done at night. In the morning, run it for one till at a time and find the one that differs. |
| `tu:till-differs` | Read the line. It names the thing that was refused. |

When a call fails it tries again, up to six times.
