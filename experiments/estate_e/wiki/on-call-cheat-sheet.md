---
title: On-call cheat sheet
origin: derived
derived_from:
  - repos/tech-guide/explanation/the-path-of-a-hire.md
  - repos/tech-guide/how-to/be-on-call.md
  - repos/tech-guide/how-to/release.md
  - repos/tech-guide/how-to/restore-a-database.md
  - repos/tech-guide/reference/teams.md
  - repos/tech-guide/reference/sizing.md
  - repos/tech-guide/how-to/alerts/backend-reply-timed-out.md
  - repos/tech-guide/how-to/alerts/card-hold-timed-out.md
  - repos/tech-guide/how-to/alerts/contract-save-timed-out.md
  - repos/tech-guide/how-to/alerts/invoice-post-timed-out.md
  - repos/tech-guide/how-to/alerts/job-booking-timed-out.md
  - repos/tech-guide/how-to/alerts/price-lookup-timed-out.md
  - repos/tech-guide/how-to/alerts/pulse-batch-timed-out.md
  - repos/tech-guide/how-to/alerts/register-lookup-timed-out.md
  - repos/tech-guide/how-to/alerts/score-fetch-timed-out.md
  - repos/tech-guide/how-to/alerts/slot-update-timed-out.md
  - repos/tech-guide/how-to/alerts/trip-plan-timed-out.md
---

# On-call cheat sheet

## For any timeout alert

1. Find the code in the table below.
2. Check the services listed under "Check first". A slow dependency looks exactly like a fault in the caller.
3. Try the likely fix.
4. If it lasts more than about a quarter of the night, wake the owning team.

**Never raise a time limit to make an alert go away.**

## Alerts

| Alert | Service | Check first | Likely cause and fix | Wake |
|:--|:--|:--|:--|:--|
| `backend_reply_timed_out` | [web-counter](services/web-counter.md) | hire-desk, price-list, yard-board | Switch on the page with depot telephone numbers (start page of the editor) | `web-eng` |
| `contract_save_timed_out` | [hire-desk](services/hire-desk.md) | price-list, machine-register, deposit-box | Very large contract; split it by building phase | `rental-eng` |
| `register_lookup_timed_out` | [machine-register](services/machine-register.md) | Nothing, it is the source | Fleet-wide report left open; find who in the view `fleet_reports` and close it | `fleet-eng` |
| `price_lookup_timed_out` | [price-list](services/price-list.md) | Nothing, it is the source | Sales office import; wait, or stop it if depots queue | `rental-eng` |
| `slot_update_timed_out` | [yard-board](services/yard-board.md) | machine-register | Wrong in one depot only: its line is down and entries will catch up | `depot-eng` |
| `job_booking_timed_out` | [workshop-queue](services/workshop-queue.md) | machine-register, yard-board | Video uploaded instead of a photo; book without it | `depot-eng` |
| `trip_plan_timed_out` | [haulage-planner](services/haulage-planner.md) | hire-desk, yard-board | A load that fits no lorry; remove the widest machine and rerun | `depot-eng` |
| `pulse_batch_timed_out` | [machine-pulse](services/machine-pulse.md) | machine-register, workshop-queue | Machine back in reception with a backlog; skip the backlog | `fleet-eng` |
| `invoice_post_timed_out` | [invoice-press](services/invoice-press.md) | The bookkeeping package, then hire-desk, price-list | Package closed for its month end; wait for it to reopen | `money-eng` |
| `card_hold_timed_out` | [deposit-box](services/deposit-box.md) | Nothing of ours | Telephone the card bank; depots may take cash, using the form | `money-eng` |
| `score_fetch_timed_out` | [credit-watch](services/credit-watch.md) | hire-desk | Agency maintenance at night; leave until morning | `money-eng` |

If several alerts fire together, start with machine-register: four services depend on it. See [service dependencies](service-dependencies.md).

## Codes that are not faults

These mean a request was properly refused. Nothing is broken.

| Code | Service | Meaning |
|:--|:--|:--|
| `enquiry_outside_area` | web-counter | No depot serves that town |
| `contract_machine_on_hire` | hire-desk | Machine already out on another contract |
| `register_inspection_overdue` | machine-register | Machine missed an inspection |
| `price_terms_expired` | price-list | Customer's special terms have ended |
| `slot_already_taken` | yard-board | Another machine is in that slot |
| `job_part_missing` | workshop-queue | Job is waiting for a part |
| `trip_load_too_wide` | haulage-planner | Load needs an escort |
| `pulse_unknown_box` | machine-pulse | Box not fitted to any machine |
| `invoice_period_closed` | invoice-press | Accounting period is closed |
| `card_hold_refused` | deposit-box | Bank declined the hold |
| `score_customer_unknown` | credit-watch | Agency does not know the customer |

## Other situations

- **A release just went out.** Anyone may roll it back within 90 minutes. After that, ask the owning team first. See [releases](releases.md).
- **Nomad killed a program.** It exceeded its memory. Find the reason before giving it more; sizes are in [limits and timeouts](limits-and-timeouts.md).
- **A database must be restored.** Backups go back 45 days. Restore into an empty database next to the live one, compare the newest contract in both with a depot's paper copy, and only then switch the service over.

## The rota

A shift runs from Wednesday to Wednesday. At handover, both people overlap for 30 minutes and go through the open alerts together.

Afterwards, write down what woke you; two lines will do. If a runbook was wrong, correct it the next morning.
