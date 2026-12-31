# Something keeps restarting

Nearly always it is memory. A copy that reaches its limit is stopped and a new one is started, and that is all you see from outside.

1. Look up below how many copies there should be and how much memory each may have.
2. If one copy restarts, let it. If all of them do, somebody has sent a request that none can digest. Find it in the log just before the first restart.
3. Do not raise the limit at night. Add a copy instead, and write it down.

| Program | Copies in production | Memory limit (MiB) |
|---|---|---|
| bannock | 6 | 3072 |
| panettone | 2 | 1024 |
| focaccia | 2 | 4096 |
| lavash | 4 | 1024 |
| stollen | 3 | 2048 |
| challah | 3 | 512 |
| pretzel | 2 | 1024 |
| ciabatta | 2 | 6144 |
| injera | 2 | 2048 |
| farinata | 3 | 1024 |
| chapati | 5 | 1536 |

Staging has a single copy of everything that runs there, so a restart is an outage. Nobody minds.
