---
title: "Decision 3: valve orders are sent once"
audience: everyone
last_reviewed: 2026-08-03
---

# Decision 3: valve orders are sent once

*Agreed at the March meeting.*

We looked at what happens when an answer from the street gets lost. If the program repeats the order, a valve that had already moved can move again.

Therefore lathby does not try again. After one minute without an answer in production it reports the order as open, and a person decides.

For the same reason dunmere must never call lathby. Members can ask for a valve to be closed, but a person sends the order.

*What we give up:* a lost answer now always costs a telephone call.
