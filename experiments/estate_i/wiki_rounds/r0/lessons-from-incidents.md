---
title: Lessons from incidents
origin: derived
derived_from:
  - repos/fieldguide/postmortems/empty-pond.md
  - repos/fieldguide/postmortems/fog-at-the-col.md
  - repos/fieldguide/postmortems/queue-at-the-gates.md
  - repos/fieldguide/design-notes/007-gates-in-doubt.md
  - repos/fieldguide/rules/season.md
---

# Lessons from incidents

## Fog at the col (2 February)

- The iced mast reported calm for an hour. Every reading arrived within the 4 s cut-off, so [sheetbend](services/sheetbend.md) saw nothing wrong.
- The top-station operator saw the chairs swinging and stopped the lift by hand. It restarted after 17 minutes of calm; no one was hurt.
- Change: a reading unchanged for ten minutes is treated as suspect.
- **Lesson:** timely data is not correct data. Trust the person looking.

## Queue at the valley gates (28 December)

- Gates stood shut for most of a minute each. The log filled with `mu:turnstile-undecided`: a card printer had jammed and pass records were slow.
- [turkshead](services/turkshead.md) had not run and was not the cause.
- With a 350 ms cut-off, the 8 instances were enough once the slow gate was switched to free passage.
- **Lesson:** switch the slow gate to free passage early; check the printer. Note that the design says a gate opens when the checker cannot decide, yet these gates stayed shut; the write-up does not explain this.

## Empty pond (9 January)

- `pr:pond-low` appeared on every run after midnight. The level sensor was right: a valve to the village supply had been left open.
- [prusik](services/prusik.md) waited its full 45 s for each gun and refused the rest.
- Change: the night crew look at the pond before the first run.
- **Lesson:** believe a refusal before suspecting the sensor.
