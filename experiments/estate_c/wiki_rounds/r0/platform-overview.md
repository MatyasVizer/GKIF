---
title: Platform overview
origin: derived
derived_from:
  - repos/engineering-docs/README.md
  - repos/engineering-docs/docs/service-catalogue.md
  - repos/engineering-docs/docs/service-map.md
  - repos/engineering-docs/docs/teams.md
  - repos/engineering-docs/rfcs/0004-unsigned-results-stay-inside.md
  - repos/specimen-services/README.md
  - repos/clinical/README.md
  - repos/back-office/README.md
  - repos/delivery/README.md
  - repos/practice-web/README.md
  - repos/report-composer/README.md
  - repos/engineering-docs/docs/timeouts-and-quotas.md
---

# Platform overview

Quillhaven Veterinary Laboratories tests samples that veterinary practices send in. Eleven services carry a sample from the order to the report and the bill. Start here if you are new.

## The way of a sample

1. A practice orders tests in the [practice portal](services/practice-portal.md), and [courier booking](services/courier-booking.md) sends a van for the cool box.
2. At reception, [sample registration](services/sample-registration.md) gives each tube a laboratory number. [Tube tracker](services/tube-tracker.md) follows the tube through the building by camera.
3. The instruments send their runs to the [analyser bridge](services/analyser-bridge.md), and the values are kept in the [result store](services/result-store.md). [Reagent stock](services/reagent-stock.md) watches the shelves.
4. The [review queue](services/review-queue.md) puts doubtful results in front of a vet, using the normal values from [reference ranges](services/reference-ranges.md).
5. From a signed sheet, the [report composer](services/report-composer.md) builds the PDF the practice reads.
6. [Test billing](services/test-billing.md) charges the tests to the practice's account.

## The services

| Service | Port | Team | Repository | Platform |
|---|---|---|---|---|
| [sample-registration](services/sample-registration.md) | 6110 | Specimen Desk | `specimen-services` | Kubernetes |
| [tube-tracker](services/tube-tracker.md) (worker) | 6125 | Specimen Desk | `specimen-services` | Kubernetes |
| [analyser-bridge](services/analyser-bridge.md) | 6140 | Specimen Desk | `specimen-services` | Kubernetes |
| [result-store](services/result-store.md) | 5210 | Clinical Data | `clinical` | Kubernetes |
| [reference-ranges](services/reference-ranges.md) | 5224 | Clinical Data | `clinical` | Kubernetes |
| [review-queue](services/review-queue.md) (worker) | 5238 | Clinical Data | `clinical` | Kubernetes |
| [practice-portal](services/practice-portal.md) | 4300 | Practice Experience | `practice-web` | Kubernetes |
| [report-composer](services/report-composer.md) | 4415 | Practice Experience | `report-composer` | Kubernetes |
| [test-billing](services/test-billing.md) | 7710 | Finance Systems | `back-office` | Amazon ECS |
| [courier-booking](services/courier-booking.md) | 7726 | Site Logistics | `back-office` | Amazon ECS |
| [reagent-stock](services/reagent-stock.md) | 7741 | Site Logistics | `back-office` | Amazon ECS |

## The seven repositories

| Repository | Contents |
|---|---|
| `specimen-services` | Gradle build with three Spring Boot applications, plus their API contracts |
| `clinical` | .NET solution with three services, plus the gRPC contracts |
| `practice-web` | The website and its environment settings |
| `report-composer` | The report service |
| `back-office` | Three TypeScript services and their Terraform files in `infra/` |
| `delivery` | Helm values for everything on Kubernetes, applied by Argo CD |
| `engineering-docs` | Runbooks, RFCs, postmortems and shared documents |

## Rules worth knowing on day one

- Practices never see unsigned results. The portal shows reports and does not read the result store.
- Some calls between services are forbidden, and only an RFC can lift a ban. See [service dependencies](service-dependencies.md).
- The deployment files decide the value of a setting. Documents, this wiki included, only describe it.

## Where to go next

- [On-call cheat sheet](on-call-cheat-sheet.md)
- [Frequently asked questions](faq.md)
- [Limits and timeouts](limits-and-timeouts.md)
- [API reference](api-reference.md)
- [Configuration](configuration.md)
- [Ownership and contacts](ownership-and-contacts.md)
- [Service dependencies](service-dependencies.md)
- [Releases](releases.md)
- [Lessons from incidents](lessons-from-incidents.md)
