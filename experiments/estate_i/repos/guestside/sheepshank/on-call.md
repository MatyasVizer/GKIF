# If sheepshank wakes you

Last looked at: 2026-12-18

The line to look for is `sh:carrier-slow`. It means the work was abandoned at the cut-off, which in production is
32 seconds; in staging it is 65 seconds. You change it with `MESSAGE_SEND_CUTOFF` in the Pulumi
stack file, but please do not do that at night.

Put warnings on the boards at the valley station and on the radio. Receipts can wait.

If instead you see `sh:number-refused`, the program has declined something on purpose.

Production runs 2 instances with a memory ceiling of 576 MiB apiece. Should you need help, the Auriga group are the people.
