---
title: Platform overview
origin: derived
derived_from:
  - repos/tech-guide/explanation/the-path-of-a-hire.md
  - repos/tech-guide/reference/services-by-port.md
  - repos/tech-guide/reference/teams.md
  - repos/tech-guide/reference/sizing.md
  - repos/tech-guide/README.md
  - repos/api-gateway/README.md
  - repos/web-counter/README.md
  - repos/hire-core/README.md
  - repos/depot-ops/README.md
  - repos/accounts/README.md
---

# Platform overview

Start here if you are new. Wraxholme Machine Hire runs eleven services, each covering one step in the life of a hire.

## How a hire moves through the services

A builder finds a machine on the public pages ([web-counter](services/web-counter.md)). The depot draws up a contract in [hire-desk](services/hire-desk.md), which looks up the machine ([machine-register](services/machine-register.md)) and the price ([price-list](services/price-list.md)) and reserves a deposit ([deposit-box](services/deposit-box.md)). [haulage-planner](services/haulage-planner.md) arranges the lorry.

When the machine returns it gets a place in the yard ([yard-board](services/yard-board.md)) and, if needed, a repair ([workshop-queue](services/workshop-queue.md)). At the end of the month [invoice-press](services/invoice-press.md) writes the invoice.

Two workers run in the background: [machine-pulse](services/machine-pulse.md) reads data from the machines and orders repairs, and [credit-watch](services/credit-watch.md) warns depots about customers who may not pay.

The design rule is that a step may look back at an earlier one but should not need to know what comes next.

## The services

| Service | Port | Owner | Repository |
|:--|--:|:--|:--|
| [web-counter](services/web-counter.md) | 3905 | `web-eng` | `web-counter` |
| [hire-desk](services/hire-desk.md) | 4610 | `rental-eng` | `hire-core` |
| [machine-register](services/machine-register.md) | 4620 | `fleet-eng` | `hire-core` |
| [price-list](services/price-list.md) | 4630 | `rental-eng` | `hire-core` |
| [yard-board](services/yard-board.md) | 4710 | `depot-eng` | `depot-ops` |
| [workshop-queue](services/workshop-queue.md) | 4720 | `depot-eng` | `depot-ops` |
| [haulage-planner](services/haulage-planner.md) | 4730 | `depot-eng` | `depot-ops` |
| [machine-pulse](services/machine-pulse.md) (worker) | 4740 | `fleet-eng` | `depot-ops` |
| [invoice-press](services/invoice-press.md) | 4810 | `money-eng` | `accounts` |
| [deposit-box](services/deposit-box.md) | 4820 | `money-eng` | `accounts` |
| [credit-watch](services/credit-watch.md) (worker) | 4830 | `money-eng` | `accounts` |

Ports below 4000 are reserved for programs the public can reach.

## The six repositories

| Repository | Contents |
|:--|:--|
| `hire-core` | Three Ruby services. Each folder holds its own code, settings, API description and Nomad job |
| `depot-ops` | An Elixir umbrella with four apps. Settings are shared in one `config/` folder, but apps are released one at a time |
| `accounts` | Three Python services that deliberately share no code. A common library was tried and dropped |
| `web-counter` | The public pages, Node.js |
| `api-gateway` | The Kong configuration |
| `tech-guide` | How-to guides, reference, explanations, decisions and incident reports |

## Where things run

Ten services run on Nomad in the head office. web-counter runs on Cloud Run.

Traffic from outside the head office (tablets, partners, the public pages) enters through Kong, which applies [rate and size limits](limits-and-timeouts.md). Services call each other directly, without the gateway.

There are two environments, production and staging. Staging runs one instance of each service, except the two workers, which exist only in production.

## Where to go next

- Something is broken: [on-call cheat sheet](on-call-cheat-sheet.md)
- Who to ask: [ownership and contacts](ownership-and-contacts.md)
- Who calls whom, and who must not: [service dependencies](service-dependencies.md)
- Endpoints: [API reference](api-reference.md)
- Settings: [configuration](configuration.md)
- Shipping a change: [releases](releases.md)
- What went wrong before: [lessons from incidents](lessons-from-incidents.md)
- Quick answers: [frequently asked questions](faq.md)
