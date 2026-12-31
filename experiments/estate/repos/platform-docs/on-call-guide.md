---
title: On-call guide
origin: original
updated: 2026-11-30
---

# On-call guide

## The first minutes

Acknowledge a page within 10 minutes. If nobody has acknowledged it after 25 minutes, it goes to the owning team's lead.

Read the error code before you act. Its first letters name the service that wrote the line, which is not always the service that is at fault.

## Who owns what

| Service | Owner | Timeout code | Port |
|---|---|---|---|
| thrushgate | team-marl | THG-5043 | 7401 |
| quenby-identity | team-marl | QBY-3012 | 7408 |
| brindle-orders | team-osier | BRD-2071 | 7415 |
| varnholt-pricing | team-osier | VRN-6120 | 7422 |
| pellin-catalog | team-sable | PLN-1033 | 7429 |
| casselyn-refunds | team-heron | CSR-4107 | 7436 |
| marrow-ledger | team-heron | MRW-8015 | 7491 |
| lindrop-dispatch | team-rook | LDP-7204 | 7450 |
| wexel-returns | team-sable | WXL-9018 | 7457 |
| ospry-notify | team-rook | OSP-1502 | 7478 |

## Evidence

Logs are kept for 21 days. Copy what you need into the incident record on the same day.

## After a deployment

A new release is watched for 45 minutes before the next one may start. This applies to every service, including small ones.
