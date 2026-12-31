# corvane on duty

| Environment | Time limit | Copies |
|---|---|---|
| production | 25 sec | 3 |
| staging | 50 sec | 1 |

The time limit is `INVOICE_RUN_DEADLINE`. CRV-E60 in the log means that it was exceeded.

A copy that needs more than 1408Mi is stopped by the cluster.

**What usually helps**

When a run stands still, look for the last invoice number in the log and at the household it belongs to. One household without a class is enough to stop a run.

**CRV-E67** is about the data. Pass it on to the office.
