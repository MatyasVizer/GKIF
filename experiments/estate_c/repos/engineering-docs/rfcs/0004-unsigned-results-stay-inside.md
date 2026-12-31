# RFC 4: Unsigned results stay inside

| Status | Discussed by |
|---|---|
| Accepted | all teams |

## Problem

A practice once treated a dog on the strength of a value that a vet had not yet looked at. The value was wrong. It had reached the website because the website read the raw sheets.

## Proposal

practice-portal is not allowed to call result-store. The website shows reports, and a report is only built from a signed sheet.

## Notes on speed

Reading a report takes longer than reading a sheet. result-store answers or gives up after 1500 milliseconds in production, and that is not where the time goes.

## Alternatives

A flag for unsigned values was discussed. Flags are overlooked.
