---
title: Design note 1, two cut-offs for each program
checked: 2026-09-07
---

# Design note 1, two cut-offs for each program

Status: agreed

Staging runs on small machines, so each program has a cut-off of its own there, longer than in production.

Examples: the wind watcher has 4 seconds in production and 9 seconds in staging;
the slope safety log has 23 seconds and 55 seconds.

A document that names a cut-off says which of the two it means.
