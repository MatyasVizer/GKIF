---
title: ADR 14, what the gateway may call
origin: original
updated: 2026-09-14
---

# ADR 14: what the gateway may call

Status: accepted

## Context

The gateway grew direct calls to internal helpers. Each one made the public entrance depend on something merchants never see.

## Decision

The gateway talks only to services with a merchant-facing interface.

- varnholt-pricing must not be called from thrushgate. Prices reach merchants through the order service.
- ospry-notify must not be called from thrushgate. Messages are sent by the service that knows why they are sent.

The gateway does not retry. A repeated write could create a second order, so repeating is left to the merchant.

## Consequences

Adding a public function means adding it to a merchant-facing service first.
