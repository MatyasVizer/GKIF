# Closed doors

Most services may call each other if there is a reason. These may not:

- hire-desk must never be called by machine-pulse.
- machine-register must never be called by web-counter.
- haulage-planner must never be called by web-counter.
- invoice-press must never be called by yard-board.
- deposit-box must never be called by workshop-queue.

There is no lock on these doors. Reviewers look out for them, and so should you.

<sub>Last read through on 2026-10-12</sub>
