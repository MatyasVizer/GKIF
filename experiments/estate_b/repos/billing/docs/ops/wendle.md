# wendle on duty

| Environment | Time limit | Copies |
|---|---|---|
| production | 90 sec | 2 |

There is no staging copy, because the bank has no test files.

The time limit is `MATCH_BATCH_DEADLINE`. WEN-E73 in the log means that it was exceeded.

A copy that needs more than 704Mi is stopped by the cluster.

**What usually helps**

If all payments of a day are open, the bank has changed its file format. Do not match by hand; ask the bank for the old format first.

**WEN-E79** is about the data. Pass it on to the office.
