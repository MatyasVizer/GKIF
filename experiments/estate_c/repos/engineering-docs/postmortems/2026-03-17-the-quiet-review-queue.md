# Postmortem: the quiet review queue

*Night of 17 March. Nobody was at fault; the write-up is about the system.*

## Impact

Forty-one cases were seen by a vet only the next morning. Two of them were urgent.

## Timeline

- Shortly after ten, the export to the university began and result-store became slow.
- review-queue started to log `REVIEW_STEP_TIMED_OUT`.
- The page was not acknowledged within the 8 minutes we have agreed on, because the phone was on silent.
- At six the shift leader in the lab noticed that nobody had asked them anything all night.

## Why it took so long

In production, review-queue is given 75 seconds for a step. It makes 3 retries, each as slow as the first. With 2 replicas in production, two difficult cases were enough to hold up all others.

The log of the other side was full of `RESULT_QUERY_TIMED_OUT`. That was the place to look.

## Follow-up

- The export now runs on Sundays.
- The phone rings through when it is on silent.
