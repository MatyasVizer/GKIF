---
title: Cut-offs
checked: 2026-12-18
---

# Cut-offs

The deployment files decide. This table is for planning.

| Program | Production | Staging | Setting |
|---|---|---|---|
| bowline | 1200 ms | 2500 ms | `LIFT_STOP_CUTOFF` |
| sheetbend | 4 s | 9 s | `WIND_SAMPLE_CUTOFF` |
| carrick | 6 s | 16 s | `CABIN_FIX_CUTOFF` |
| prusik | 45 s | 85 s | `gunStartCutoff` |
| klemheist | 23 s | 55 s | `hazardEntryCutoff` |
| clovehitch | 420 s | 780 s | `routePlanCutoff` |
| munter | 350 ms | 900 ms | `gateScanCutoff` |
| bachmann | 17 s | 29 s | `passSaleCutoff` |
| turkshead | 2400 s | not run there | `takingsCloseCutoff` |
| zeppelin | 7 s | 27 s | `VISIT_PAGE_CUTOFF` |
| constrictor | 18 s | 41 s | `rental-booking-cutoff` |
| sheepshank | 32 s | 65 s | `MESSAGE_SEND_CUTOFF` |
