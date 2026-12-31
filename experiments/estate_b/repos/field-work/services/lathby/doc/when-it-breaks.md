When lathby breaks
==================

1. Read the code at the start of the line. LAT-E92 stands for "took too long", LAT-E97 for "was asked for something impossible".
2. In production lathby gives up after one minute, in staging after 20 seconds. The number comes from `VALVE_ACK_DEADLINE`.
3. lathby does not try again. An order that arrives twice can turn a valve the wrong way.
4. There should be 3 copies in production. Count them. A copy that has reached its memory limit of 320Mi is restarted, which looks like a crash.

Never send an order a second time because nothing seems to happen. Call the control room and have someone look at the valve.

If you are stuck, wake up the Thimble crew.
