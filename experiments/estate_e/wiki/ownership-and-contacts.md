---
title: Ownership and contacts
origin: derived
derived_from:
  - repos/tech-guide/reference/teams.md
  - repos/tech-guide/reference/services-by-port.md
  - repos/hire-core/services/hire-desk/service.datadog.yaml
  - repos/hire-core/services/machine-register/service.datadog.yaml
  - repos/hire-core/services/price-list/service.datadog.yaml
  - repos/depot-ops/apps/yard_board/service.datadog.yaml
  - repos/depot-ops/apps/workshop_queue/service.datadog.yaml
  - repos/depot-ops/apps/haulage_planner/service.datadog.yaml
  - repos/depot-ops/apps/machine_pulse/service.datadog.yaml
  - repos/accounts/invoice-press/service.datadog.yaml
  - repos/accounts/deposit-box/service.datadog.yaml
  - repos/accounts/credit-watch/service.datadog.yaml
  - repos/web-counter/service.datadog.yaml
  - repos/web-counter/README.md
---

# Ownership and contacts

Write to the team, not to a person: people go on holiday.

| Team | Handle and email | Looks after | Services |
|:--|:--|:--|:--|
| Rental Engineering | `rental-eng`, rental-eng@wraxholme.example | Agreements with customers, from enquiry to return | [hire-desk](services/hire-desk.md), [price-list](services/price-list.md) |
| Fleet Engineering | `fleet-eng`, fleet-eng@wraxholme.example | The machines and what they report about their condition | [machine-register](services/machine-register.md), [machine-pulse](services/machine-pulse.md) |
| Depot Engineering | `depot-eng`, depot-eng@wraxholme.example | Yards, workshops and transport between them | [yard-board](services/yard-board.md), [workshop-queue](services/workshop-queue.md), [haulage-planner](services/haulage-planner.md) |
| Money Engineering | `money-eng`, money-eng@wraxholme.example | Invoices, deposits and customer credit | [invoice-press](services/invoice-press.md), [deposit-box](services/deposit-box.md), [credit-watch](services/credit-watch.md) |
| Web Engineering | `web-eng`, web-eng@wraxholme.example | The public web pages | [web-counter](services/web-counter.md) |

## The repository does not tell you the owner

Two services live in a repository whose other services belong to a different team:

- machine-register is in `hire-core`, but belongs to **Fleet Engineering**.
- machine-pulse is in `depot-ops`, but belongs to **Fleet Engineering**.

Each service's `service.datadog.yaml` names its team, contact address and runbook.

## Gaps

The sources name no owner for the `api-gateway` and `tech-guide` repositories.

## Outside engineering

Changes to the wording of the public pages go to the editors, not to Web Engineering.

For when to wake a team at night, see the [on-call cheat sheet](on-call-cheat-sheet.md).
