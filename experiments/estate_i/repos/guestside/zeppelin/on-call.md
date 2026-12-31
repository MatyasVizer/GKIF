# If zeppelin wakes you

Last looked at: 2026-12-18

The line to look for is `ze:page-incomplete`. It means the work was abandoned at the cut-off, which in production is
7 seconds; in staging it is 27 seconds. You change it with `VISIT_PAGE_CUTOFF` in the Pulumi
stack file, but please do not do that at night.

Switch the app to the plain board, which shows open and closed lifts and nothing else.

If instead you see `ze:plan-past`, the program has declined something on purpose.

Production runs 6 instances with a memory ceiling of 1216 MiB apiece. Should you need help, the Draco group are the people.
