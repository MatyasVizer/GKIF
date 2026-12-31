---
title: provena
origin: derived
derived_from:
  - repos/catalogue/provena/README.md
  - repos/catalogue/provena/pom.xml
  - repos/catalogue/provena/src/main/java/example/everscombe/provena/ProvenaApplication.java
  - repos/catalogue/provena/src/main/resources/application.yml
  - repos/catalogue/provena/infra/production.bicepparam
  - repos/catalogue/ownership.yml
  - repos/docs-site/docs/map/who-calls-whom.md
  - repos/docs-site/docs/on-call/before-the-sale.md
  - repos/docs-site/docs/routines/releasing.md
---

# provena

A background worker that searches the registers of stolen and lost art for every object brought to us.

| | |
|---|---|
| Owner | Indigo, `#indigo-help` |
| Version | 0.27.0 (Spring Boot, Java 21) |
| Repository | `catalogue`, folder `provena` |
| Port | 9052, used by the platform to see whether it is alive |
| Production | 2 replicas, 1 CPU and 2 GiB each |
| Staging | none; provena exists in production only |

## Calling it

You do not. It has no API.

## Limits

- **Time budget:** 95 s (`registerSearchTimeoutSeconds`).
- **Retries:** up to three after a failed call, with a growing pause between them (`maxRetries`).
- **Body size and quota:** not applicable.

## Dependencies

provena calls [consigndesk](consigndesk.md) and [lotbook](lotbook.md), and searches external registers. Nothing calls provena.

## When it is in trouble

**`RegisterSearchTimedOut`**: a register did not answer in time.

1. Read the message; it names the slow register.
2. That register can be left out for a day. The lot **may not be printed in a catalogue** until the search has been made up.
3. Check that consigndesk and lotbook are healthy.
4. If the budget looks wrong, compare `registerSearchTimeoutSeconds` with what is deployed.
5. Not fixed within an hour: page Indigo.

**`RegisterEntryFound`** is a result, not a fault: the object resembles a register entry. Do not treat it as an outage.

## Good to know

- A hit is not an accusation. It goes to the legal department, and nobody contacts the consignor until they have looked at it.
- With no staging copy, test a release against a copy of last month's lots. See [releases](../releases.md).
