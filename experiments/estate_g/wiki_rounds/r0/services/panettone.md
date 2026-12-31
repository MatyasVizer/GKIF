---
title: panettone (shop billing)
origin: derived
derived_from:
  - repos/orders-and-accounts/panettone/README.md
  - repos/orders-and-accounts/panettone/src/main/resources/application.properties
  - repos/orders-and-accounts/panettone/src/main/resources/META-INF/openapi.yaml
  - repos/orders-and-accounts/panettone/src/main/java/example/wrenbury/panettone/Problems.java
  - repos/orders-and-accounts/panettone/cloudformation.yaml
  - repos/groundworks/README.md
  - repos/notebook/src/fits/calls.dot
  - repos/notebook/src/night/too-slow.md
  - repos/notebook/src/night/turned-away.md
---

# panettone, shop billing

panettone writes each shop a weekly statement: what was delivered, what came back and what is owed. Its weeks end on Saturday, because the shops do their books on Sunday.

| | |
|---|---|
| Owner | Tamar squad (`sq-tamar`), see [ownership](../ownership-and-contacts.md) |
| Repository | `orders-and-accounts`, folder `panettone` (Java, Quarkus) |
| Release | 6.8.2 |
| Address | `panettone.wrenbury.internal:17120` |
| Production | 2 copies, 1024 MiB each |
| Staging | 1 copy, 1024 MiB |

## Calling it

| Request | Purpose | Success |
|---|---|---|
| `POST /v2/statements` | Create a statement | 201 |
| `GET /v2/statements/{statement_no}` | Read a statement | 200 |

panettone is internal only. The gateway deliberately has no route to it, so it has no rate limit either.

## Limits and timeouts

| | |
|---|---|
| Time limit | 17 s in production, 44 s in staging (`statement-run-timeout`) |
| Largest body | 3 MiB |
| Gateway rate limit | none, not on the gateway |
| Retries on failed calls | **0, on purpose** |

Do not add retries. A second attempt once gave a village shop two statements for the same week, and it paid both.

## Dependencies

- Calls [bannock](bannock.md) and [injera](injera.md).
- Called by [chapati](chapati.md).

## When it is in trouble

**`STATEMENT-504` (out of time).** Check bannock and injera for an earlier 504. If they are fine, run the statements of the big chains one by one: a chain with hundreds of shops in one statement takes as long as all the others together.

**`STATEMENT-422` (refused).** The statement lists a delivery that nobody signed for.

**Restarts.** See the [on-call cheat sheet](../on-call-cheat-sheet.md).
