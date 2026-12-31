---
title: fenwright (letter service)
origin: derived
derived_from:
  - repos/fenwright/README.md
  - repos/fenwright/docs/operations.md
  - repos/fenwright/openapi.json
  - repos/fenwright/src/server.js
  - repos/fenwright/chart/production/settings.yaml
  - repos/fenwright/chart/production/workload.yaml
  - repos/fenwright/chart/staging/settings.yaml
  - repos/fenwright/chart/staging/workload.yaml
  - repos/platform/handbook/who-calls-whom.md
  - repos/platform/handbook/who-does-what.md
  - repos/platform/decisions/12-large-bodies-only-where-needed.md
  - repos/platform/handbook/patience.md
  - repos/platform/looking-back/02-11-late-alarms.md
---

# fenwright: letter service

fenwright combines a template with data to make a letter, as a PDF or on paper. Paper letters go to a printing company in the next town.

| | |
|---|---|
| Owner | crew-gannet |
| Port | 8460 |
| Release | 3.0.5 |
| Time limit (`LETTER_RENDER_DEADLINE`) | 35s production, 120s staging |
| Retries | up to 4 |
| Largest body | 20 MiB |
| Rate limit | 240 requests a minute |
| Copies | 2 production, 1 staging |
| Memory limit | 2304Mi per copy |

## Calling it

| Method and path | Purpose | Success |
|---|---|---|
| `POST /api/v3/letters` | Start a letter | 201 |
| `GET /api/v3/letters/{letter_id}` | Look at one | 200 |

A 503 means the time limit was exceeded (FEN-E33). The large body limit exists because letters may contain scanned pages.

The printer collects once a day. A letter made after the van has left waits until the next working day but keeps the date on which it was made.

## Dependencies

- Calls: nobody.
- Called by: [corvane](corvane.md), [yarrick](yarrick.md), [mossop](mossop.md).

All three callers wait for less time than fenwright may take (25s, 18s and 5s against 35s), so they can give up while a letter is still being made. See [limits and timeouts](../limits-and-timeouts.md#who-gives-up-first).

## When it is in trouble

| Sign | Meaning | Action |
|---|---|---|
| FEN-E33 | A letter was not rendered in time; the line names the letter and template | Check for a large mailing, and check the callers, [mossop](mossop.md) above all |
| FEN-E36 | A template asked for a field and got none | The refusal is correct; the caller must send the field |
| Letters with empty fields | A caller sends old field names | The template's change list shows when the names changed |
| Memory limit reached | Has happened twice, both times a leak and not traffic | Suspect a leak |

See also: [on-call cheat sheet](../on-call-cheat-sheet.md), [lessons from incidents](../lessons-from-incidents.md).
