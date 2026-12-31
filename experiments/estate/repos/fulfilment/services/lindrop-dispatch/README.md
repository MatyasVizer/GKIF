---
title: lindrop-dispatch
origin: original
updated: 2026-11-30
---

# lindrop-dispatch

Lindrop Dispatch books carriers. It chooses a pickup slot, prints the label and follows the parcel until the carrier has it.

Carriers answer slowly and sometimes twice. The service keeps the first answer and files the second one, which is why the archive holds more answers than there are parcels.

## At a glance

| Item | Value |
|---|---|
| Owner | team-rook |
| Version | 3.8.1 |
| Port | 7450 |
| Write endpoint | `POST /v3/pickup-slots` |
| Read endpoint | `GET /v3/pickup-slots/{slotId}` |
| Rate limit | 450 requests per minute |
| Largest request body | 8 MiB |
| Retries | 5 |

## Neighbours

At run time it calls brindle-orders and ospry-notify. 
