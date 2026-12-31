# result-store

Holds one sheet per sample with all measured values, including those that no vet has looked at yet. A sheet is never overwritten. Every correction adds a revision, and the reader gets the latest one that a vet has signed unless it asks for drafts.

**Team:** `clinical-data`

## Contract

The gRPC contract is in `proto/`. The same calls are open to HTTP clients, on port 5210:

1. `POST /v3/result-sheets` stores a new entry
2. `GET /v3/result-sheets/{sheet_id}` reads one entry

A request body can hold 9 MiB at most. The rate limit for a client is 6600 requests per minute.

## Dependencies

result-store depends on no other service. practice-portal is not allowed to call result-store.

## Build

`dotnet test`, then `dotnet publish`. The version (9.1.0 at present) is in the project file.
