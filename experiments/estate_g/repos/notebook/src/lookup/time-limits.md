# Time limits and their settings

Each program has one time limit for one piece of work. It is a setting in the repository of the program, and it takes effect with the next deployment.

| Setting for the time limit | Program | Production | Staging |
|---|---|---|---|
| `order-save-timeout` | bannock | 1600 ms | 4200 ms |
| `statement-run-timeout` | panettone | 17 s | 26 s |
| `bake-plan-timeout` | focaccia | 90 s | 140 s |
| `recipe-read-timeout` | lavash | 3 s | 8 s |
| `shelf-count-timeout` | stollen | 18 s | 29 s |
| `label-print-timeout` | challah | 6 s | 15 s |
| `oven-round-timeout` | pretzel | 130 s | 210 s |
| `forecast-run-timeout` | ciabatta | 420 s | not there |
| `round-plan-timeout` | injera | 16 s | 75 s |
| `crate-scan-timeout` | farinata | 9 s | 23 s |
| `page-part-timeout` | chapati | 12 s | 31 s |

Staging gets more time, because all its databases share one small machine.
