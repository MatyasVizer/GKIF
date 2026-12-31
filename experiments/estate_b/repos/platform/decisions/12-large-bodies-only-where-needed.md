---
title: "Decision 12: large bodies only where they are needed"
audience: everyone
last_reviewed: 2026-08-03
---

# Decision 12: large bodies only where they are needed

*Agreed at the September meeting.*

Every program that accepts files needs memory for them, so the limit on the request body is set for each program and not for the platform.

fenwright accepts up to 20 MiB, since letters may contain scanned pages. tambrel accepts up to 10 MiB, which is what a collector gathers in a week without a connection. Everybody else has to say why they need more than a few.

*What we give up:* one simple number for all.
