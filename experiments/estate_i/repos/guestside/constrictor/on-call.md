# If constrictor wakes you

Last looked at: 2026-09-07

The line to look for is `co:fitting-not-saved`. It means the work was abandoned at the cut-off, which in production is
18 seconds; in staging it is 41 seconds. You change it with `rental-booking-cutoff` in the Pulumi
stack file, but please do not do that at night.

Use the paper fitting cards. Never guess a binding setting from last season's record.

If instead you see `co:stock-gone`, the program has declined something on purpose.

Production runs 3 instances with a memory ceiling of 2304 MiB apiece. Should you need help, the Draco group are the people.
