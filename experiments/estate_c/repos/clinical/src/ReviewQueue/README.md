# review-queue

Finds results that a machine should not release on its own and puts them in front of a vet. Urgent cases overtake the others, but only within the same species. A busy night of horses does not push back the cats.

**Team:** `clinical-data`

## Contract

None. review-queue is a worker. Port 5238 serves the health check and nothing else.

## Dependencies

review-queue depends on result-store and reference-ranges.

review-queue makes 3 retries when an outgoing call fails, then the error goes to the log.

## Build

`dotnet test`, then `dotnet publish`. The version (0.17.5 at present) is in the project file.
