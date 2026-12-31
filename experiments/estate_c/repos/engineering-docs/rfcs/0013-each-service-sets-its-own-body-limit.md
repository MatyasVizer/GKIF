# RFC 13: Each service sets its own body limit

| Status | Discussed by |
|---|---|
| Accepted | all teams |

## Problem

One limit for all was too small for the instruments and too generous for everything else.

## Proposal

- analyser-bridge takes a request body of up to 25 MiB, because an instrument may send its curves.
- reference-ranges takes a request body of up to 1 MiB. A table is text.

Whoever wants more explains it in the pull request.

## Alternatives

Uploading to a bucket first. It is the better design and more work than we have time for this year.
