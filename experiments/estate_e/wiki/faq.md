---
title: Frequently asked questions
origin: derived
derived_from:
  - repos/tech-guide/reference/time-limits.md
  - repos/tech-guide/reference/teams.md
  - repos/tech-guide/reference/sizing.md
  - repos/tech-guide/reference/services-by-port.md
  - repos/tech-guide/how-to/release.md
  - repos/tech-guide/how-to/restore-a-database.md
  - repos/tech-guide/how-to/set-up-a-depot-tablet.md
  - repos/tech-guide/how-to/alerts/contract-save-timed-out.md
  - repos/tech-guide/how-to/alerts/job-booking-timed-out.md
  - repos/tech-guide/how-to/alerts/register-lookup-timed-out.md
  - repos/tech-guide/how-to/alerts/score-fetch-timed-out.md
  - repos/tech-guide/explanation/closed-doors.md
  - repos/tech-guide/choices/2025-03-only-the-hire-desk-touches-deposits.md
  - repos/tech-guide/choices/2025-06-the-public-pages-do-not-see-the-fleet.md
  - repos/tech-guide/choices/2026-01-the-accounts-programs-keep-api-blueprint.md
  - repos/tech-guide/after-action/2026-02-16-the-monday-without-contracts.md
  - repos/api-gateway/README.md
  - repos/hire-core/services/hire-desk/README.md
  - repos/hire-core/services/price-list/README.md
  - repos/depot-ops/apps/yard_board/README.md
  - repos/depot-ops/apps/machine_pulse/README.md
  - repos/accounts/README.md
  - repos/accounts/invoice-press/README.md
  - repos/accounts/deposit-box/README.md
  - repos/web-counter/README.md
---

# Frequently asked questions

## Calling services

**I am getting a 429. What now?**
Your key has used up its requests for this minute at the gateway. Wait for the next minute. Limits are counted per key, not per address, so moving to another machine does not help. The numbers are in [limits and timeouts](limits-and-timeouts.md).

**Do service-to-service calls count against the gateway limits?**
No. Services call each other directly; only traffic from outside the head office passes through Kong.

**How large can a photo upload to the workshop queue be?**
The whole request may be up to 18 MiB. Videos do not belong there; use the shared folder.

**May I call any service I like?**
Mostly, if you have a reason. Five calls are forbidden, and no technical barrier stops you from making them. Check the [list](service-dependencies.md) first.

**How do I end a hire?**
Send `POST /v2/hire-contracts/{contractNo}/off-hire` to [hire-desk](services/hire-desk.md). There is no `DELETE` for contracts.

**Can I call machine-pulse or credit-watch?**
No. Both are workers with no API. Their ports are there for health checks.

## Behaviour that looks like a bug

**A contract has no end date. Is it broken?**
No. Builders rarely know when they will finish, so a hire stays open until they ask for the machine to be collected.

**Why did a customer pay more for returning a machine early?**
A week costs less than four single days, so a shorter hire can cost more. See [price-list](services/price-list.md).

**The yard board shows yesterday's positions. Is it down?**
Probably not. Drivers park first and update later, so mornings lag behind. If only one depot is wrong for longer, its line may be down.

**Why does staging allow so much more time than production?**
Its disks are old. There is no other reason.

**Why do the public pages not show the exact machine a customer will get?**
That would mean calling machine-register, which holds purchase prices and defects. It was decided against in June 2025. Visitors see the model only.

## Alerts and trouble

**Can I raise the time limit to stop an alert?**
No. Every runbook rules this out. Find the cause with the [on-call cheat sheet](on-call-cheat-sheet.md).

**Contracts are failing. Where do I look?**
Check price-list, machine-register and deposit-box before hire-desk itself. In February 2026 the cause was a forgotten report on the fleet database; see [lessons from incidents](lessons-from-incidents.md).

**I need a report over the whole fleet. Where do I run it?**
On a copy of the database, never on the live one.

**credit-watch alerted at three in the morning. Do I have to act?**
Check hire-desk. If it is well, leave the alert until morning: the agency does maintenance at night, and day-old scores are fine.

**An invoice failed to post. Can I just send it again?**
Not without checking. The bookkeeping package treats every post as a new invoice, so you could create a duplicate. That is why [invoice-press](services/invoice-press.md) never retries and leaves the decision to a person.

**A program was killed by Nomad. Should I give it more memory?**
Find out why it grew first. Nomad kills any program that goes over its allowance.

## Releases and data

**When may I deploy to production?**
In the morning, never after lunch. See [releases](releases.md).

**Can I roll back someone else's release?**
Yes, within 90 minutes. After that, ask the owning team.

**How do I test a change to machine-pulse or credit-watch?**
There is no staging for either, so the rule is to read the change twice before it goes to production.

**How far back can we restore a database?**
45 days. Anything older is gone.

**Do we store card numbers?**
No. The bank gives [deposit-box](services/deposit-box.md) a reference, and only that is kept.

## People and conventions

**Who owns machine-register? It is in the `hire-core` repository.**
Fleet Engineering. Repository and owner do not always match; see [ownership and contacts](ownership-and-contacts.md).

**Can the workshop take repair costs from the deposit?**
No. The workshop records the damage, the depot talks to the customer, and the contract decides. This was settled in March 2025.

**Why do the accounts services use API Blueprint and not OpenAPI?**
The auditors can read the existing files, and those APIs rarely change. The choice was confirmed in January 2026.

**Can I add a shared library to the `accounts` repository?**
No. There was one before, and it is not wanted back.

**Why does a depot tablet ask for a sign-in every morning?**
Sessions last 10 hours. Sign in with the depot's account, not your own.

**Someone wants a text on the public site changed. Who does that?**
The editors, not Web Engineering.
