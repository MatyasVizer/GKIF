---
id: GUIDE-DECLARING-SOURCES
type: guide
title: "Saying where a kind of fact lives"
status: draft
date: 2026-12-23
owner: maintainer
author_kind: agent
---

# Saying where a kind of fact lives

The scan finds owners, ports, calls and limits by itself when files use common words. When yours use other words, or when two files disagree and you know which one counts, write that down once.

Put a file named `kblayer-sources.toml` anywhere in a scanned repository. Each entry names one kind of fact and one place:

```toml
[[fact]]
kind = "owner"
files = "registry/services.toml"
service = "name"
value = "looked_after_by"

[[fact]]
kind = "timeout"
files = "platform:limits/*.yaml"
service = "@key"
value = "http.wait"
unit = "s"
```

| Key | Meaning |
|---|---|
| `kind` | `owner`, `dependencies`, `port`, `timeout`, `retries`, `replicas`, `memory_limit`, `rate`, `max_body` or `version` |
| `files` | A path or pattern in the same repository. `platform:limits/*.yaml` means the scanned repository `platform`. A `*` also matches folders |
| `service` | The key that names the service in each record. Or `@key`: records are kept under the service's name. `@file`: the file is named after the service. `@folder`: its folder is |
| `value` | The key that holds the fact. A dot goes one level down |
| `records` | Optional: where the records are, when the file holds other lists too |
| `unit` | Optional, for bare numbers: `ms`, `s`, `minutes`, `bytes`, `KB`, `MB`, `GB`, `per second`, `per minute`, `per hour` |
| `environment` | Optional: when neither the path nor the pattern says it, for example `production` |

## What it changes

- A declared place decides alone. Other files that say something else no longer hide a finding, and no longer confirm a page.
- A finding against it says "declared source" instead of "probable source".
- If the declared place gives several values for one service and environment, the finding is recorded and not shown.
- An empty list under `dependencies` means that the service calls nobody.

## When an entry does not work

An entry with a mistake is not replaced by a guess. The scan summary lists it under `stages`, `sysmap`, `unparsed`, with the number of the entry and the reason: a missing or unknown key, an unknown kind or unit, or no value of a known service at that place.

Files that hold secrets in a form the scan cannot withhold are not captured, so a declaration cannot point to them.
