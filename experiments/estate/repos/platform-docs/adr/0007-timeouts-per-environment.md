---
title: ADR 7, separate timeouts per environment
origin: original
updated: 2026-09-14
---

# ADR 7: separate timeouts per environment

Status: accepted

## Context

Production and staging used the same request timeouts. Staging shares its machines, so tests failed there for reasons that had nothing to do with the change under test.

## Decision

Every service has two request timeouts, one for production and one for staging. The staging value is the longer one. For example, quenby-identity is given 4 seconds in production and 9 seconds in staging. lindrop-dispatch depends on carriers, so it is given 25 seconds in production and 50 seconds in staging.

A document that quotes a timeout must say which environment it means.

## Consequences

A test that passes in staging does not show that production is fast enough. Load tests therefore run with production values.
