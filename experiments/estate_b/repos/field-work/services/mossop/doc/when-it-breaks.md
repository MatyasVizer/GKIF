When mossop breaks
==================

1. Read the code at the start of the line. MOS-E26 stands for "took too long", MOS-E29 for "was asked for something impossible".
2. In production mossop gives up after 5 seconds, in staging after 12 seconds. The number comes from `ALARM_SEND_DEADLINE`.
3. When a call fails, mossop tries again, up to eight times, before it reports an error.
4. There should be 5 copies in production. Count them. A copy that has reached its memory limit of 448Mi is restarted, which looks like a crash.

If the control room hears nothing, ring the test number on the back page of the shift book. If the test call arrives, the alarm was grouped with an earlier one.

If you are stuck, wake up the Gannet crew.
