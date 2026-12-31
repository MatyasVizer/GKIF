---
title: quenby-identity
origin: original
updated: 2026-11-30
---

# quenby-identity

Quenby Identity knows which merchants exist, who may act for them and which sessions are open. It issues the passes that the gateway checks.

Sessions are stored in memory and rebuilt from the journal after a restart. For a short while after a restart, valid sessions can look unknown.

## At a glance

| Item | Value |
|---|---|
| Owner | team-marl |
| Version | 3.2.0 |
| Port | 7408 |
| Write endpoint | `POST /v3/merchant-sessions` |
| Read endpoint | `GET /v3/merchant-sessions/{sessionId}` |
| Rate limit | 1800 requests per minute |
| Largest request body | 1 MiB |
| Retries | 2 |

## Neighbours

At run time it calls ospry-notify. 
