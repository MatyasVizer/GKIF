---
title: Lessons from incidents
origin: derived
derived_from:
  - repos/engineering-docs/postmortems/2026-03-17-the-quiet-review-queue.md
  - repos/engineering-docs/rfcs/0004-unsigned-results-stay-inside.md
  - repos/engineering-docs/rfcs/0009-instruments-repeat-the-bridge-does-not.md
  - repos/engineering-docs/docs/support-rota.md
  - repos/delivery/apps/review-queue/values-production.yaml
  - repos/engineering-docs/runbooks/review-queue.md
---

# Lessons from incidents

There is one full postmortem. Two RFCs also began with something going wrong, and the rules they set make more sense with the story.

## The quiet review queue, 17 March 2026

**What happened.** Shortly after ten in the evening the export to the university started and [result-store](services/result-store.md) slowed down. [review-queue](services/review-queue.md) began to log `REVIEW_STEP_TIMED_OUT`. The page was not acknowledged within 8 minutes because the phone was on silent. At six in the morning the shift leader noticed that nobody had asked the lab anything all night.

**Damage.** 41 cases, two of them urgent, were seen by a vet only the next morning.

**Why it stalled.** Each step may take 75 seconds and is retried 3 times, each time just as slowly. That is about five minutes for one case. With 2 replicas, two difficult cases blocked all the others.

**What changed.** The export now runs on Sundays, and the phone rings even when it is on silent.

**What to take from it**

- The alert came from review-queue, but the cause was in the result-store log, full of `RESULT_QUERY_TIMED_OUT`. Follow the [dependencies](service-dependencies.md) down.
- Retries against a slow service multiply the waiting. Work out timeout times attempts before you change either one.
- Silence can be a symptom. No questions from a system that normally asks some is worth a look.
- The retries, the time limit and the replica count are still the same today. A slow result-store can cause this again, most likely on a Sunday.

## The value nobody had checked (RFC 4)

A practice treated a dog on the basis of a value no vet had looked at, and the value was wrong. The website had read the raw sheets.

Since then [practice-portal](services/practice-portal.md) must not call result-store. It shows reports, and a report is built only from a signed sheet. A flag for unsigned values was discussed and rejected, because flags are overlooked.

**Lesson:** make the dangerous path impossible rather than labelling it.

## The run that was stored three times (RFC 9)

After a network fault, the instrument sent a run again and so did our own code. The same run ended up in the store three times.

Since then [analyser-bridge](services/analyser-bridge.md) makes no retries. The instrument keeps a run until it is accepted.

**Lesson:** only one side of a connection should repeat. If two do, somebody has to recognise duplicates, and checksums cannot, because instruments round differently.

## Habits that follow

- Do not raise a time limit during an incident.
- Acknowledge first, investigate second.
- Open a ticket for the owning team even when the problem went away by itself.

More for the moment itself is on the [on-call cheat sheet](on-call-cheat-sheet.md).
